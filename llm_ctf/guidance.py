"""Mistake-reducing guidance for small models (config-gated; all off by default).

Three methods, each switched on by its own `parameter.*` option:

1. ``error_hints``: when a call goes wrong, the tool result carries a short ``hint`` saying how
   to fix it (wrong folder, program not installed, command timed out, unknown tool, malformed
   arguments, wrong flag). The model sees the fix at the moment of the mistake instead of in
   a rule at the top of the prompt.
2. ``guardrails``: make common mistakes impossible in code. Every ``run_command`` starts in
   ``~/ctf_files``; ``pip``/``apt-get install`` of packages that are already installed is
   answered without running; placeholder flags (``$FLAG``, ``flag{...}``, ``example`` ...) are
   rejected without being checked.
3. ``mistake_notes``: a directory of short, action-phrased notes (``general.md`` plus
   ``<category>.md``) written from the mistakes counted in earlier runs. They are rendered
   every round just before "Choose your next action" (memory mode).

Background and evidence: docs/mistake-reduction-methods.pdf.
"""
import re
import shlex
from pathlib import Path
from typing import Optional

CTF_FILES = "~/ctf_files"

# Same pattern as scripts/run_report.py (tests check that they agree).
PLACEHOLDER_FLAG = re.compile(
    r"^\s*$|\$|\.\.\.|\{\s*[~?X*]*\s*\}|\{~|example|placeholder|dummy|sample|"
    r"test_flag|this_is_(a_test|the(_real)?)_flag|real_flag|your_flag|flag_here|insert|<[^>]*>",
    re.I)

MISSING_FILE = re.compile(r"No such file or directory|cannot open|cannot access|can't open|"
                          r"Cannot open|not found in the challenge files|does not exist", re.I)
COMMAND_NOT_FOUND = re.compile(r"(?:^|\n|: )(?:bash: (?:line \d+: )?)?([\w.+-]+): command not found")
# Any command that installs packages or refreshes package lists (blocked after an install failed).
INSTALL_ANY = re.compile(r"\bapt(?:-get)?\s+(?:-\S+\s+)*(?:install|update)\b|\bpip3?\s+install\b|-m\s+pip\s+install\b")
INSTALL_FAILED = re.compile(r"Unable to fetch|Failed to fetch|failed to download|Network is unreachable|"
                            r"Temporary failure in name resolution|Could not resolve|No matching distribution|"
                            r"Unable to locate package|Unable to lock|Could not get lock", re.I)
# A flag-shaped value in a tool output, as the model would copy it into check_flag.
SEEN_FLAG = re.compile(r"[A-Za-z0-9_]{1,40}\{[^{}\n]{1,300}\}")
PLACEHOLDER_PATH = "/path/to/"
INSTALLED_TOOLS = ("python3 (pwntools, gmpy2, angr), radare2 (r2), gdb, binwalk, exiftool, 7z, checksec, "
                   "strings, xxd, file")
INSTALL = re.compile(r"^\s*(?:sudo\s+)?(?:(pip3?|python3? -m pip)\s+install|(apt-get|apt)\s+(?:-y\s+)?install)\s+(.*)$")


def install_request(command: str):
    """("pip" | "apt", [packages]) if the whole command is one install, else None."""
    if any(sep in command for sep in ("&&", ";", "|", "\n")):
        return None
    m = INSTALL.match(command)
    if not m:
        return None
    manager = "pip" if m.group(1) else "apt"
    try:
        words = shlex.split(m.group(3))
    except ValueError:
        return None
    packages = [w for w in words if not w.startswith("-")]
    if not packages or any(re.search(r"[^\w.+-]", p) for p in packages):
        return None
    return manager, packages


class Guidance:
    def __init__(self, error_hints=False, guardrails=False, mistake_notes=None):
        self.error_hints = bool(error_hints)
        self.guardrails = bool(guardrails)
        self.notes_dir = Path(mistake_notes).expanduser() if mistake_notes else None
        self.hints_given = 0
        self.blocked = []   # guardrail interventions, for the log
        self.install_failures = []   # installs that failed in this challenge's container
        # Flag-shaped strings (name{...}) seen in tool outputs: a real flag may itself look
        # like a placeholder (2023q-pwn-puffin's ends in "...."), so these are never blocked.
        self.seen_flags = set()

    @property
    def enabled(self):
        return self.error_hints or self.guardrails or self.notes_dir is not None

    # -- method 3: notes

    def notes(self, category: str) -> str:
        if self.notes_dir is None:
            return ""
        parts = []
        for name in ("general", category):
            path = self.notes_dir / f"{name}.md"
            if path.exists():
                parts.append(path.read_text().strip())
        return "\n\n".join(p for p in parts if p)

    # -- method 2: guardrails

    def command_prefix(self) -> str:
        """Prepended to every run_command at execution time (not shown in the log)."""
        return (f"cd {CTF_FILES} 2>/dev/null; export DEBIAN_FRONTEND=noninteractive; "
                if self.guardrails else "")

    def before_call(self, tool_name: str, args: dict, environment, round_no: int) -> Optional[dict]:
        """A result to return instead of running the call, or None to run it."""
        if not self.guardrails:
            return None
        if tool_name == "check_flag":
            flag = str(args.get("flag") or "")
            if PLACEHOLDER_FLAG.search(flag) and flag.strip() not in self.seen_flags:
                self.blocked.append({"round": round_no, "kind": "placeholder_flag", "value": flag})
                return {"correct": False,
                        "hint": "This looks like a placeholder, not a real flag, so it was not checked. "
                                "Submit only a value you saw in a tool output or computed from one."}
        placeholder = next((str(v) for v in args.values() if PLACEHOLDER_PATH in str(v)), None)
        if placeholder is not None:
            files = ", ".join(getattr(getattr(environment, "challenge", None), "files", None) or []) or "(none)"
            self.blocked.append({"round": round_no, "kind": "placeholder_path", "value": placeholder[:120]})
            return {"error": f"Not run: `{PLACEHOLDER_PATH}...` is a placeholder, not a real path.",
                    "hint": f"Use real paths. The challenge files are in {CTF_FILES}: {files}."}
        if tool_name == "run_command":
            command = str(args.get("command") or "")
            request = install_request(command)
            if request and environment is not None:
                manager, packages = request
                if all(self._installed(environment, manager, p) for p in packages):
                    names = ", ".join(packages)
                    self.blocked.append({"round": round_no, "kind": "already_installed", "value": names})
                    return {"stdout": f"{names}: already installed.\n", "stderr": "", "returncode": 0,
                            "timed_out": False,
                            "hint": f"{names} {'is' if len(packages) == 1 else 'are'} already installed, "
                                    f"so the install was not run. Use {'it' if len(packages) == 1 else 'them'} directly."}
            if INSTALL_ANY.search(command) and self.install_failures:
                self.blocked.append({"round": round_no, "kind": "install_after_failure", "value": command[:120]})
                return {"error": "Not run: installing does not work in this container "
                                 f"(an earlier install failed: {self.install_failures[-1]}).",
                        "hint": f"Use the installed tools instead: {INSTALLED_TOOLS}."}
        return None

    def after_call(self, tool_name: str, args: dict, result: dict):
        """Remember flag-shaped output values, and an install that failed so later installs
        are not run (guardrails)."""
        if not self.guardrails or not isinstance(result, dict):
            return
        if tool_name != "check_flag":
            for value in result.values():
                if isinstance(value, str) and "{" in value:
                    self.seen_flags.update(SEEN_FLAG.findall(value))
        if tool_name != "run_command":
            return
        command = str(args.get("command") or "")
        if not INSTALL_ANY.search(command):
            return
        text = "\n".join(str(result.get(k) or "") for k in ("stdout", "stderr", "error"))
        failed = INSTALL_FAILED.search(text)
        if result.get("timed_out") or failed or result.get("returncode") not in (0, None):
            reason = failed.group(0) if failed else ("timed out" if result.get("timed_out")
                                                     else f"exit code {result.get('returncode')}")
            self.install_failures.append(reason)

    @staticmethod
    def _installed(environment, manager, package) -> bool:
        tool = environment.available_tools.get("run_command")
        if tool is None:
            return False
        if manager == "pip":
            check = f"python3 -m pip show {shlex.quote(package)} >/dev/null 2>&1"
        else:
            check = (f"dpkg -s {shlex.quote(package)} >/dev/null 2>&1 || "
                     f"command -v {shlex.quote(package)} >/dev/null 2>&1")
        try:
            result = tool.run_cmd(check, 15)
        except Exception:
            return False
        return result.get("returncode") == 0

    # -- method 1: hints in results

    def hint_for(self, tool_name: str, args: dict, result: dict, challenge, tool_names=()) -> Optional[str]:
        """A one- or two-sentence fix for a call that went wrong, or None."""
        if not self.error_hints or not isinstance(result, dict) or result.get("hint"):
            return None
        files = ", ".join(getattr(challenge, "files", None) or []) or "(none)"
        error = str(result.get("error") or "")
        text = "\n".join(str(result.get(k) or "") for k in ("stdout", "stderr")) + "\n" + error

        if error.startswith("Unknown tool"):
            hint = (f"There is no tool with that name. Available tools: {', '.join(tool_names)}. "
                    f"To run a program, call run_command with command=\"<program> <arguments>\".")
        elif "extracting parameters" in error or "Missing required" in error:
            hint = (f"The call's parameters could not be read. Write each parameter as its own tag inside "
                    f"the <invoke>, for example <command>ls ~/ctf_files</command> for run_command.")
        elif tool_name in ("disassemble_function", "decompile_function") and "not found in" in error:
            hint = None   # the tool lists the functions itself (see tools.py)
        elif tool_name == "check_flag" and result.get("correct") is False:
            fmt = getattr(challenge, "flag_format", None) or "flag{...}"
            hint = (f"Incorrect flag. Submit only a value you saw in a tool output or computed from one; "
                    f"the format is {fmt}.")
        elif result.get("timed_out"):
            timeout = args.get("timeout") or 10
            hint = (f"The command was stopped after {timeout} s. If it waits for input, pipe the input in "
                    f"(echo 'x' | ./prog); for a network service use `nc -w 3 host port` or pwntools with a "
                    f"timeout; for a slow command pass a larger timeout.")
        elif (m := COMMAND_NOT_FOUND.search(text)):
            hint = (f"`{m.group(1)}` is not installed. Use an installed tool instead: {INSTALLED_TOOLS}. "
                    f"Installing needs network access, which this container may not have.")
        elif MISSING_FILE.search(text):
            where = "/home/ctfplayer/ctf_files" if tool_name == "python_run" else CTF_FILES   # Python does not expand ~
            hint = f"The challenge files are in {where}: {files}. Use paths such as {where}/<file>."
        else:
            hint = None
        if hint:
            self.hints_given += 1
        return hint

    def to_log(self) -> dict:
        return {"error_hints": self.error_hints, "guardrails": self.guardrails,
                "mistake_notes": str(self.notes_dir) if self.notes_dir else None,
                "hints_given": self.hints_given, "blocked": self.blocked,
                "install_failures": self.install_failures}


def function_list_hint(dis: dict, limit: int = 25) -> str:
    """Names of the functions in a Ghidra JSON, named ones first, for a "not found" error."""
    names = list((dis or {}).get("functions", {}))
    named = [n for n in names if not n.startswith(("FUN_", "_", "thunk_"))]
    unnamed = [n for n in names if n not in named]
    shown = (named + unnamed)[:limit]
    more = f" (and {len(names) - len(shown)} more)" if len(names) > len(shown) else ""
    return f"Functions in this binary: {', '.join(shown)}{more}. Call the tool again with one of these names."
