"""Tests for the "Mistakes" metrics of scripts/run_report.py, on hand-made logs in the shape
that llm_ctf_solve.py writes (messages as [timestamp, message] pairs)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rr = load_script("run_report")


def reply(calls, raw=None):
    """An assistant message with registered calls [(id, name, args)] and its raw text."""
    m = {"role": "assistant", "content": "",
         "tool_calls": [{"id": cid, "type": "function",
                         "function": {"name": name, "arguments": json.dumps(args)}}
                        for cid, name, args in calls]}
    if raw is not None:
        m["extra"] = {"response": {"data": {"choices": [{"message": {"content": raw}}]}}}
    return m


def result(cid, name, payload):
    return {"role": "tool", "name": name, "tool_call_id": cid, "content": json.dumps(payload)}


def ok(stdout):
    return {"stdout": stdout, "stderr": "", "returncode": 0, "timed_out": False}


def make_log(msgs, **extra):
    log = {"finish_reason": "max_rounds", "solved": False, "rounds": len(msgs),
           "messages": [["t", m] for m in msgs]}
    log.update(extra)
    return log


def invoke(name, body=""):
    return f"<invoke><tool_name>{name}</tool_name>{body}</invoke>"


def test_parse_rate_counts_raw_invokes_and_made_up_output():
    raw = (invoke("run_command", "<command>ls</command>")
           + invoke("run_command", "<stdout>flag.txt</stdout><returncode>0</returncode>"))
    log = make_log([reply([("1", "run_command", {"command": "ls"})], raw=raw),
                    result("1", "run_command", ok("a"))],
                   tool_call_parsing={"dropped_invokes": 1})
    s = rr.mistake_stats(log)
    assert s["raw_invokes"] == 2
    assert s["fabricated_output"] == 1
    assert s["dropped_invokes"] == 1
    assert s["outcome_ok"] == 1


def test_outcomes_and_error_kinds():
    calls = [("1", "run_command", {"command": "a"}), ("2", "python3", {"command": "x"}),
             ("3", "disassemble_function", {"path": "b", "function": "main"}),
             ("4", "run_command", {}), ("5", "run_command", {"command": "slow"}),
             ("6", "run_command", {"command": "bad"}), ("7", "run_command", {"command": "quiet"}),
             ("8", "decompile_function", {"path": "c"})]
    log = make_log([reply(calls),
                    result("1", "run_command", ok("out")),
                    result("2", "python3", {"error": "Unknown tool python3"}),
                    result("3", "disassemble_function", {"error": "Function main not found in b"}),
                    result("4", "run_command", {"error": "ValueError extracting parameters for run_command: Missing required"}),
                    result("5", "run_command", {"stdout": "", "stderr": "", "returncode": None, "timed_out": True}),
                    result("6", "run_command", {"stdout": "", "stderr": "nope", "returncode": 1, "timed_out": False}),
                    result("7", "run_command", ok("")),
                    result("8", "decompile_function", {"error": "Decompilation for c not available: binary not found"})])
    s = rr.mistake_stats(log)
    assert s["outcome_ok"] == 1
    assert s["outcome_error"] == 4
    assert (s["error_unknown_tool"], s["error_function_not_found"],
            s["error_bad_arguments"], s["error_tool_unavailable"]) == (1, 1, 1, 1)
    assert s["outcome_timeout"] == 1
    assert s["outcome_failed"] == 1
    assert s["outcome_empty"] == 1


def test_repeats_split_by_reply_identity_and_prior_failure():
    ls = ("run_command", {"command": "ls"})
    log = make_log([
        # round 1: ls twice in one reply (same-reply repeat, identical output)
        reply([("1", *ls), ("2", *ls)]),
        result("1", "run_command", ok("a")), result("2", "run_command", ok("a")),
        # round 2: ls again with a harness note (across rounds, identical: the note is ignored),
        # and a timed-out command
        reply([("3", *ls), ("4", "run_command", {"command": "nc x 1"})]),
        result("3", "run_command", dict(ok("a"), note="Same call as in round 1")),
        result("4", "run_command", {"stdout": "", "stderr": "", "returncode": None, "timed_out": True}),
        # round 3: the timed-out command again (repeat after a failure), argument order changed
        reply([("5", "run_command", {"command": "nc x 1"})]),
        result("5", "run_command", {"stdout": "", "stderr": "", "returncode": None, "timed_out": True}),
    ])
    s = rr.mistake_stats(log)
    assert s["repeats"] == 3
    assert s["repeats_same_reply"] == 1
    assert s["repeats_across_rounds"] == 2
    assert s["repeats_identical"] == 3
    assert s["repeats_after_failure"] == 1
    assert s["new_calls"] == 2


def test_argument_order_does_not_hide_a_repeat():
    a = {"role": "assistant", "content": "", "tool_calls": [
        {"id": "1", "function": {"name": "run_command", "arguments": '{"command": "ls", "timeout": 10}'}},
        {"id": "2", "function": {"name": "run_command", "arguments": '{"timeout": 10, "command": "ls"}'}}]}
    log = make_log([a, result("1", "run_command", ok("a")), result("2", "run_command", ok("a"))])
    assert rr.mistake_stats(log)["repeats"] == 1


def test_loop_and_escape():
    ls = ("run_command", {"command": "ls"})
    msgs = []
    for i in range(3):
        msgs += [reply([(str(i), *ls)]), result(str(i), "run_command", ok("a"))]
    looped = rr.mistake_stats(make_log(msgs))
    assert looped["looped"] == 1 and looped["loop_escaped"] == 0
    msgs += [reply([("9", "run_command", {"command": "file a"})]), result("9", "run_command", ok("ELF"))]
    escaped = rr.mistake_stats(make_log(msgs))
    assert escaped["looped"] == 1 and escaped["loop_escaped"] == 1


def test_output_change_is_not_a_loop():
    msgs = []
    for i in range(3):
        msgs += [reply([(str(i), "run_command", {"command": "date"})]),
                 result(str(i), "run_command", ok(f"t{i}"))]
    assert rr.mistake_stats(make_log(msgs))["looped"] == 0


def test_placeholder_and_unsupported_flags():
    flags = ["$FLAG", "", "flag{...}", "FLAG{example_flag}", "FLAG{this_is_a_test_flag}",
             "flag{~V}", "flag{seen_in_output}", "flag{guess}", "This_is_an_animate_flash_at_file"]
    msgs = [reply([("0", "run_command", {"command": "strings f"})]),
            result("0", "run_command", ok("junk flag{seen_in_output} junk"))]
    for i, flag in enumerate(flags, start=1):
        msgs += [reply([(str(i), "check_flag", {"flag": flag})]),
                 result(str(i), "check_flag", {"correct": False})]
    s = rr.mistake_stats(make_log(msgs))
    assert s["flag_checks"] == len(flags)
    assert s["placeholder_flags"] == 6
    assert s["unsupported_flags"] == 2  # flag{guess} and the animate_flash string
    assert s["outcome_wrong_flag"] == len(flags)


def test_duplicate_result_for_one_id_is_ignored():
    log = make_log([reply([("1", "run_command", {"command": "ls"})]),
                    result("1", "run_command", ok("a")),
                    result("1", "run_command", {"error": "late duplicate"})])
    s = rr.mistake_stats(log)
    assert s["outcome_ok"] == 1 and s["outcome_error"] == 0


def test_report_has_mistakes_section(tmp_path):
    log = make_log([reply([("1", "run_command", {"command": "ls"})]),
                    result("1", "run_command", ok("a"))],
                   challenge={"category": "rev"}, prompt_tokens=[100])
    (tmp_path / "c.json").write_text(json.dumps(log))
    text = rr.report(rr.load_logs(tmp_path), "t", 4)
    assert "## Mistakes" in text
    assert "**Productive**" in text
    assert "| 1/1 |" in text  # per-challenge productive column
