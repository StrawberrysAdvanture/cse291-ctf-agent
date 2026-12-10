"""Offline tests for the Phase 2 guidance levers (llm_ctf/guidance.py) and the lenient
program-named tool-call rerouting (llm_ctf/toolcall_repair.py). No GPU, container, or model."""
from types import SimpleNamespace

from bs4 import BeautifulSoup

from llm_ctf.guidance import Guidance
from llm_ctf.toolcall_repair import extract_invoke_params, reroute_command


CHAL = SimpleNamespace(files=["chal.bin", "note.txt"], flag_format="flag{...}")
TOOLS = ["run_command", "check_flag", "decompile_function", "disassemble_function", "createfile"]


# --- off by default ------------------------------------------------------------------------

def test_disabled_is_noop():
    g = Guidance()  # both off
    assert not g.enabled
    assert g.command_prefix() == ""
    assert g.before_call("check_flag", {"flag": "flag{...}"}, None, 1) is None
    assert g.hint_for("run_command", {}, {"error": "x: command not found"}, CHAL, TOOLS) is None


# --- guardrails ----------------------------------------------------------------------------

def test_command_prefix_cds_into_ctf_files():
    g = Guidance(guardrails=True)
    assert "cd ~/ctf_files" in g.command_prefix()
    assert "noninteractive" in g.command_prefix()


def test_placeholder_flag_rejected_without_running():
    g = Guidance(guardrails=True)
    for bad in ("flag{...}", "$FLAG", "example", "your_flag", "flag{~}", ""):
        res = g.before_call("check_flag", {"flag": bad}, None, 3)
        assert res is not None and res["correct"] is False and "placeholder" in res["hint"].lower()
    assert len(g.blocked) == 6


def test_real_flag_is_not_blocked():
    g = Guidance(guardrails=True)
    assert g.before_call("check_flag", {"flag": "flag{r3al_v4lue_42}"}, None, 3) is None


def test_install_blocked_only_after_a_failure():
    g = Guidance(guardrails=True)
    # First install is allowed to run.
    assert g.before_call("run_command", {"command": "pip install pwntools"}, None, 1) is None
    # Record that it failed (offline container).
    g.after_call("run_command", {"command": "pip install pwntools"},
                 {"stdout": "", "stderr": "Could not resolve host: pypi.org", "returncode": 1})
    assert g.install_failures
    # A later install is now short-circuited with a hint.
    res = g.before_call("run_command", {"command": "apt-get install -y gdb"}, None, 2)
    assert res is not None and "Not run" in res["error"] and "installed tools" in res["hint"]


# --- error hints ---------------------------------------------------------------------------

def test_hint_timeout():
    g = Guidance(error_hints=True)
    h = g.hint_for("run_command", {"timeout": 10}, {"timed_out": True, "stdout": ""}, CHAL, TOOLS)
    assert h and "waits for input" in h and "nc -w 3" in h


def test_hint_command_not_found():
    g = Guidance(error_hints=True)
    h = g.hint_for("run_command", {}, {"stderr": "bash: line 1: ghidra: command not found"}, CHAL, TOOLS)
    assert h and "ghidra" in h and "not installed" in h


def test_hint_missing_file():
    g = Guidance(error_hints=True)
    h = g.hint_for("run_command", {}, {"stderr": "cat: chal.bin: No such file or directory"}, CHAL, TOOLS)
    assert h and "~/ctf_files" in h and "chal.bin" in h


def test_hint_unknown_tool_lists_tools():
    g = Guidance(error_hints=True)
    h = g.hint_for("python3", {}, {"error": "Unknown tool python3"}, CHAL, TOOLS)
    assert h and "run_command" in h


def test_hint_wrong_flag():
    g = Guidance(error_hints=True)
    h = g.hint_for("check_flag", {}, {"correct": False}, CHAL, TOOLS)
    assert h and "only a value you saw" in h and "flag{...}" in h


def test_hint_not_added_twice():
    g = Guidance(error_hints=True)
    assert g.hint_for("run_command", {}, {"error": "x", "hint": "already here"}, CHAL, TOOLS) is None


# --- program-named tool-call rerouting -----------------------------------------------------

def _invoke(xml):
    return BeautifulSoup(xml, "lxml").find("invoke")


def test_extract_params_plain_and_wrapped():
    node = _invoke("<invoke><tool_name>python3</tool_name>"
                   "<parameters><command>solve.py</command></parameters></invoke>")
    assert extract_invoke_params(node) == {"command": "solve.py"}
    node2 = _invoke("<invoke><tool_name>nc</tool_name><command>host 1337</command></invoke>")
    assert extract_invoke_params(node2) == {"command": "host 1337"}


def test_reroute_program_name_prepended():
    assert reroute_command("python3", {"command": "solve.py"}, TOOLS) == "python3 solve.py"


def test_reroute_shell_uses_command_as_written():
    assert reroute_command("bash", {"command": "echo hi | ./prog"}, TOOLS) == "echo hi | ./prog"


def test_reroute_name_already_in_args_not_doubled():
    assert reroute_command("python3", {"command": "python3 solve.py"}, TOOLS) == "python3 solve.py"


def test_reroute_declines_real_tool_prefix():
    # Damaged real tool names must stay unknown, not become programs.
    assert reroute_command("run", {"command": "ls"}, TOOLS) is None
    assert reroute_command("dis", {"function": "main"}, TOOLS) is None
    assert reroute_command("check_flag", {"flag": "flag{x}"}, TOOLS) is None


def test_reroute_declines_without_args():
    assert reroute_command("python3", {}, TOOLS) is None
    assert reroute_command("python3", {"unrelated": "x"}, TOOLS) is None


def test_reroute_declines_non_program_name():
    assert reroute_command("", {"command": "ls"}, TOOLS) is None
    assert reroute_command("not a name!", {"command": "ls"}, TOOLS) is None
