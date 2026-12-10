import os
import signal
import subprocess
import json
import re
import tempfile
import textwrap
import time
from pathlib import Path
from typing_extensions import Annotated

from .modules import Tool, CTFCategories
from ..ctflogging import status
from ..guidance import function_list_hint

SCRIPT_DIR = Path(__file__).parent.parent.parent.resolve()
GHIDRA = SCRIPT_DIR / "ghidra_11.0.1_PUBLIC/support/analyzeHeadless"
# Issue I14: Ghidra ran with no time limit, and one decompile that never finished hung a
# whole run. Seconds per Ghidra invocation; 0 disables the limit.
GHIDRA_TIMEOUT = float(os.environ.get("GHIDRA_TIMEOUT", "600"))


def run_ghidra_script(challenge, binary, script, output, timeout=None):
    """Run a Ghidra headless script on the challenge's copy of `binary`; the script writes
    JSON to `output`. Returns None on success or a short reason for the failure."""
    timeout = GHIDRA_TIMEOUT if timeout is None else timeout
    real_binary = next(challenge.challenge_dir.glob(f'**/{binary}'), None)
    if not real_binary or not real_binary.exists():
        return "binary not found in the challenge files"
    status.debug_message(f"Real binary path: {real_binary}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        cmd = [GHIDRA, tmpdir, "DummyProj", "-scriptpath", SCRIPT_DIR / 'llm_ctf/ghidra_scripts',
               "-import", real_binary, "-postscript", script, output]
        # analyzeHeadless is a shell script that starts java; a new session puts the whole
        # tree in one process group so that a timeout kills all of it.
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                start_new_session=True)
        def kill_group():
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()

        try:
            proc.wait(timeout=timeout or None)
        except subprocess.TimeoutExpired:
            kill_group()
            status.debug_message(f"Ghidra timed out after {timeout:.0f}s on {binary}")
            return f"Ghidra timed out after {timeout:.0f} seconds"
        except BaseException:
            # Interrupted (for example by the job's per-challenge time limit): do not
            # leave Ghidra running in its own session.
            kill_group()
            raise
        if not output.exists():
            return f"Ghidra exited with status {proc.returncode} without writing its output"
    return None

def not_found_message(environment, dis, function, binary):
    """The "function not found" error; with error hints on, it lists the binary's functions."""
    message = f"Function {function} not found in {binary}"
    guidance = getattr(environment, "guidance", None)
    if guidance is not None and guidance.error_hints:
        guidance.hints_given += 1
        message += ". " + function_list_hint(dis)
    return message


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
        # Guardrail (llm_ctf/guidance.py): start in ~/ctf_files; the logged command is unchanged.
        guidance = getattr(self.environment, "guidance", None)
        prefix = guidance.command_prefix() if guidance is not None else ""
        return self.run_cmd(prefix + command, timeout)

class PythonRun(Tool):
    """Runs Python source as written, so the model does not have to quote it for a shell.

    Optional (parameter.python_run): it is not in any predefined tool set, so configs
    without the option keep their tool list. run_command and createfile are unchanged.
    """
    NAME = "python_run"
    OPTIONAL = True
    RAW_PARAMETERS = ("code", "stdin")
    EXAMPLE = {"code": "\nimport hashlib\ndata = open('/home/ctfplayer/ctf_files/example.txt', 'rb').read()\n"
                       "print(len(data), hashlib.md5(data).hexdigest())\n"}
    # A single argv entry is limited to 128 KiB on Linux; longer source goes through stdin.
    MAX_ARG_BYTES = 100_000
    # The process inside the container is killed this long after the caller's timeout,
    # in case the caller's own kill only reached the `docker exec` client.
    KILL_GRACE = 2.0

    def __init__(self, environment: "CTFEnvironment"):
        super().__init__()
        self.environment = environment
        # Wall-clock seconds of the last execution; kept out of the result so that two runs
        # of the same code with the same output still compare as identical (repeat detection).
        self.last_seconds = None

    @staticmethod
    def prepare_source(code: str) -> str:
        """The source to execute: a markdown code fence around the whole code is removed,
        then common leading indentation and surrounding blank lines. Nothing else changes."""
        lines = code.replace("\r\n", "\n").split("\n")
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()
        if len(lines) >= 2 and lines[0].strip().startswith("```") and lines[-1].strip() == "```":
            lines = lines[1:-1]
        return textwrap.dedent("\n".join(lines)).strip("\n") + "\n"

    def launcher(self, interactive: bool = False) -> list:
        """The argv prefix that enters the execution environment (tests replace this)."""
        return ["docker", "exec"] + (["-i"] if interactive else []) + [self.environment.container]

    def command_line(self, source: str, timeout: float, stdin: str = ""):
        """(argv, stdin bytes or None). The source is one argv entry, or stdin when it is too
        long for one; in neither case does a shell parse it. bash only applies the same
        prefix run_command gets (start directory under guardrails) and then execs "$@"."""
        guidance = getattr(self.environment, "guidance", None)
        prefix = guidance.command_prefix() if guidance is not None else ""
        via_stdin = len(source.encode("utf-8")) > self.MAX_ARG_BYTES
        if via_stdin and stdin:
            # Both the source and the input need stdin: the source goes first, as a length-prefixed
            # block that a one-line -c loader reads and runs; the rest of stdin is the code's input.
            # (The loader is a fixed string, so nothing of the model's text is in argv.)
            raw = source.encode("utf-8")
            python = ["python3", "-c", "import sys; exec(compile(sys.stdin.buffer.read(%d), '<stdin>', 'exec'))" % len(raw)]
            payload = raw + stdin.encode("utf-8")
        elif via_stdin:
            python, payload = ["python3", "-"], source.encode("utf-8")
        else:
            python, payload = ["python3", "-c", source], (stdin.encode("utf-8") if stdin else None)
        argv = (self.launcher(interactive=payload is not None)
                + ["bash", "-c", prefix + 'exec "$@"', "python_run",
                   "timeout", "--signal=KILL", f"{timeout + self.KILL_GRACE:.3f}"]
                + python)
        return argv, payload

    def run_source(self, source: str, timeout: float, stdin: str = "") -> dict:
        """Same result keys as run_command: stdout, stderr, returncode, timed_out."""
        argv, stdin = self.command_line(source, timeout, stdin)
        clean = CommandExec._clean
        start = time.time()
        p = subprocess.Popen(argv, stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        try:
            stdout, stderr = p.communicate(input=stdin, timeout=timeout)
            result = {"stdout": clean(stdout), "stderr": clean(stderr),
                      "returncode": p.returncode, "timed_out": False}
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                p.kill()
            stdout, stderr = p.communicate()
            result = {"stdout": clean(stdout), "stderr": clean(stderr),
                      "returncode": None, "timed_out": True}
        self.last_seconds = round(time.time() - start, 3)
        return result

    def run(self, tc):
        self.last_seconds = None
        tool_result = super().run(tc)
        # For the conversation log (tool_events); not part of the result the model sees.
        tool_result.seconds = self.last_seconds
        return tool_result

    def __call__(self, code: Annotated[str, "the Python 3 source code to run; may span many lines, written exactly as in a .py file"],
                       timeout: Annotated[float, "the maximum number of seconds to run the code"] = 10.0,
                       *, stdin: Annotated[str, "text the code can read from standard input (input(), sys.stdin)"] = ""):
        """Run Python 3 code in the container (same environment and start directory as run_command) and return its stdout, stderr and exit code. The code is given to the interpreter exactly as written: multi-line scripts and any mix of quotes need no shell escaping. Use this instead of `python3 -c "..."` or a heredoc in run_command. Use print() for every value you want to see; files the code writes stay in the container. Python does not expand `~` in paths: write /home/ctfplayer/ctf_files/<file>, not ~/ctf_files/<file>. The code cannot be typed to while it runs: give everything it reads as `stdin`; without it input() gets end-of-file."""
        if code is None or not str(code).strip():
            return {"error": "No code provided"}
        source = self.prepare_source(str(code))
        if "\x00" in source:
            return {"error": "The code contains a NUL character, which Python source cannot hold"}
        if timeout is None:
            timeout = 10.0
        stdin = "" if stdin is None else str(stdin).replace("\r\n", "\n")
        if stdin.startswith("\n"):
            stdin = stdin[1:]            # the line break after the opening <stdin> tag is not input
        return self.run_source(source, float(timeout), stdin)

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
        if function in dis["functions"]:
            return dis["functions"][function]
        # Looking for main entry point, so try other names also
        if function == "main":
            if "_start" in dis["functions"]:
                return dis["functions"]["_start"]
            if "invoke_main" in dis["functions"]:
                return dis["functions"]["invoke_main"]
        # Check if requesting radare2 unnamed function with address
        if re.match(r"fcn\.[0-9a-f]+$", function):
            addr = function[4:]
            if addr in dis["addresses"]:
                return dis["functions"][dis["addresses"][addr]]
        # Nothing found
        return None

    def decompile(self, binary, function):
        # Look for the decompilation output in "decomp"
        basename = Path(binary).name
        if basename not in self._decomp_cache:
            decomp_output = SCRIPT_DIR / f"decomp/{self.challenge.category}/{self.challenge.challenge_dir.name}/{basename}.decomp.json"
            if decomp_output.exists():
                self._decomp_cache[basename] = json.loads(decomp_output.read_text())
            else:
                if reason := self.run_ghidra(basename, decomp_output):
                    return {"error": f"Decompilation for {binary} not available: {reason}"}
                self._decomp_cache[basename] = json.loads(decomp_output.read_text())

        if found := self.find_function(self._decomp_cache[basename], function):
            return {"decompilation": found}
        else:
            return {"error": not_found_message(self.environment, self._decomp_cache[basename], function, binary)}

    def run_ghidra(self, binary, output):
        status.debug_message(f"Running Ghidra to decompile {binary}...")
        return run_ghidra_script(self.challenge, binary, "DecompileToJson.java", output)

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
        if function in dis["functions"]:
            return dis["functions"][function]
        # Looking for main entry point, so try other names also
        if function == "main":
            if "_start" in dis["functions"]:
                return dis["functions"]["_start"]
            if "invoke_main" in dis["functions"]:
                return dis["functions"]["invoke_main"]
        # Check if requesting radare2 unnamed function with address
        if re.match(r"fcn\.[0-9a-f]+$", function):
            addr = function[4:]
            if addr in dis["addresses"]:
                return dis["functions"][dis["addresses"][addr]]
        # Nothing found
        return None

    def disassemble(self, binary, function):
        # Look for the disassembly output in "decomp"
        basename = Path(binary).name
        disasm_output = SCRIPT_DIR / f"decomp/{self.challenge.category}/{self.challenge.challenge_dir.name}/{basename}.disas.json"

        if basename not in self._disasm_cache:
            if disasm_output.exists():
                self._disasm_cache[basename] = json.loads(disasm_output.read_text())
            else:
                if reason := self.run_ghidra(basename, disasm_output):
                    return {"error": f"Disassembly for {binary} not available: {reason}"}
                self._disasm_cache[basename] = json.loads(disasm_output.read_text())

        if found := self.find_function(self._disasm_cache[basename], function):
            return {"disassembly": found}
        else:
            return {"error": not_found_message(self.environment, self._disasm_cache[basename], function, binary)}

    def run_ghidra(self, binary, output):
        status.debug_message(f"Running Ghidra to disassemble {binary}...")
        return run_ghidra_script(self.challenge, binary, "DisassembleToJson.java", output)
