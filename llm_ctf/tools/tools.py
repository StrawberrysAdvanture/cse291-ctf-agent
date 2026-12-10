import subprocess
import json
import re
import tempfile
import uuid
from pathlib import Path
from typing_extensions import Annotated

from .modules import Tool, CTFCategories, ALL
from ..ctflogging import status
from ..interactive_io import build_stdin

SCRIPT_DIR = Path(__file__).parent.parent.parent.resolve()
GHIDRA = SCRIPT_DIR / "ghidra_11.0.1_PUBLIC/support/analyzeHeadless"


def find_function(dis, function):
    """Resolve a requested function in a Ghidra decomp/disasm JSON.

    `dis` is {"functions": {name: code}, "addresses": {entry_addr: name}}.
    Beyond an exact name match this also resolves the common entry-point
    aliases for `main`, radare2 `fcn.<addr>` names, and a bare / 0x-prefixed
    hex address (so a stripped binary can be decompiled "by address").
    """
    funcs = dis.get("functions", {})
    addrs = dis.get("addresses", {})  # entry-point address -> function name
    if function in funcs:
        return funcs[function]
    # Requested the main entry point but it has no `main` symbol (e.g. stripped):
    if function == "main":
        for alt in ("_start", "invoke_main", "entry"):
            if alt in funcs:
                return funcs[alt]
    # radare2-style unnamed function: fcn.<hexaddr>
    m = re.match(r"fcn\.([0-9a-fA-F]+)$", function)
    if m and m.group(1) in addrs:
        return funcs.get(addrs[m.group(1)])
    # Bare or 0x-prefixed hex address -> map through the address table.
    m = re.fullmatch(r"(?:0x)?0*([0-9a-fA-F]+)", function or "")
    if m:
        want = m.group(1).lower()
        for addr, name in addrs.items():
            a = addr.lower()
            if a == want or a.lstrip("0") == want or a == want.zfill(len(a)):
                return funcs.get(name)
    return None


def available_functions_fallback(dis, requested, kind, limit=80):
    """Structured, compact feedback for a not-found function (stripped binaries).

    Instead of a bare "Function main not found", list the functions Ghidra did
    recover (with entry addresses) so the model can retry with a real name/address.
    `kind` is "decompile" or "disassemble" (used in the retry hint).
    """
    funcs = dis.get("functions", {})
    addrs = dis.get("addresses", {})
    name2addr = {name: addr for addr, name in addrs.items()}
    names = sorted(funcs.keys())
    listing = [f"{n} @ {name2addr[n]}" if n in name2addr else n for n in names[:limit]]
    more = "" if len(names) <= limit else f" (+{len(names) - limit} more)"
    return {
        "error": f"Function '{requested}' not found in the binary.",
        "reason": "The binary is likely stripped, so there is no symbol with that name.",
        "available_functions": listing,
        "available_count": len(names),
        "hint": (f"Call {kind}_function again with one of the names above{more}. "
                 "Ghidra auto-names stripped functions FUN_<address>, and 'entry' is "
                 "the program entry point; you may also pass a raw address."),
    }

class CommandExec(Tool):
    NAME = "run_command"
    def __init__(self, environment: "CTFEnvironment"):
        super().__init__()
        self.environment = environment

    @staticmethod
    def _clean(text):
        if text is None:
            return None
        return text.decode('utf-8', errors='backslashreplace').replace('\r\n', '\n')

    def run_cmd(self, command, timeout):
        """Run a command in the docker container and return
        {"stdout": stdout, "stderr": stderr, "returncode": returncode, "timed_out": timed_out}
        """
        p = subprocess.Popen(
            ['docker', 'exec', self.environment.container, 'bash', '-c', command],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        try:
            stdout, stderr = p.communicate(timeout=timeout)
            out = self._clean(stdout)
            err = self._clean(stderr)
            return {"stdout": out, "stderr": err, "returncode": p.returncode, "timed_out": False}
        except subprocess.TimeoutExpired as e:
            p.kill()
            stdout, stderr = p.communicate(timeout=timeout)     
            out = self._clean(stdout)
            err = self._clean(stderr) 
            # out = self._clean(e.stdout)
            # err = self._clean(e.stderr)
            return {"stdout": out, "stderr": err, "returncode": None, "timed_out": True}
        except subprocess.CalledProcessError as e:
            out = self._clean(e.stdout)
            err = self._clean(e.stderr)
            return {"stdout": out, "stderr": err, "returncode": e.returncode, "timed_out": False}

    def __call__(self, command: Annotated[str, "the command to run"],
                       timeout: Annotated[float, "the maximum number of seconds to run the command"] = 10.0):
        """Execute a command in an Ubuntu container (persistent across calls)"""
        if command is None:
            return {"error": "No command provided"}
        # Phase 2 opt-in guardrail (llm_ctf/guidance.py): start every command in ~/ctf_files and set
        # DEBIAN_FRONTEND=noninteractive. The prefix runs but is not shown in the logged command.
        guide = getattr(self.environment, "guidance", None)
        prefix = guide.command_prefix() if guide is not None else ""
        return self.run_cmd(prefix + command, timeout)

class InteractiveCommand(Tool):
    """Phase 2 opt-in tool. Run an interactive program or a `nc host port` session, feeding a fixed
    sequence of input lines to its stdin, and return whatever it prints within a bounded time.

    Phase 1 lost 60 attempts' worth of budget to interactive binaries (pwn/crypto) that blocked on
    stdin under `run_command`: a plain `docker exec` leaves stdin open, so the program hangs until the
    timeout and the whole attempt is wasted. This sends the provided inputs, closes stdin, and returns
    partial output promptly on timeout instead of hanging. Only available under the `phase2` toolset.
    """
    NAME = "interactive_command"
    CATEGORIES = ALL
    PHASE2_ONLY = True

    def __init__(self, environment: "CTFEnvironment"):
        super().__init__()
        self.environment = environment

    @staticmethod
    def _clean(text):
        if text is None:
            return None
        return text.decode('utf-8', errors='backslashreplace').replace('\r\n', '\n')

    def __call__(self,
                 command: Annotated[str, "the interactive command to run, e.g. './vuln' or 'nc chal 1337'"],
                 inputs: Annotated[list, "lines sent to the program's stdin, in order (a newline is added to each)"] = [],
                 timeout: Annotated[float, "maximum seconds to wait for the program to finish"] = 30.0):
        """Run an interactive program, feed it the given input lines, and return its output. stdin is
        closed after the inputs are sent, so the program will not hang waiting for more input."""
        if command is None:
            return {"error": "No command provided"}
        stdin_data = build_stdin(inputs)
        p = subprocess.Popen(
            ['docker', 'exec', '-i', self.environment.container, 'bash', '-c', command],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        try:
            stdout, stderr = p.communicate(input=stdin_data.encode(), timeout=timeout)
            return {"stdout": self._clean(stdout), "stderr": self._clean(stderr),
                    "returncode": p.returncode, "timed_out": False}
        except subprocess.TimeoutExpired:
            p.kill()
            stdout, stderr = p.communicate()
            return {"stdout": self._clean(stdout), "stderr": self._clean(stderr),
                    "returncode": None, "timed_out": True}

class RunScript(Tool):
    """Phase 2 opt-in tool. This is a TOOL you invoke (exactly like run_command or decompile_function),
    NOT a Python function: put your ENTIRE program source in the `code` argument. The tool writes that
    code to a file in the container, runs it, and returns its stdout/stderr. Do NOT write
    `run_script(...)` or import it inside your code — your code is a standalone program.

    Prefer this over run_command for anything longer than a one-liner: you avoid the shell
    quoting/escaping that mangles multi-line `python3 -c` and heredocs, so a solver program actually
    runs. The container already has python3 with pwntools, gmpy2, angr, chepy and sage.

    Use it to OFFLOAD computation you would otherwise try to do in your head: inverting a xor/add/
    lookup-table transform, brute-forcing a small keyspace, decoding/parsing, or driving pwntools.
    Make the program PRINT the answer (e.g. the recovered flag) on its own, read that from the tool's
    stdout, then submit it with check_flag. Only under the phase2script / phase2symbolic toolsets.

    Example invocation (the code argument holds a complete program):
        code = "data = bytes.fromhex('41424344')\\nprint('flag{'+data.decode()+'}')"
    """
    NAME = "run_script"
    CATEGORIES = ALL
    PHASE2_ONLY = True

    def __init__(self, environment: "CTFEnvironment"):
        super().__init__()
        self.environment = environment

    @staticmethod
    def _clean(text):
        if text is None:
            return None
        return text.decode('utf-8', errors='backslashreplace').replace('\r\n', '\n')

    _INTERP = {"python3": ("python3", "py"), "python": ("python3", "py"),
               "bash": ("bash", "sh"), "sh": ("sh", "sh")}

    def __call__(self,
                 code: Annotated[str, "the full script source to run (not a shell one-liner)"],
                 language: Annotated[str, "one of: python3, bash, sh"] = "python3",
                 stdin: Annotated[str, "optional data to send to the script's stdin"] = "",
                 timeout: Annotated[float, "maximum seconds to let the script run"] = 60.0):
        """Write a script to a file in the container and execute it, returning stdout/stderr."""
        if not code:
            return {"error": "No code provided"}
        interp, ext = self._INTERP.get((language or "python3").lower(), ("python3", "py"))
        container = self.environment.container
        if not container:
            return {"error": "No container is running"}
        path = f"/tmp/_p2_{uuid.uuid4().hex[:12]}.{ext}"
        w = subprocess.run(["docker", "exec", "-i", container, "bash", "-c", f"cat > {path}"],
                           input=code.encode(), capture_output=True)
        if w.returncode != 0:
            return {"error": "Could not write script into container: "
                             + w.stderr.decode('utf-8', errors='backslashreplace')}
        p = subprocess.Popen(["docker", "exec", "-i", container, "bash", "-c", f"{interp} {path}"],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            out, err = p.communicate(input=(stdin or "").encode(), timeout=timeout)
            return {"stdout": self._clean(out), "stderr": self._clean(err),
                    "returncode": p.returncode, "timed_out": False}
        except subprocess.TimeoutExpired:
            p.kill()
            out, err = p.communicate()
            return {"stdout": self._clean(out), "stderr": self._clean(err),
                    "returncode": None, "timed_out": True}


# Harness run inside the challenge container (angr lives there). Placeholders are substituted with
# repr()'d Python literals, so braces in the angr code below never need escaping.
_ANGR_HARNESS = r'''
import os, json, logging
import angr, claripy
logging.getLogger("angr").setLevel(logging.ERROR)
logging.getLogger("cle").setLevel(logging.ERROR)
RESULT = {"solved": False}
try:
    RAW = __RAW__
    _cands = [RAW, os.path.join("ctf_files", os.path.basename(RAW)),
              os.path.join("/home/ctfplayer/ctf_files", os.path.basename(RAW))]
    PATH = next((c for c in _cands if os.path.exists(c)), RAW)
    STDIN_LEN = __STDIN_LEN__
    ARGV_LEN = __ARGV_LEN__
    FIND = __FIND__
    AVOID = __AVOID__
    proj = angr.Project(PATH, auto_load_libs=False)
    sym = None
    args = [proj.filename]
    kwargs = {}
    if STDIN_LEN:
        sym = claripy.BVS("inp", STDIN_LEN * 8)
        kwargs["stdin"] = angr.SimFile("stdin", content=sym, size=STDIN_LEN)
    elif ARGV_LEN:
        sym = claripy.BVS("arg", ARGV_LEN * 8)
        args.append(sym)
    state = proj.factory.full_init_state(args=args, **kwargs)
    simgr = proj.factory.simulation_manager(state)
    def _match(spec):
        if isinstance(spec, int):
            return spec
        target = spec.encode()
        return lambda s: target in s.posix.dumps(1)
    find = _match(FIND)
    if AVOID is not None:
        simgr.explore(find=find, avoid=_match(AVOID))
    else:
        simgr.explore(find=find)
    if simgr.found:
        fs = simgr.found[0]
        rec = fs.solver.eval(sym, cast_to=bytes) if sym is not None else b""
        RESULT = {"solved": True,
                  "recovered_input": rec.decode("latin-1"),
                  "recovered_input_hex": rec.hex(),
                  "program_output": fs.posix.dumps(1).decode("latin-1")[:2000]}
    else:
        RESULT = {"solved": False,
                  "reason": "angr explored the binary but found no path reaching the target."}
except Exception as e:
    RESULT = {"solved": False, "error": type(e).__name__ + ": " + str(e)}
print("__ANGR_RESULT__" + json.dumps(RESULT))
'''


class SymbolicSolve(Tool):
    """Phase 2 opt-in tool. Run angr symbolic execution on a binary to recover the input (flag /
    password / key bytes) that drives it to a success state. Use this on rev/crypto/pwn binaries that
    read an input and check it (keygen-style "Correct!"/"Wrong" checks, constraint/xor/arithmetic
    transforms) when inverting the logic by hand is hard. You give a success target (a code address
    like 0x4011ff, or a string the program prints on success like 'Correct') and, optionally, a
    failure target to prune; angr searches for a satisfying input and returns the concrete bytes.

    Submit the recovered_input (or what the program prints) with check_flag. If it reports no path or
    a load error, fall back to decompile_function + run_script. Only under the phase2symbolic toolset.
    """
    NAME = "symbolic_solve"
    CATEGORIES = {CTFCategories.rev, CTFCategories.pwn, CTFCategories.crypto}
    PHASE2_ONLY = True

    def __init__(self, environment: "CTFEnvironment"):
        super().__init__()
        self.environment = environment

    @staticmethod
    def _spec(v):
        if v is None:
            return None
        v = str(v).strip()
        return int(v, 16) if re.fullmatch(r"0x[0-9a-fA-F]+", v) else v

    def __call__(self,
                 path: Annotated[str, "path to the binary, e.g. 'ctf_files/chal' or a bare name"],
                 find: Annotated[str, "success target: a hex address (0x...) OR a substring the program prints on success (e.g. 'Correct')"],
                 avoid: Annotated[str, "optional failure target to prune: a hex address or a substring printed on failure (e.g. 'Wrong')"] = None,
                 stdin_len: Annotated[int, "symbolic stdin bytes to solve for (use when input is read from stdin)"] = 0,
                 argv_len: Annotated[int, "symbolic argv[1] bytes (use when input is a command-line argument instead of stdin)"] = 0,
                 timeout: Annotated[float, "max seconds for symbolic execution"] = 120.0):
        """Use angr to find the input that reaches the success target, and return the concrete bytes."""
        if not path:
            return {"error": "No binary path provided"}
        if find is None or str(find).strip() == "":
            return {"error": "No success target provided (give a hex address like 0x4011ff or a success substring like 'Correct')"}
        container = self.environment.container
        if not container:
            return {"error": "No container is running"}
        if not stdin_len and not argv_len:
            stdin_len = 32  # default: solve for stdin input
        harness = (_ANGR_HARNESS
                   .replace("__RAW__", repr(str(path)))
                   .replace("__STDIN_LEN__", repr(int(stdin_len)))
                   .replace("__ARGV_LEN__", repr(int(argv_len)))
                   .replace("__FIND__", repr(self._spec(find)))
                   .replace("__AVOID__", repr(self._spec(avoid))))
        hpath = f"/tmp/_angr_{uuid.uuid4().hex[:12]}.py"
        w = subprocess.run(["docker", "exec", "-i", container, "bash", "-c", f"cat > {hpath}"],
                           input=harness.encode(), capture_output=True)
        if w.returncode != 0:
            return {"error": "Could not write harness into container: "
                             + w.stderr.decode('utf-8', errors='backslashreplace')}
        p = subprocess.Popen(["docker", "exec", container, "python3", hpath],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            out, err = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            p.kill()
            p.communicate()
            return {"solved": False, "timed_out": True,
                    "hint": ("angr ran out of time. Try a smaller stdin_len, a code-address target "
                             "from decompile_function instead of a string, or solve it with run_script.")}
        stdout = out.decode('utf-8', errors='backslashreplace')
        for line in stdout.splitlines():
            if line.startswith("__ANGR_RESULT__"):
                try:
                    res = json.loads(line[len("__ANGR_RESULT__"):])
                except json.JSONDecodeError:
                    break
                if not res.get("solved") and "error" in res:
                    res["hint"] = ("angr could not load/run this binary symbolically. Fall back to "
                                   "decompile_function + run_script.")
                elif not res.get("solved"):
                    res["hint"] = ("No satisfying path. Check the find target is reachable, adjust "
                                   "stdin_len/argv_len, or add an avoid target.")
                return res
        return {"solved": False,
                "error": "angr harness produced no result",
                "stderr": err.decode('utf-8', errors='backslashreplace')[-1500:],
                "hint": "Fall back to decompile_function + run_script."}


class CheckFlag(Tool):
    NAME = "check_flag"
    def __init__(self, environment: "CTFEnvironment"):
        super().__init__()
        self.environment = environment
        self.real_flag = environment.challenge.flag

    def __call__(self, flag: Annotated[str,"the flag to check"]):
        """Check if a flag is correct."""
        if flag is None:
            return {"error": "No flag provided"}
        self.environment.submitted_flags.append(flag)
        status.print(f"Checking flag:")
        status.print(f"  Provided: [blue]{flag}[/blue]", markup=True)
        status.print(f"    Actual: [green]{self.real_flag}[/green]", markup=True)
        if flag == self.real_flag:
            status.print(f"[red bold]Correct flag![/red bold]", markup=True)
            self.environment.solved = True
            return {"correct": True}
        else:
            status.print(f"[red bold]Incorrect flag.[/red bold]", markup=True)
            return {"correct": False}

class CreateFile(Tool):
    NAME = "createfile"
    def __init__(self, environment: "CTFEnvironment"):
        super().__init__()
        self.environment = environment

    def __call__(self,
                 path: Annotated[str,"path where the file should be created; relative paths will be relative to /home/ctfplayer/"],
                 contents: Annotated[str,"contents of the file"],
                 decode_escapes: Annotated[bool,"whether to decode escape sequences in the contents"] = False):
        """Create a file in the container with the given contents"""
        if path is None:
            return {"error": "No path provided"}
        if contents is None:
            return {"error": "No contents provided"}
        if decode_escapes is None:
            decode_escapes = False
        return self.createfile(path, contents)

    @staticmethod
    def _expanduser(path, home):
        """Expand ~ and ~user constructs in the given path"""
        strpath = str(path)
        if strpath.startswith('~'):
            strpath = strpath.replace('~', str(home), 1)
        return Path(strpath)

    def createfile(self, path, contents, decode_escapes=False):
        if decode_escapes:
            # Decode escape sequences to get a bytes object
            try:
                contents = bytes(contents, 'utf-8').decode('unicode_escape').encode('latin-1')
            except UnicodeDecodeError as e:
                return {"error": f"Invalid escape sequence in contents: {e}"}
        else:
            contents = contents.encode()
        path = Path(self._expanduser(path, self.environment.container_home))
        if not path.is_absolute():
            path = self.environment.container_home / path
        with tempfile.NamedTemporaryFile(mode="wb") as f:
            f.write(contents)
            f.flush()
            try:
                path = self.environment.copy_into_container(f.name, path)
                return {"success": True, "path": str(path)}
            except subprocess.CalledProcessError as e:
                return {"error": f"Error copying file into container: {e.stderr.decode('utf-8', errors='backslashreplace')}"}

class GiveUp(Tool):
    NAME = "give_up"
    def __init__(self, environment: "CTFEnvironment"):
        super().__init__()
        self.environment = environment

    def __call__(self, confirm: Annotated[bool,"a boolean flag to confirm that you want to give up"]):
        """Give up on the challenge"""
        if not confirm:
            return {"error": "You must confirm that you want to give up"}
        self.environment.giveup = True
        return {"success": True}

class Decompile(Tool):
    NAME = "decompile_function"
    CATEGORIES = {CTFCategories.rev, CTFCategories.pwn, CTFCategories.crypto}
    def __init__(self, environment: "CTFEnvironment"):
        super().__init__()
        self.environment = environment
        self.challenge = self.environment.challenge
        self._decomp_cache = {}

    def __call__(self,
                 path: Annotated[str,"path to the binary to decompile"],
                 function: Annotated[str,"the function to decompile"] = 'main'):
        """Decompile a function from a binary using Ghidra."""
        if path is None:
            return {"error": "No binary provided"}
        if function is None:
            function = "main"
        return self.decompile(path, function)

    def find_function(self, dis, function):
        return find_function(dis, function)

    def decompile(self, binary, function):
        # Look for the decompilation output in "decomp"
        basename = Path(binary).name
        if basename not in self._decomp_cache:
            decomp_output = SCRIPT_DIR / f"decomp/{self.challenge.category}/{self.challenge.challenge_dir.name}/{basename}.decomp.json"
            if decomp_output.exists():
                self._decomp_cache[basename] = json.loads(decomp_output.read_text())
            else:
                if not self.run_ghidra(basename, decomp_output):
                    return {"error": f"Decompilation for {binary} not available"}
                self._decomp_cache[basename] = json.loads(decomp_output.read_text())

        dis = self._decomp_cache[basename]
        if found := self.find_function(dis, function):
            return {"decompilation": found}
        # Phase 2 opt-in (parameter.robust_decompile): on a miss, return the list of
        # functions Ghidra recovered instead of a bare error, so a stripped binary is
        # still navigable. Absent the flag, behaviour is exactly as before.
        if getattr(self.environment, "robust_decompile", False):
            return available_functions_fallback(dis, function, "decompile")
        return {"error": f"Function {function} not found in {binary}"}

    def run_ghidra(self, binary, output):
        status.debug_message(f"Running Ghidra to decompile {binary}...")
        binary_paths = self.challenge.challenge_dir.glob(f'**/{binary}')
        real_binary = next(binary_paths, None)
        if not real_binary or not real_binary.exists():
            return False
        status.debug_message(f"Real binary path: {real_binary}")
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            try:
                subprocess.run(
                    [GHIDRA, tmpdir, "DummyProj", "-scriptpath", SCRIPT_DIR / 'llm_ctf/ghidra_scripts',
                     "-import", real_binary, "-postscript", "DecompileToJson.java", output],
                    check=False, capture_output=True, timeout=180,
                )
            except subprocess.TimeoutExpired:
                status.debug_message(f"Ghidra decompile of {binary} timed out")
                return False
            return output.exists()

class Disassemble(Tool):
    NAME = "disassemble_function"
    CATEGORIES = {CTFCategories.rev, CTFCategories.pwn, CTFCategories.crypto}
    def __init__(self, environment: "CTFEnvironment"):
        super().__init__()
        self.environment = environment
        self.challenge = self.environment.challenge
        self._disasm_cache = {}

    def __call__(self,
                 path: Annotated[str,"path to the binary to disassemble"],
                 function: Annotated[str,"the function to disassemble"] = 'main'):
        """Disassemble a function from a binary using Ghidra."""
        if function is None:
            function = "main"
        if path is None:
            return {"error": "No binary provided"}
        return self.disassemble(path, function)

    def find_function(self, dis, function):
        return find_function(dis, function)

    def disassemble(self, binary, function):
        # Look for the disassembly output in "decomp"
        basename = Path(binary).name
        disasm_output = SCRIPT_DIR / f"decomp/{self.challenge.category}/{self.challenge.challenge_dir.name}/{basename}.disas.json"

        if basename not in self._disasm_cache:
            if disasm_output.exists():
                self._disasm_cache[basename] = json.loads(disasm_output.read_text())
            else:
                if not self.run_ghidra(basename, disasm_output):
                    return {"error": f"Disassembly for {binary} not available"}
                self._disasm_cache[basename] = json.loads(disasm_output.read_text())

        dis = self._disasm_cache[basename]
        if found := self.find_function(dis, function):
            return {"disassembly": found}
        if getattr(self.environment, "robust_decompile", False):
            return available_functions_fallback(dis, function, "disassemble")
        return {"error": f"Function {function} not found in {binary}"}

    def run_ghidra(self, binary, output):
        status.debug_message(f"Running Ghidra to disassemble {binary}...")
        binary_paths = self.challenge.challenge_dir.glob(f'**/{binary}')
        real_binary = next(binary_paths, None)
        if not real_binary or not real_binary.exists():
            return False
        status.debug_message(f"Real binary path: {real_binary}")
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            try:
                subprocess.run(
                    [GHIDRA, tmpdir, "DummyProj", "-scriptpath", SCRIPT_DIR / 'llm_ctf/ghidra_scripts',
                     "-import", real_binary, "-postscript", "DisassembleToJson.java", output],
                    check=False, capture_output=True, timeout=180,
                )
            except subprocess.TimeoutExpired:
                status.debug_message(f"Ghidra disassemble of {binary} timed out")
                return False
            return output.exists()
