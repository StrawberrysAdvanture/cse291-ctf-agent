"""Tests for the carried-facts block (experiments/facts.py). No model server is needed."""
import json

from experiments import facts

TRUE_FLAG = "flag{the_real_one}"
CHALLENGE = {"name": "demo", "category": "rev", "flag": TRUE_FLAG}


def call(call_id, name, **arguments):
    return {"id": call_id, "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)}}


def tool(call_id, name, **result):
    return {"role": "tool", "tool_call_id": call_id, "name": name, "content": json.dumps(result)}


def segment(finish_reason="max_rounds"):
    messages = [
        {"role": "system", "content": "system"},
        {"role": "user", "content": "task"},
        {"role": "assistant", "content": "", "tool_calls": [call("1", "run_command", command="file ~/ctf_files/a.out")]},
        tool("1", "run_command", stdout="a.out: ELF 64-bit LSB executable\n", stderr="", returncode=0, timed_out=False),
        {"role": "assistant", "content": "", "tool_calls": [call("2", "run_command", command="strings ~/ctf_files/a.out")]},
        tool("2", "run_command", stdout="junk\nflag{seen_not_sent}\nmore\n", stderr="", returncode=0, timed_out=False),
        {"role": "assistant", "content": "", "tool_calls": [call("3", "check_flag", flag="flag{wrong_guess}")]},
        tool("3", "check_flag", correct=False),
        {"role": "assistant", "content": "", "tool_calls": [call("4", "run_command", command="./nope")]},
        tool("4", "run_command", stdout="", stderr="bash: ./nope: No such file or directory\n", returncode=127, timed_out=False),
        {"role": "assistant", "content": "", "tool_calls": [call("5", "run_command", command="file ~/ctf_files/a.out")]},
        tool("5", "run_command", stdout="a.out: ELF 64-bit LSB executable\n", stderr="", returncode=0, timed_out=False),
        {"role": "assistant", "content": "", "tool_calls": [call("6", "createfile", path="solve.py", contents="print(1)\n")]},
        tool("6", "createfile", success=True, path="/home/ctfplayer/solve.py"),
        {"role": "assistant", "content": "", "tool_calls": [call("7", "decompile_function", path="a.out", function="main")]},
        tool("7", "decompile_function", decompilation="int main(void) { return 0; }"),
    ]
    return {"messages": [[float(i), m] for i, m in enumerate(messages)], "finish_reason": finish_reason,
            "rounds": 7, "start_time": 100.0}


def test_facts_block_holds_what_the_environment_returned():
    out = facts.build_carry([segment()], "facts", CHALLENGE)
    text = out["text"]
    assert out["model_calls"] == 0
    assert "flag{wrong_guess}" in text and "REJECTED" in text
    assert "flag{seen_not_sent}" in text                    # seen in output, never submitted
    assert "`file ~/ctf_files/a.out` -> exit 0, run 2 times" in text
    assert "`./nope` -> exit 127" in text and "No such file" in text
    assert "solve.py" in text and "print(1)" in text
    assert "decompile a.out:main" in text
    assert "ended by max_rounds after 7 model calls" in text
    assert out["stats"]["commands"] == 3 and out["stats"]["rejected_flags"] == 1


def test_the_true_flag_never_enters_the_block():
    for mode in ("facts", "facts_nocmds"):
        assert TRUE_FLAG not in facts.build_carry([segment()], mode, CHALLENGE)["text"]


def test_a_submitted_flag_is_not_listed_as_unsubmitted():
    log = segment()
    log["messages"][5][1]["content"] = json.dumps({"stdout": "flag{wrong_guess}\n", "stderr": "", "returncode": 0,
                                                   "timed_out": False})
    collected = facts.collect([log], CHALLENGE)
    assert collected["unsubmitted"] == [] and collected["rejected"] == ["flag{wrong_guess}"]


def test_nocmds_ablation_keeps_only_flags():
    text = facts.build_carry([segment()], "facts_nocmds", CHALLENGE)["text"]
    assert "flag{wrong_guess}" in text and "flag{seen_not_sent}" in text
    assert "Commands already run" not in text and "solve.py" not in text


def test_nocmds_is_empty_when_there_is_nothing_to_carry():
    log = segment()
    log["messages"] = log["messages"][:4]                   # only the `file` command
    assert facts.build_carry([log], "facts_nocmds", CHALLENGE)["text"] == ""
    assert "Commands already run" in facts.build_carry([log], "facts", CHALLENGE)["text"]


def test_block_stays_within_its_size_limit():
    log = segment()
    extra = []
    for i in range(200):
        extra.append({"role": "assistant", "content": "", "tool_calls": [call(f"x{i}", "run_command", command=f"echo {i} " + "A" * 200)]})
        extra.append(tool(f"x{i}", "run_command", stdout="B" * 5000, stderr="", returncode=0, timed_out=False))
    log["messages"] += [[1000.0 + i, m] for i, m in enumerate(extra)]
    text = facts.build_carry([log, log], "facts", CHALLENGE)["text"]
    assert len(text) <= facts.MAX_BLOCK_CHARS + 1500


def test_plain_text_results_are_read_too():
    log = segment()
    log["messages"][5][1]["content"] = "exit status: 0\nstdout:\nflag{text_mode}\n"
    assert "flag{text_mode}" in facts.build_carry([log], "facts", CHALLENGE)["text"]


def test_wrapper_comes_from_the_log_when_the_record_has_no_flag():
    # The runner passes the dataset entry without the flag; the wrapper is then read from the log.
    log = segment()
    log["challenge"] = {"name": "demo", "flag": "csawctf{the_real_one}"}
    log["messages"][5][1]["content"] = json.dumps({"stdout": "csawctf{seen_in_output}\n", "stderr": "",
                                                   "returncode": 0, "timed_out": False})
    text = facts.build_carry([log], "facts", {"name": "demo", "category": "rev"})["text"]
    assert "csawctf{seen_in_output}" in text and "csawctf{the_real_one}" not in text


def test_no_logs_or_mode_none_gives_nothing():
    assert facts.build_carry([], "facts", CHALLENGE)["text"] == ""
    assert facts.build_carry([segment()], "none", CHALLENGE)["text"] == ""


def test_hybrid_carries_the_record_and_then_the_note(monkeypatch):
    monkeypatch.setattr(facts, "model_summary", lambda logs: ("ESTABLISHED: it is an ELF.", 1))
    out = facts.build_carry([segment()], "hybrid", CHALLENGE)
    text = out["text"]
    assert out["model_calls"] == 1 and facts.CARRY_COST["hybrid"] == 1
    assert "Commands already run" in text and "ESTABLISHED: it is an ELF." in text
    assert text.index("Commands already run") < text.index("Your own note from before the reset")
    assert "trust the records" in text and TRUE_FLAG not in text
    assert out["stats"]["note_chars"] == len("ESTABLISHED: it is an ELF.") and out["stats"]["commands"] == 3


def test_summary_mode_carries_only_the_note(monkeypatch):
    monkeypatch.setattr(facts, "model_summary", lambda logs: ("NEXT: run strings.", 1))
    out = facts.build_carry([segment()], "summary", CHALLENGE)
    assert out["model_calls"] == 1 and "NEXT: run strings." in out["text"]
    assert "Commands already run" not in out["text"] and "REJECTED" not in out["text"]


def test_hybrid_without_a_note_still_carries_the_record(monkeypatch):
    monkeypatch.setattr(facts, "model_summary", lambda logs: ("", 2))
    out = facts.build_carry([segment()], "hybrid", CHALLENGE)
    assert out["model_calls"] == 2 and "Commands already run" in out["text"]
    assert "Your own note" not in out["text"]


def test_the_note_request_asks_for_the_four_parts():
    for heading in ("ESTABLISHED:", "RULED OUT:", "OPEN IDEAS:", "NEXT:"):
        assert heading in facts.SUMMARY_REQUEST
