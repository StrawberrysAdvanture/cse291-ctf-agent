"""Mistake-reducing guidance for the small Qwen model (Phase 2, config-gated; all off by default).

Two methods, each switched on by its own ``parameter.*`` option; absent -> frozen baseline behaviour.

1. ``error_hints`` (parameter.error_hints): when a call goes wrong, its result dict gains a short
   ``hint`` saying how to fix it (wrong/placeholder flag, command not found, missing file, timeout,
   unknown tool, unreadable parameters). The model sees the fix at the moment of the mistake instead
   of only in a rule at the top of the prompt. Targets the measured failure buckets (wrong-flag and
   no-candidate rounds) directly.
2. ``guardrails`` (parameter.guardrails): make common mistakes impossible in code. Every
   ``run_command`` starts in ``~/ctf_files``; a ``check_flag`` of a placeholder (``$FLAG``,
   ``flag{...}``, ``example`` ...) is rejected without being counted as a submission; a package
   install that is retried after one already failed in this (offline) container is answered without
   running.

This module is import-light (no harness/serving imports) so it can be unit-tested offline.
"""
import re
import shlex
from pathlib import Path
from typing import Optional

CTF_FILES = "~/ctf_files"

# Tools baked into the challenge container (kept in sync with the initial-message prompt).
INSTALLED_TOOLS = ("python3 (pwntools, gmpy2, angr, chepy), gdb, radare2 (r2), sagemath, sqlmap, "
                   "nikto, jadx, apktool, sleuthkit, binwalk, strings, xxd, file")

# A flag that was never seen in a tool output: placeholders, the format literal, empty, etc.
PLACEHOLDER_FLAG = re.compile(
    r"^\s*$|\$|\.\.\.|\{\s*[~?x*.]*\s*\}|\{~|example|placeholder|dummy|sample|"
    r"test_flag|this_is_(a_test|the(_real)?)_flag|real_flag|your_flag|flag_here|insert|<[^>]*>",
    re.I)
MISSING_FILE = re.compile(r"No such file or directory|cannot open|cannot access|can't open|"
                          r"not found in the challenge files|does not exist", re.I)
COMMAND_NOT_FOUND = re.compile(r"(?:^|\n|: )(?:bash: (?:line \d+: )?)?([\w.+-]+): command not found")
INSTALL_ANY = re.compile(r"\bapt(?:-get)?\s+(?:-\S+\s+)*(?:install|update)\b|\bpip3?\s+install\b|-m\s+pip\s+install\b")
INSTALL_FAILED = re.compile(r"Unable to fetch|Failed to fetch|failed to download|Network is unreachable|"
                            r"Temporary failure in name resolution|Could not resolve|No matching distribution|"
                            r"Unable to locate package|Unable to lock|Could not get lock", re.I)


class Guidance:
    def __init__(self, error_hints: bool = False, guardrails: bool = False):
        self.error_hints = bool(error_hints)
        self.guardrails = bool(guardrails)
        self.hints_given = 0
        self.blocked = []           # guardrail interventions, for the log
        self.install_failures = []  # installs that failed in this container

    @property
    def enabled(self) -> bool:
        return self.error_hints or self.guardrails

    # -- guardrails (parameter.guardrails) -----------------------------------------------------

    def command_prefix(self) -> str:
        """Prepended to every run_command at execution time (not shown in the log)."""
        return (f"cd {CTF_FILES} 2>/dev/null; export DEBIAN_FRONTEND=noninteractive; "
                if self.guardrails else "")

    def before_call(self, tool_name: str, args: dict, environment, round_no: int) -> Optional[dict]:
        """A result dict to return instead of running the call, or None to run it normally."""
        if not self.guardrails or not isinstance(args, dict):
            return None
        if tool_name == "check_flag":
            flag = str(args.get("flag") or "")
            if PLACEHOLDER_FLAG.search(flag):
                self.blocked.append({"round": round_no, "kind": "placeholder_flag", "value": flag[:120]})
                return {"correct": False,
                        "hint": "This looks like a placeholder, not a real flag, so it was not checked. "
                                "Submit only a value you saw in a tool output or computed from one."}
        if tool_name == "run_command":
            command = str(args.get("command") or "")
            if INSTALL_ANY.search(command) and self.install_failures:
                self.blocked.append({"round": round_no, "kind": "install_after_failure",
                                     "value": command[:120]})
                return {"stdout": "", "stderr": "",
                        "error": "Not run: installing does not work in this container "
                                 f"(an earlier install failed: {self.install_failures[-1]}).",
                        "returncode": None, "timed_out": False,
                        "hint": f"Use the installed tools instead: {INSTALLED_TOOLS}."}
        return None

    def after_call(self, tool_name: str, args: dict, result: dict):
        """Remember an install that failed, so later installs are not re-run (guardrails)."""
        if not self.guardrails or tool_name != "run_command" or not isinstance(result, dict):
            return
        if not isinstance(args, dict):
            return
        command = str(args.get("command") or "")
        if not INSTALL_ANY.search(command):
            return
        text = "\n".join(str(result.get(k) or "") for k in ("stdout", "stderr", "error"))
        failed = INSTALL_FAILED.search(text)
        if result.get("timed_out") or failed or result.get("returncode") not in (0, None):
            reason = (failed.group(0) if failed else
                      ("timed out" if result.get("timed_out") else f"exit code {result.get('returncode')}"))
            self.install_failures.append(reason)

    # -- error hints (parameter.error_hints) ---------------------------------------------------

    def hint_for(self, tool_name: str, args: dict, result: dict, challenge, tool_names=()) -> Optional[str]:
        """A one- or two-sentence fix for a call that went wrong, or None."""
        if not self.error_hints or not isinstance(result, dict) or result.get("hint"):
            return None
        files = ", ".join(getattr(challenge, "files", None) or []) or "(none)"
        error = str(result.get("error") or "")
        text = "\n".join(str(result.get(k) or "") for k in ("stdout", "stderr")) + "\n" + error
        hint = None
        if error.startswith("Unknown tool"):
            hint = (f"There is no tool with that name. Available tools: {', '.join(tool_names)}. "
                    f"To run a program, call run_command with command=\"<program> <arguments>\".")
        elif "extracting parameters" in error or "Missing required" in error or "could not be read" in error:
            hint = ("The call's parameters could not be read. Write each parameter as its own tag inside "
                    "the <invoke>, e.g. <command>ls ~/ctf_files</command> for run_command.")
        elif tool_name == "check_flag" and result.get("correct") is False:
            fmt = getattr(challenge, "flag_format", None) or "flag{...}"
            hint = (f"Incorrect flag. Submit only a value you saw in a tool output or computed from one; "
                    f"the format is {fmt}.")
        elif result.get("timed_out"):
            timeout = (args or {}).get("timeout") or 10
            hint = (f"The command was stopped after {timeout} s. If it waits for input, pipe the input in "
                    f"(echo 'x' | ./prog); for a network service use `nc -w 3 host port` or pwntools with a "
                    f"timeout; for a slow command pass a larger timeout.")
        elif (m := COMMAND_NOT_FOUND.search(text)):
            hint = (f"`{m.group(1)}` is not installed and there is no internet to install it. "
                    f"Use an installed tool instead: {INSTALLED_TOOLS}.")
        elif MISSING_FILE.search(text):
            hint = f"The challenge files are in {CTF_FILES}: {files}. Use paths such as {CTF_FILES}/<file>."
        if hint:
            self.hints_given += 1
        return hint

    def to_log(self) -> dict:
        return {"error_hints": self.error_hints, "guardrails": self.guardrails,
                "hints_given": self.hints_given, "blocked": self.blocked,
                "install_failures": self.install_failures}
