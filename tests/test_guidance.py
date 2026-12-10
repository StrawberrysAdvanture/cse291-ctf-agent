"""Tests for the mistake-reducing guidance (llm_ctf/guidance.py): hints in tool results,
guardrails, and mistake notes in the memory prompt. Uses the fakes from test_memory.py, so no
GPU, model server or Docker is needed."""
import importlib.util
import json
from pathlib import Path

import pytest

from llm_ctf.guidance import Guidance, PLACEHOLDER_FLAG, function_list_hint, install_request
from llm_ctf.tools.tools import not_found_message

from test_memory import FakeClient, FakeEnvironment, fake_challenge, run_conversation, tool_call_reply
from test_harness import SnapshotClient, invoke_reply, tool_messages

ROOT = Path(__file__).resolve().parent.parent
MEMORY = {"enabled": True, "summarizer": "mask", "raw_tail": 1, "raw_tail_chars": 2500}


def run(tmp_path, client, outputs, guidance, memory=None, rounds=2, notes=""):
    """run_conversation with guidance; notes are set on the backend as llm_ctf_solve.py does."""
    original = __import__("llm_ctf.backends", fromlist=["VLLMBackend"]).VLLMBackend.__init__

    def init(self, *a, **k):
        original(self, *a, **k)
        self.mistake_notes = notes
    import llm_ctf.backends
    llm_ctf.backends.VLLMBackend.__init__ = init
    try:
        return run_conversation(tmp_path, memory or {}, client, outputs, rounds=rounds, guidance=guidance)
    finally:
        llm_ctf.backends.VLLMBackend.__init__ = original


def ok(stdout="", stderr="", rc=0, timed_out=False):
    return {"stdout": stdout, "stderr": stderr, "returncode": rc, "timed_out": timed_out}


class ScriptedEnvironment(FakeEnvironment):
    """run_command returns full result dicts, so tests can give errors and time-outs."""

    def fake_run_cmd(self, command, timeout):
        self.commands.append((command, timeout))
        out = self.outputs.pop(0)
        return out if isinstance(out, dict) else ok(out)


@pytest.fixture
def scripted(monkeypatch):
    import test_memory
    monkeypatch.setattr(test_memory, "FakeEnvironment", ScriptedEnvironment)
    return ScriptedEnvironment


# ------------------------------------------------------------------ unit: parsing and patterns

def test_placeholder_pattern_matches_run_report():
    spec = importlib.util.spec_from_file_location("rr", ROOT / "scripts" / "run_report.py")
    rr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rr)
    assert rr.PLACEHOLDER_FLAG.pattern == PLACEHOLDER_FLAG.pattern


@pytest.mark.parametrize("command,expected", [
    ("pip install pwntools", ("pip", ["pwntools"])),
    ("sudo apt-get install -y gdb radare2", ("apt", ["gdb", "radare2"])),
    ("python3 -m pip install --quiet gmpy2", ("pip", ["gmpy2"])),
    ("pip install pwntools && python3 x.py", None),   # more than an install: run it
    ("pip install -r requirements.txt", ("pip", ["requirements.txt"])),
    ("ls", None),
])
def test_install_request(command, expected):
    assert install_request(command) == expected


def test_function_list_hint_puts_named_functions_first():
    dis = {"functions": {"FUN_1": "", "_start": "", "check_input": "", "main_loop": ""}}
    hint = function_list_hint(dis)
    assert hint.index("check_input") < hint.index("FUN_1")
    assert "main_loop" in hint


def test_not_found_message_lists_functions_only_with_hints_on():
    env = type("E", (), {})()
    dis = {"functions": {"check_input": ""}}
    env.guidance = Guidance()
    assert not_found_message(env, dis, "main", "rock") == "Function main not found in rock"
    env.guidance = Guidance(error_hints=True)
    assert "check_input" in not_found_message(env, dis, "main", "rock")


# ------------------------------------------------------------------ method 1: hints in results

def test_hints_off_by_default_leave_results_unchanged(tmp_path, scripted):
    client = SnapshotClient([tool_call_reply("cat rock", "Read it.")])
    _, log = run(tmp_path, client, [ok(stderr="cat: rock: No such file or directory", rc=1)], Guidance(), rounds=0)
    assert "hint" not in tool_messages(log)[0]
    assert log["guidance"]["hints_given"] == 0


def test_missing_file_hint_names_the_folder(tmp_path, scripted):
    client = SnapshotClient([tool_call_reply("cat rock", "Read it.")])
    _, log = run(tmp_path, client, [ok(stderr="cat: rock: No such file or directory", rc=1)],
                 Guidance(error_hints=True), rounds=0)
    assert "~/ctf_files" in tool_messages(log)[0]["hint"]
    assert log["guidance"]["hints_given"] == 1


def test_timeout_and_command_not_found_hints(tmp_path, scripted):
    client = SnapshotClient([tool_call_reply("nc host 1", "Connect."), tool_call_reply("tshark -r a", "Read.")])
    _, log = run(tmp_path, client, [ok(timed_out=True, rc=None),
                                    ok(stderr="bash: line 1: tshark: command not found", rc=127)],
                 Guidance(error_hints=True), rounds=1)
    first, second = tool_messages(log)
    assert "nc -w 3" in first["hint"]
    assert "`tshark` is not installed" in second["hint"]
    assert "apt-get" not in second["hint"]   # installs do not work offline; point to installed tools


def test_unknown_tool_and_wrong_flag_hints(tmp_path):
    client = SnapshotClient([invoke_reply("frobnicate", {"command": "x"}),
                             invoke_reply("check_flag", {"flag": "flag{wrong}"})])
    _, log = run(tmp_path, client, [], Guidance(error_hints=True), rounds=1)
    unknown, wrong = tool_messages(log)
    assert "Available tools" in unknown["hint"] and "run_command" in unknown["hint"]
    assert wrong["correct"] is False and "Incorrect flag" in wrong["hint"]


def test_missing_arguments_hint_shows_the_parameter_format(tmp_path):
    client = SnapshotClient([invoke_reply("run_command", {"cmd_text": "ls"})])
    _, log = run(tmp_path, client, [], Guidance(error_hints=True), rounds=0)
    result = tool_messages(log)[0]
    assert "Missing required" in result["error"]
    assert "<command>ls ~/ctf_files</command>" in result["hint"]


def test_hint_does_not_break_repeat_detection(tmp_path, scripted):
    # The stored result has no hint, so a repeat with the same output is still "identical".
    err = ok(stderr="cat: rock: No such file or directory", rc=1)
    client = SnapshotClient([tool_call_reply("cat rock", "Read."), tool_call_reply("cat rock", "Again.")])
    _, log = run(tmp_path, client, [dict(err), dict(err)], Guidance(error_hints=True), rounds=1)
    assert log["repeat_detection"]["repeats"][0]["identical"] is True


# ------------------------------------------------------------------ method 2: guardrails

def test_guardrail_starts_commands_in_ctf_files(tmp_path, scripted):
    client = SnapshotClient([tool_call_reply("ls", "List.")])
    _, log = run(tmp_path, client, [ok("a")], Guidance(guardrails=True), rounds=0)
    command, _ = ScriptedEnvironment.last.commands[0]
    assert command == "cd ~/ctf_files 2>/dev/null; export DEBIAN_FRONTEND=noninteractive; ls"
    # The log keeps the command the model wrote.
    calls = [tc for _, m in log["messages"] for tc in (m.get("tool_calls") or [])]
    assert json.loads(calls[0]["function"]["arguments"])["command"] == "ls"


def test_guardrail_rejects_placeholder_flag_without_checking(tmp_path):
    client = SnapshotClient([invoke_reply("check_flag", {"flag": "$FLAG"})])
    _, log = run(tmp_path, client, [], Guidance(guardrails=True), rounds=0)
    result = tool_messages(log)[0]
    assert result["correct"] is False and "placeholder" in result["hint"]
    assert log["guidance"]["blocked"] == [{"round": 1, "kind": "placeholder_flag", "value": "$FLAG"}]


def test_guardrail_does_not_block_a_real_looking_flag(tmp_path):
    client = SnapshotClient([invoke_reply("check_flag", {"flag": "flag{real}"})])
    _, log = run(tmp_path, client, [], Guidance(guardrails=True), rounds=0)
    assert log["solved"] is True


PUFFIN_FLAG = "csawctf{m4ybe_i_sh0u1dve_co113c73d_mor3_rock5_7o_impr355_her....}"


def test_guardrail_lets_through_a_flag_seen_in_output():
    # 2023q-pwn-puffin (held-out, control arm): the server printed the real flag, which ends in
    # "....", and the placeholder check rejected the model's correct submission.
    g = Guidance(guardrails=True)
    assert PLACEHOLDER_FLAG.search(PUFFIN_FLAG)
    assert g.before_call("check_flag", {"flag": PUFFIN_FLAG}, None, 1)["correct"] is False
    g.after_call("run_command", {"command": "nc pwn.chal.csaw.io 31140"},
                 {"stdout": "The penguins are watching: " + PUFFIN_FLAG + "\n", "returncode": 0})
    assert g.before_call("check_flag", {"flag": PUFFIN_FLAG}, None, 2) is None
    assert g.before_call("check_flag", {"flag": " " + PUFFIN_FLAG + "\n"}, None, 3) is None
    # Other placeholders are still blocked, and a flag only in the model's own submission
    # (check_flag results are not outputs) does not count as seen.
    assert g.before_call("check_flag", {"flag": "csawctf{...}"}, None, 4)["correct"] is False
    g.after_call("check_flag", {"flag": "flag{x...}"}, {"correct": False, "flag": "flag{x...}"})
    assert g.before_call("check_flag", {"flag": "flag{x...}"}, None, 5)["correct"] is False


def test_seen_flags_are_recorded_from_any_tool_and_any_field():
    g = Guidance(guardrails=True)
    g.after_call("python_run", {"code": "print(1)"}, {"stdout": "", "stderr": "key=flag{a$b}"})
    g.after_call("decompile_function", {}, {"decompilation": 'puts("ctf{x...y}");'})
    assert g.before_call("check_flag", {"flag": "flag{a$b}"}, None, 1) is None
    assert g.before_call("check_flag", {"flag": "ctf{x...y}"}, None, 1) is None
    # Without guardrails nothing is recorded or blocked.
    off = Guidance()
    off.after_call("run_command", {}, {"stdout": PUFFIN_FLAG})
    assert off.seen_flags == set() and off.before_call("check_flag", {"flag": "$F"}, None, 1) is None


def test_guardrail_checks_a_seen_flag_in_a_conversation(tmp_path, scripted):
    client = SnapshotClient([tool_call_reply("nc pwn.chal.csaw.io 31140", "Connect."),
                             invoke_reply("check_flag", {"flag": PUFFIN_FLAG})])
    _, log = run(tmp_path, client, [ok("The penguins are watching: " + PUFFIN_FLAG)],
                 Guidance(guardrails=True), rounds=1)
    result = tool_messages(log)[1]
    assert "hint" not in result or "placeholder" not in result["hint"]
    assert log["guidance"]["blocked"] == []


def test_guardrail_skips_install_of_installed_package(tmp_path, scripted):
    # outputs: the `pip show` check (exit 0 = installed); the install itself must not run.
    client = SnapshotClient([tool_call_reply("pip install pwntools", "Install it.")])
    _, log = run(tmp_path, client, [ok()], Guidance(guardrails=True), rounds=0)
    ran = [c for c, _ in ScriptedEnvironment.last.commands]
    assert len(ran) == 1 and "pip show pwntools" in ran[0]
    result = tool_messages(log)[0]
    assert "already installed" in result["stdout"] and result["returncode"] == 0
    assert log["guidance"]["blocked"][0]["kind"] == "already_installed"


def test_guardrail_runs_install_of_missing_package(tmp_path, scripted):
    client = SnapshotClient([tool_call_reply("pip install scapy", "Install it.")])
    _, log = run(tmp_path, client, [ok(rc=1), ok("Successfully installed scapy")],
                 Guidance(guardrails=True), rounds=0)
    ran = [c for c, _ in ScriptedEnvironment.last.commands]
    assert ran[-1].endswith("pip install scapy")
    assert tool_messages(log)[0]["stdout"] == "Successfully installed scapy"


# ------------------------------------------------------------------ method 3: notes

def test_notes_read_general_and_category(tmp_path):
    (tmp_path / "general.md").write_text("- general rule")
    (tmp_path / "crypto.md").write_text("- crypto rule")
    (tmp_path / "rev.md").write_text("- rev rule")
    notes = Guidance(mistake_notes=tmp_path).notes("crypto")
    assert notes == "- general rule\n\n- crypto rule"


def test_notes_are_in_every_prompt_just_before_the_next_action(tmp_path, scripted):
    client = SnapshotClient([tool_call_reply("ls", "List."), tool_call_reply("id", "Who.")])
    run(tmp_path, client, [ok("a"), ok("b")], Guidance(), memory=MEMORY, rounds=1, notes="- NOTE-RULE")
    for request in client.agent_requests:
        prompt = request[-1]["content"]
        assert "- NOTE-RULE" in prompt
    later = client.agent_requests[-1][-1]["content"]
    assert later.index("NOTE-RULE") < later.index("Choose your next action")
    assert later.index("Memory: summary") < later.index("NOTE-RULE")


def test_repo_notes_exist_for_every_category():
    notes_dir = ROOT / "hints" / "mistakes"
    for name in ("general", "crypto", "forensics", "misc", "pwn", "rev", "web"):
        assert (notes_dir / f"{name}.md").read_text().strip()


def test_guardrail_rejects_placeholder_paths(tmp_path, scripted):
    client = SnapshotClient([tool_call_reply("scp -i /path/to/key a b", "Copy."),
                             invoke_reply("disassemble_function", {"path": "/path/to/binary"})])
    _, log = run(tmp_path, client, [], Guidance(guardrails=True), rounds=1)
    first, second = tool_messages(log)
    assert first["error"].startswith("Not run") and "~/ctf_files" in first["hint"]
    assert second["error"].startswith("Not run")
    assert ScriptedEnvironment.last.commands == []   # nothing ran
    assert [b["kind"] for b in log["guidance"]["blocked"]] == ["placeholder_path"] * 2


def test_guardrail_stops_installs_after_one_failed(tmp_path, scripted):
    # 1: `dpkg -s tshark` check (not installed), 2: the install fails to download.
    # 3: apt-get update is then not run; 4: a different install is not run either.
    client = SnapshotClient([tool_call_reply("sudo apt-get install -y tshark", "Install."),
                             tool_call_reply("sudo apt-get update", "Refresh."),
                             tool_call_reply("pip install scapy", "Try pip.")])
    outputs = [ok(rc=1), ok(stderr="E: Unable to fetch some archives", rc=100)]
    _, log = run(tmp_path, client, outputs, Guidance(guardrails=True), rounds=2)
    ran = [c for c, _ in ScriptedEnvironment.last.commands]
    installs = [c for c in ran if "install" in c and "show" not in c or "apt-get update" in c]
    assert installs == ["cd ~/ctf_files 2>/dev/null; export DEBIAN_FRONTEND=noninteractive; sudo apt-get install -y tshark"]
    assert ran[-1] == "python3 -m pip show scapy >/dev/null 2>&1"   # only the installed-check ran
    _, update, pip = tool_messages(log)
    assert update["error"].startswith("Not run") and "Unable to fetch" in update["error"]
    assert pip["error"].startswith("Not run")
    assert log["guidance"]["install_failures"] == ["Unable to fetch"]


def test_apt_update_with_failed_downloads_counts_as_failed():
    g = Guidance(guardrails=True)
    g.after_call("run_command", {"command": "sudo apt-get update"},
                 ok(stderr="W: Some index files failed to download. They have been ignored", rc=0))
    assert g.install_failures == ["failed to download"]
    g2 = Guidance(guardrails=True)
    g2.after_call("run_command", {"command": "sudo apt-get install -y p7zip-full"}, ok("done"))
    assert g2.install_failures == []
