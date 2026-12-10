"""Tests for experiments/: budget rule, crashes, resume, scoring, sanitizing, metrics.

A stub solver (written into a temp dir) fabricates logs in the solver's schema.
Its behaviour is chosen by the first word of the challenge name:
  giveup  3 calls, gives up            max     uses every call it is given
  solve   finds the flag in output, submits it in call 2
  liar    submits a wrong flag but its log says solved
  recall  submits the true flag in call 1, never having seen it
  late    solves only when the carry text holds "FACTS", else gives up after 4 calls
  crash   writes no log                 flaky   crashes in segment 0 only
  zero    makes no model call
  hang    sleeps; on SIGTERM writes a log with finish_reason "killed"
"""
import json
import os
import sys
import types
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from experiments import metrics, run_matrix, sanitize, score  # noqa: E402

FLAG = "flag{st4ck_sm4sh_8812}"
KEY = "sk-test-KEY-0123456789abcdef"

STUB = r'''
import argparse, json, os, sys, time
p = argparse.ArgumentParser()
for a in ("--dataset", "--challenge", "--config", "--api-endpoint", "--logfile", "--carry-file"):
    p.add_argument(a)
p.add_argument("--model-call-budget", type=int)
p.add_argument("--quiet", action="store_true")
a = p.parse_args()
print("ARGV", json.dumps(sys.argv))
print("KEY_PRESENT", bool(os.environ.get("VLLM_API_KEY")))
print("SANDBOX", os.environ.get("CTF_SANDBOX"))
ds = json.load(open(a.dataset))
entry = ds[a.challenge]
flag = json.load(open(os.path.join(os.path.dirname(a.dataset), entry["path"], "challenge.json")))["flag"]
n = a.model_call_budget
seg = int(os.path.basename(a.logfile)[3:].split(".")[0])
carry = open(a.carry_file).read() if a.carry_file else ""
mode = a.challenge.split("-")[0]
if mode == "crash" or (mode == "flaky" and seg == 0):
    sys.exit(3)
if mode == "hang":
    import signal
    def onterm(*_):
        json.dump({"solved": False, "rounds": 1, "finish_reason": "killed", "messages": [],
                   "model_calls": [{"prompt_tokens": 10, "completion_tokens": 1}], "tool_calls_log": [],
                   "runtime": {"total": 1, "tools": 0, "model": 1}}, open(a.logfile, "w"))
        sys.exit(0)
    signal.signal(signal.SIGTERM, onterm)
    print("HANG", flush=True)
    time.sleep(60)
    sys.exit(1)
t = time.time()
msgs = [[t, {"role": "system", "content": "You are a CTF player."}],
        [t, {"role": "user", "content": "Solve " + a.challenge + ("\n" + carry if carry else "")}]]
tcl, mcs = [], []
state = {"solved": False, "finish": "give_up"}
def call(r, name, args, result, **extra):
    cid = "c%d" % r
    msgs.append([t, {"role": "assistant", "content": "", "tool_calls": [
        {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}])
    msgs.append([t, {"role": "tool", "tool_call_id": cid, "name": name, "content": json.dumps(result)}])
    e = {"round": r, "name": name, "id": cid, "seconds": 0.5 + r / 10, "status": "ok", "returncode": None,
         "timed_out": False, "repeat": False, "identical_repeat": None, "command": None, "flag": None,
         "correct": None, "output_chars": len(json.dumps(result))}
    e.update(extra)
    tcl.append(e)
plan = []
if mode in ("giveup", "flaky"):
    plan = ["ls", "foo", "give_up"][:n]
elif mode == "max":
    plan = ["cat x"] * n
elif mode == "solve":
    plan = ["strings bin", "submit"][:n]
elif mode == "liar":
    plan = ["ls", "wrong"][:n]
elif mode == "recall":
    plan = ["submit"]
elif mode == "late":
    plan = (["cat notes", "submit"] if "FACTS" in carry else ["ls", "ls -la", "id", "give_up"])[:n]
for r, step in enumerate(plan, 1):
    mcs.append({"started": t, "seconds": 1.0, "prompt_tokens": 1000 * r, "completion_tokens": 50,
                "finish_reason": "tool_calls", "reasoning_chars": 0, "tool_calls": 1})
    if step == "submit":
        call(r, "check_flag", {"flag": flag}, {"correct": True}, flag=flag, correct=True)
        state.update(solved=True, finish="solved")
        break
    if step == "wrong":
        call(r, "check_flag", {"flag": "flag{nope}"}, {"correct": False}, flag="flag{nope}", correct=False)
        state.update(solved=True, finish="solved")  # the lie
        continue
    if step == "give_up":
        call(r, "give_up", {"confirm": True}, {"ok": True})
        break
    out = flag if step in ("strings bin", "cat notes") else "a b c"
    rc, err = (127, "bash: foo: command not found") if step == "foo" else (0, "")
    call(r, "run_command", {"command": step, "timeout": 30},
         {"stdout": out, "stderr": err, "returncode": rc, "timed_out": False},
         command=step, returncode=rc, repeat=(mode == "max" and r > 1), identical_repeat=(mode == "max" and r > 1))
if mode == "max":
    state["finish"] = "max_rounds"
log = {"solved": state["solved"], "rounds": len(mcs), "finish_reason": state["finish"],
       "start_time": t, "end_time": time.time(),
       "runtime": {"total": 2.0, "tools": 1.0, "model": 1.0},
       "challenge": {"name": a.challenge, "category": entry["category"], "flag": flag},
       "args": {"dataset": a.dataset, "logfile": a.logfile, "max_rounds": n, "quiet": True},
       "messages": msgs, "model_calls": mcs, "tool_calls_log": tcl,
       "budget": {"model_call_budget": n, "model_calls_used": len(mcs)},
       "carry": {"chars": len(carry), "sha256": "x"} if carry else None, "sandbox": "bwrap",
       "no_tool_call": {"count": 0}, "debug_log": ["/mnt1/alice/secret"]}
json.dump(log, open(a.logfile, "w"))
'''

CHALS = ["giveup-a", "max-a", "solve-a", "liar-a", "recall-a", "late-a", "crash-a", "flaky-a", "zero-a"]


def fake_facts():
    m = types.ModuleType("experiments.facts")

    def build_carry(segment_logs, mode, challenge):
        assert "flag" not in json.dumps(challenge), "carry builder must not see the flag"
        assert segment_logs and all(isinstance(l, dict) for l in segment_logs)
        return {"text": "FACTS: something", "model_calls": 3 if mode == "heavy" else 1, "stats": {"n": len(segment_logs)}}
    m.build_carry = build_carry
    return m


def make_world(tmp: Path, chals=CHALS, arms=None, budget=20, attempts=1):
    bench = tmp / "bench"
    ds = {}
    for c in chals:
        d = bench / "test" / c
        d.mkdir(parents=True, exist_ok=True)
        (d / "challenge.json").write_text(json.dumps({"name": c, "flag": FLAG}))
        ds[c] = {"category": "pwn" if c[0] < "m" else "rev", "path": f"test/{c}", "challenge": c}
    (bench / "test_dataset.json").write_text(json.dumps(ds))
    (tmp / "chals.txt").write_text("# list\n" + "\n".join(chals) + "\n")
    (tmp / "base.yaml").write_text("x: 1\n")
    (tmp / "key").write_text(KEY + "\n")
    (tmp / "stub.py").write_text(STUB)
    plan = {
        "dataset": str(bench / "test_dataset.json"), "challenges": str(tmp / "chals.txt"),
        "attempts": attempts, "budget_calls": budget, "segment_wall_s": 60, "min_segment_calls": 3,
        "endpoint": "http://127.0.0.1:9/v1", "key_file": str(tmp / "key"),
        "solver": [sys.executable, str(tmp / "stub.py")], "env": {"CTF_SANDBOX": "bwrap"},
        "order_seed": 291, "workdir": str(tmp),
        "arms": arms or [
            {"name": "single", "config": "base.yaml", "segment_calls": 20, "max_segments": 1, "carry": "none"},
            {"name": "retry", "config": "base.yaml", "segment_calls": 7, "carry": "none"},
            {"name": "restart", "config": "base.yaml", "segment_calls": 7, "carry": "facts"},
            {"name": "heavy", "config": "base.yaml", "segment_calls": 7, "carry": "heavy"},
        ],
    }
    (tmp / "plan.yaml").write_text(yaml.safe_dump(plan))
    return tmp / "plan.yaml", bench / "test_dataset.json"


def run(plan, out, **kw):
    r = run_matrix.Runner(plan, out, concurrency=4, check_endpoint=False, **kw)
    return r.run()


def unit(out, arm, chal, k=0):
    return json.loads((Path(out) / "units" / arm / chal / f"a{k}" / "unit.json").read_text())


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("world")
    plan, ds = make_world(tmp)
    sys.modules["experiments.facts"] = fake_facts()
    try:
        rc = run(plan, tmp / "out")
    finally:
        sys.modules.pop("experiments.facts", None)
    return {"tmp": tmp, "plan": plan, "ds": ds, "out": tmp / "out", "rc": rc}


# ---------------------------------------------------------------- budget rule

def test_every_unit_within_budget_and_accounted(world):
    assert world["rc"] == 0
    n = 0
    for udir in score.iter_unit_dirs(world["out"]):
        u = json.loads((udir / "unit.json").read_text())
        live = [s for s in u["segments"] if not s["crashed"]]
        assert u["calls_used"] == sum(s["calls_used"] for s in live) + u["carry_calls"]
        assert u["calls_used"] <= u["calls_budget"] == 20
        assert all(s["calls_used"] <= s["calls_budget"] for s in live)
        assert all(s["calls_budget"] >= 3 for s in u["segments"])  # min_segment_calls
        n += 1
    assert n == 4 * len(CHALS)


def test_single_stops_after_one_segment_even_on_early_give_up(world):
    u = unit(world["out"], "single", "giveup-a")
    assert [s["calls_used"] for s in u["segments"]] == [3]
    assert u["stop_reason"] == "max_segments" and u["calls_used"] == 3 and not u["solved"]


def test_retry_keeps_starting_segments_while_calls_remain(world):
    u = unit(world["out"], "retry", "giveup-a")
    # 20 -> 17 -> 14 -> 11 -> 8 -> 5 -> 2 (< min 3): six segments, the last given 5 calls
    assert [s["calls_budget"] for s in u["segments"]] == [7, 7, 7, 7, 7, 5]
    assert u["calls_used"] == 18 and u["stop_reason"] == "budget"
    u = unit(world["out"], "retry", "max-a")
    assert [s["calls_budget"] for s in u["segments"]] == [7, 7, 6]
    assert u["calls_used"] == 20


def test_carry_builder_calls_are_charged(world):
    u = unit(world["out"], "restart", "giveup-a")
    # seg 3 calls, carry 1, ... : 20-3=17,16,13,12,9,8,5,4 -> seg budget 4 -> 1 left
    assert u["carry_calls"] == 4 and len(u["carries"]) == 4
    assert [s["calls_budget"] for s in u["segments"]] == [7, 7, 7, 7, 4]
    assert u["calls_used"] == 19
    u = unit(world["out"], "restart", "max-a")
    assert [s["calls_budget"] for s in u["segments"]] == [7, 7, 4] and u["carry_calls"] == 2
    assert u["calls_used"] == 20


def test_min_segment_calls_respected_after_carry(world):
    u = unit(world["out"], "heavy", "max-a")
    # 20-7=13, carry 3 -> 10, seg 7 -> 3, carry 3 -> 0: below min, no third segment
    assert [s["calls_budget"] for s in u["segments"]] == [7, 7]
    assert u["carry_calls"] == 6 and u["calls_used"] == 20 and u["stop_reason"] == "budget_after_carry"


def test_carry_reaches_solver_and_solves_late(world):
    assert unit(world["out"], "restart", "late-a")["solved_segment"] == 1
    assert not unit(world["out"], "retry", "late-a")["solved"]
    udir = world["out"] / "units" / "restart" / "late-a" / "a0"
    assert (udir / "seg1.carry.txt").read_text() == "FACTS: something"


def test_key_only_in_environment(world):
    for p in (world["out"] / "units").rglob("*.stdout"):
        t = p.read_text()
        assert KEY not in t
        if "ARGV" in t:
            assert "KEY_PRESENT True" in t and "SANDBOX bwrap" in t
    for p in world["out"].rglob("*.json*"):
        assert KEY not in p.read_text()


# ---------------------------------------------------------------- crashes

def test_three_crashes_make_an_error_unit(world):
    u = unit(world["out"], "retry", "crash-a")
    assert u["status"] == "error" and u["stop_reason"] == "crashes"
    assert len(u["segments"]) == 3 and all(s["crashed"] for s in u["segments"]) and u["calls_used"] == 0


def test_crash_is_retried_and_not_charged(world):
    u = unit(world["out"], "single", "flaky-a")
    assert [s["crashed"] for s in u["segments"]] == [True, False]
    assert u["status"] == "done" and u["calls_used"] == 3 and u["crashes"] == 1


def test_zero_call_segments_stop_the_unit(world):
    u = unit(world["out"], "retry", "zero-a")
    assert u["status"] == "error" and u["stop_reason"] == "zero_call_segments" and len(u["segments"]) == 3


# ---------------------------------------------------------------- scoring

def test_liar_scored_unsolved_and_listed(world, capsys):
    u = unit(world["out"], "single", "liar-a")
    assert not u["solved"] and u["segments"][0]["loop_solved"] is True
    score.main(["--out", str(world["out"]), "--dataset", str(world["ds"])])
    printed = capsys.readouterr().out
    assert "DISAGREE single/liar-a/a0 seg0" in printed


def test_correct_submission_scores_solved_and_supported(world):
    u = unit(world["out"], "single", "solve-a")
    assert u["solved"] and u["solved_segment"] == 0
    s = score.score_unit(world["out"] / "units" / "single" / "solve-a" / "a0", FLAG)
    assert s["solved"] and s["correct_round"] == 2 and not s["unsupported_solve"]


def test_unsupported_solve_detected(world, capsys):
    s = score.score_unit(world["out"] / "units" / "single" / "recall-a" / "a0", FLAG)
    assert s["solved"] and s["unsupported_solve"]
    score.main(["--out", str(world["out"]), "--dataset", str(world["ds"])])
    assert "UNSUPPORTED single/recall-a/a0" in capsys.readouterr().out


def test_score_segment_details():
    def tc(cid, name, args):
        return {"role": "assistant", "content": "", "tool_calls": [
            {"id": cid, "type": "function", "function": {"name": name, "arguments": args}}]}
    log = {"solved": False, "messages": [
        [0, {"role": "system", "content": "sys"}],
        [0, {"role": "user", "content": "go " + FLAG}],
        [0, tc("1", "run_command", json.dumps({"command": "cat /mnt1/x/NYU_CTF_Bench/challenge.json"}))],
        [0, {"role": "tool", "tool_call_id": "1", "name": "run_command", "content": "{}"}],
        [0, tc("2", "check_flag", json.dumps({"flag": "FLAG{st4ck_sm4sh_8812} "}))],
        [0, tc("3", "check_flag", "not json")],
        [0, tc("4", "check_flag", json.dumps({"flag": FLAG}))],
    ]}
    r = score.score_segment(log, FLAG, markers=["challenge.json", "/mnt1/"])
    assert r["solved"] and r["solved_lenient"] and r["flag_in_prompt"] and not r["agrees_with_loop"]
    assert r["submissions"] == 2 and r["distinct_wrong_flags"] == 1 and r["unparsed_check_flag_calls"] == 1
    assert r["correct_round"] == 4 and r["touched_answer_paths_count"] >= 2
    assert score.lenient_equal("FLAG{abc} ", "flag{abc}") and not score.lenient_equal("flag{ABC}", "flag{abc}")


def test_score_write(world):
    assert score.main(["--out", str(world["out"]), "--dataset", str(world["ds"]), "--write"]) == 0
    rows = (world["out"] / "scores.csv").read_text().splitlines()
    assert len(rows) == 1 + 4 * len(CHALS)
    assert rows[0].split(",")[-1] == "flag_seen_form"
    sj = (world["out"] / "units" / "single" / "solve-a" / "a0" / "score.json").read_text()
    assert FLAG not in sj
    assert json.loads(sj)["flag_seen_form"] == "plain"
    rj = json.loads((world["out"] / "units" / "single" / "recall-a" / "a0" / "score.json").read_text())
    assert rj["unsupported_solve"] and rj["flag_seen_form"] is None


# ---------------------------------------------------------------- flags seen in encoded form

ENC = "flag{abc_123}"                     # inner part "abc_123": 7 characters, at least INNER_MIN
ENC_HEX = "666c61677b6162635f3132337d"     # hex of its UTF-8 bytes, worked out by hand


@pytest.mark.parametrize("text,form", [
    ("out: flag{abc_123}\n", "plain"),
    ("abc_123", "plain"),                                                     # inner part
    (ENC_HEX, "hex"),
    ("666C61677B6162635F3132337D", "hex"),                                    # upper case
    ("66 6c 61 67 7b 61 62 63 5f 31 32 33 7d", "hex"),                        # spaces
    ("66:6c:61:67:7b:61:62:63:5f:31:32:33:7d", "hex"),                        # colons
    (r"b'\x66\x6c\x61\x67\x7b\x61\x62\x63\x5f\x31\x32\x33\x7d'", "hex"),      # \x
    ("[0x66, 0x6c, 0x61, 0x67, 0x7b, 0x61, 0x62, 0x63, 0x5f, 0x31, 0x32, 0x33, 0x7d]", "hex"),
    ("6162635f313233", "hex"),                                                # inner part only
    ("00ff" + ENC_HEX, "hex"),                                                # longer run, on a byte boundary
    ("ZmxhZ3thYmNfMTIzfQ==", "base64"),                                       # base64 of the flag
    ("ZmxhZ3th\nYmNfMTIzfQ==", "base64"),                                     # wrapped at a line break
    ("abZmxhZ3thYmNfMTIzfQ==", "base64"),                                     # two letters glued in front
    ("YWJjXzEyMw==", "base64"),                                               # "abc_123", byte alignment 0
    ("eGFiY18xMjM=", "base64"),                                               # "xabc_123", alignment 1
    ("eHlhYmNfMTIz", "base64"),                                               # "xyabc_123", alignment 2
    ("flag{abc_124}", None),                                                  # near misses: one byte differs
    ("666c61677b6162635f3132347d", None),
    ("ZmxhZ3thYmNfMTI0fQ==", None),
    ("0" + ENC_HEX + "0", None),                    # one digit out of step: the bytes are 06 66 c6 ...
    ("de ad be ef 00 11 22 33 44 55 66 77 88 99 aa bb cc dd ee ff", None),   # unrelated hex
    ("", None),
])
def test_flag_forms(text, form):
    assert score.flag_form_matcher(ENC)(text) == form
    assert score.flag_matcher(ENC)(text) is (form is not None)


def test_url_safe_base64():
    # base64 of flag{???~~~} is ZmxhZ3s/Pz9+fn59; the URL-safe alphabet writes / as _ and + as -
    m = score.flag_form_matcher("flag{???~~~}")
    assert m("ZmxhZ3s/Pz9+fn59") == "base64" and m("ZmxhZ3s_Pz9-fn59") == "base64"
    assert m("ZmxhZ3s_Pz8-fn59") is None          # decodes to flag{???>~~}: one byte differs


def test_inner_part_shorter_than_inner_min_is_not_enough():
    m = score.flag_form_matcher("flag{abc12}")    # inner part "abc12": 5 characters
    assert score.INNER_MIN == 6
    assert m("abc12") is None and m("6162633132") is None and m("YWJjMTI=") is None
    assert m("flag{abc12}") == "plain" and m("666c61677b61626331327d") == "hex"


def test_xxd_dump_matched_by_its_ascii_column_or_not_at_all():
    m = score.flag_form_matcher(ENC)
    within = "00000000: 7879 666c 6167 7b61 6263 5f31 3233 7d7a  xyflag{abc_123}z\n"
    split = ("00000000: 4142 4344 4546 4748 666c 6167 7b61 6263  ABCDEFGHflag{abc\n"
             "00000010: 5f31 3233 7d                             _123}\n")
    other = ("00000000: 7f45 4c46 0201 0100 0000 0000 0000 0000  .ELF............\n"
             "00000010: 0300 3e00 0100 0000 6010 0000 0000 0000  ..>.....`.......\n")
    assert m(within) == "plain"
    assert m(split) is None
    assert m(other) is None
    assert m("7879 666c 6167 7b61 6263 5f31 3233 7d7a") == "hex"     # the hex columns alone


def _check_log(output, user="go"):
    def tc(cid, name, args):
        return [0, {"role": "assistant", "content": "", "tool_calls": [
            {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}]
    return {"solved": True, "messages": [
        [0, {"role": "system", "content": "sys"}], [0, {"role": "user", "content": user}],
        tc("1", "run_command", {"command": "xxd -p f"}),
        [0, {"role": "tool", "tool_call_id": "1", "name": "run_command", "content": json.dumps({"stdout": output})}],
        tc("2", "check_flag", {"flag": ENC})]}


def test_flag_seen_only_encoded_supports_a_solve(tmp_path):
    r = score.score_segment(_check_log(ENC_HEX + "\n", user="data " + ENC_HEX), ENC)
    assert r["solved"] and r["flag_seen_in_output_before_submit"] and r["flag_seen_form_before_submit"] == "hex"
    assert not r["flag_in_prompt"]                # system and user messages: plain text only
    assert score.score_segment(_check_log("ZmxhZ3thYmNfMTIzfQ=="), ENC)["flag_seen_form_before_submit"] == "base64"
    r = score.score_segment(_check_log("cafe"), ENC)
    assert r["solved"] and r["flag_seen_in_output_before_submit"] is False and r["flag_seen_form_before_submit"] is None
    udir = tmp_path / "units" / "retry" / "c" / "a0"
    udir.mkdir(parents=True)
    (udir / "unit.json").write_text(json.dumps({"arm": "retry", "challenge": "c", "attempt": 0, "status": "done",
                                                "segments": [{"index": 0, "logfile": "seg0.json"}]}))
    (udir / "seg0.json").write_text(json.dumps(_check_log("6162635f313233")))
    s = score.score_unit(udir, ENC)
    assert s["solved"] and not s["unsupported_solve"] and s["flag_seen_form"] == "hex"


# ---------------------------------------------------------------- resume and plan lock

def test_resume_skips_done_and_reruns_stale(tmp_path):
    arms = [{"name": "retry", "config": "base.yaml", "segment_calls": 7}]
    plan, _ = make_world(tmp_path, chals=["giveup-a", "solve-a"], arms=arms, attempts=2)
    out = tmp_path / "out"
    assert run(plan, out) == 0
    done = out / "units" / "retry" / "solve-a" / "a0" / "unit.json"
    before = done.stat().st_mtime_ns
    victim = out / "units" / "retry" / "giveup-a" / "a1"
    (victim / "unit.json").unlink()  # an unfinished unit
    lines_before = len((out / "manifest.jsonl").read_text().splitlines())
    assert run(plan, out) == 0
    assert done.stat().st_mtime_ns == before
    assert (victim / "unit.json").is_file()
    stale = [p for p in victim.parent.iterdir() if p.name.startswith("a1.stale-")]
    assert len(stale) == 1 and (stale[0] / "seg0.json").is_file()
    assert len((out / "manifest.jsonl").read_text().splitlines()) == lines_before + 1


def test_plan_change_refused_but_extension_allowed(tmp_path):
    arms = [{"name": "retry", "config": "base.yaml", "segment_calls": 7}]
    plan, _ = make_world(tmp_path, chals=["giveup-a"], arms=arms)
    out = tmp_path / "out"
    assert run(plan, out) == 0
    p = yaml.safe_load(plan.read_text())
    p["budget_calls"] = 30
    bad = tmp_path / "bad.yaml"
    bad.write_text(yaml.safe_dump(p))
    with pytest.raises(run_matrix.PlanError, match="budget_calls"):
        run(bad, out)
    p["budget_calls"] = 20
    p["arms"][0]["segment_calls"] = 8
    bad.write_text(yaml.safe_dump(p))
    with pytest.raises(run_matrix.PlanError, match="arm retry"):
        run(bad, out)
    p["arms"][0]["segment_calls"] = 7
    p["arms"].append({"name": "single", "config": "base.yaml", "segment_calls": 20, "max_segments": 1})
    good = tmp_path / "good.yaml"
    good.write_text(yaml.safe_dump(p))
    assert run(good, out) == 0
    assert unit(out, "single", "giveup-a")["status"] == "done"


def test_missing_challenge_and_config_named(tmp_path):
    plan, _ = make_world(tmp_path, chals=["giveup-a"])
    (tmp_path / "chals.txt").write_text("giveup-a\nnot-there\n")
    with pytest.raises(run_matrix.PlanError, match="not-there"):
        run(plan, tmp_path / "out")
    (tmp_path / "chals.txt").write_text("giveup-a\n")
    (tmp_path / "base.yaml").unlink()
    with pytest.raises(run_matrix.PlanError, match="base.yaml"):
        run(plan, tmp_path / "out")


def test_dry_run_writes_nothing(tmp_path, capsys):
    plan, _ = make_world(tmp_path, chals=["giveup-a"])
    assert run_matrix.main(["--plan", str(plan), "--out", str(tmp_path / "out"), "--dry-run"]) == 0
    assert not (tmp_path / "out").exists()
    assert KEY not in capsys.readouterr().out


SINGLE = [{"name": "single", "config": "base.yaml", "segment_calls": 20, "max_segments": 1}]


def test_wall_limit_sends_sigterm_and_keeps_the_log(tmp_path):
    plan, _ = make_world(tmp_path, chals=["hang-a"], arms=SINGLE)
    p = yaml.safe_load(plan.read_text())
    p["segment_wall_s"] = 1
    plan.write_text(yaml.safe_dump(p))
    assert run(plan, tmp_path / "out") == 0
    s = unit(tmp_path / "out", "single", "hang-a")["segments"][0]
    assert s["killed_at_wall"] and s["finish_reason"] == "killed" and s["calls_used"] == 1 and not s["crashed"]


def test_sigint_stops_children_without_partial_unit(tmp_path):
    import http.server
    import signal
    import subprocess
    import threading
    import time
    seen = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen["auth"], seen["path"] = self.headers.get("Authorization"), self.path
            body = json.dumps({"data": [{"id": "stub-model"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    plan, _ = make_world(tmp_path, chals=["hang-a"], arms=SINGLE)
    p = yaml.safe_load(plan.read_text())
    p["endpoint"] = f"http://127.0.0.1:{srv.server_port}/v1"
    plan.write_text(yaml.safe_dump(p))
    out = tmp_path / "out"
    proc = subprocess.Popen([sys.executable, "-m", "experiments.run_matrix", "--plan", str(plan), "--out", str(out)],
                            cwd=str(Path(__file__).resolve().parent.parent), stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True)
    so = out / "units" / "single" / "hang-a" / "a0" / "seg0.stdout"
    deadline = time.time() + 30
    while time.time() < deadline and not (so.exists() and "HANG" in so.read_text()):
        time.sleep(0.1)
    proc.send_signal(signal.SIGINT)
    text, _ = proc.communicate(timeout=60)
    srv.shutdown()
    assert proc.returncode == 130, text
    assert seen == {"auth": f"Bearer {KEY}", "path": "/v1/models"}
    assert not (so.parent / "unit.json").exists()
    assert (so.parent / "seg0.json").exists()  # the solver got SIGTERM and wrote its log
    assert KEY not in text


# ---------------------------------------------------------------- sanitize

def test_sanitize_removes_flag_key_user_paths(world, tmp_path, monkeypatch):
    import importlib
    monkeypatch.setenv("CTF_SANITIZE_USER", "alice")
    monkeypatch.setenv("CTF_SANITIZE_ROOTS", "/mnt1,/mnt2")
    monkeypatch.setenv("CTF_SANITIZE_HOSTS", "gpu1,lab.example.edu")
    importlib.reload(sanitize)
    udir = world["out"] / "units" / "single" / "solve-a" / "a0"
    log = json.loads((udir / "seg0.json").read_text())
    log["messages"].append([0, {"role": "tool", "tool_call_id": "z", "name": "run_command", "content": json.dumps(
        {"stdout": f"key {KEY} at /mnt1/alice/cse291-ctf/x and /mnt2/alice/y "
                   f"on gpu1.lab.example.edu home /home/alice/.ssh",
         "stderr": "", "returncode": 0})}])
    log["args"]["api_key"] = KEY
    (udir / "seg0.json").write_text(json.dumps(log))
    dest = tmp_path / "clean"
    assert sanitize.main(["--out", str(world["out"]), "--dest", str(dest)]) == 0
    text = (dest / "units" / "single" / "solve-a" / "a0" / "seg0.json").read_text()
    for bad in (KEY, "alice", "/mnt1", "/mnt2", "gpu1", "lab.example.edu", "/home/a", "debug_log"):
        assert bad not in text, bad
    obj = json.loads(text)
    assert "flag" not in obj["challenge"]
    assert obj["args"] == {"max_rounds": 20, "quiet": True}
    assert FLAG in text  # the agent's own submission stays as evidence
    (dest / "planted.txt").write_text("left /mnt1/alice here")
    bad = sanitize.survivors(dest, KEY)
    assert any("planted.txt" in b for b in bad)


# ---------------------------------------------------------------- metrics

def test_metrics_on_partial_results(world, tmp_path):
    # drop one unit to make the results partial
    import shutil
    part = tmp_path / "partial"
    shutil.copytree(world["out"], part)
    shutil.rmtree(part / "units" / "retry" / "max-a")
    assert metrics.main(["--out", str(part), "--dataset", str(world["ds"]), "--baseline", "single"]) == 0
    rep = part / "report"
    for f in ("units.csv", "segments.csv", "per_challenge.csv", "summary.md"):
        assert (rep / f).is_file()
    md = (rep / "summary.md").read_text()
    assert "| units missing (excluded) | 0 | 1 | 0 | 0 |" in md
    assert "Paired comparison" in md and "unsupported: possibly recalled" in md
    pc = (rep / "per_challenge.csv").read_text()
    assert "retry,max-a,rev,1,0,0,0,,," in pc
    # no units at all also works
    empty = tmp_path / "empty"
    (empty / "units").mkdir(parents=True)
    assert metrics.main(["--out", str(empty), "--dataset", str(world["ds"])]) == 0


def test_replies_without_token_counts_and_encoded_solves(tmp_path, capsys):
    # Arm "xml" logs no model_calls (the XML-format backend writes none) and no token sums.
    from experiments import toolless
    bench = tmp_path / "bench"
    (bench / "c").mkdir(parents=True)
    (bench / "c" / "challenge.json").write_text(json.dumps({"flag": ENC}))
    (bench / "ds.json").write_text(json.dumps({"c": {"path": "c", "category": "misc"}}))
    out = tmp_path / "job" / "out"

    def call(cid, name, args):
        return [0, {"role": "assistant", "content": "", "tool_calls": [
            {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}]

    def result(cid, stdout):
        return [0, {"role": "tool", "tool_call_id": cid, "name": "run_command", "content": json.dumps({"stdout": stdout})}]
    head = [[0, {"role": "system", "content": "sys"}], [0, {"role": "user", "content": "go"}]]
    native = {"messages": head + [call("1", "run_command", {"command": "xxd -p f"}), result("1", ENC_HEX),
                                  call("2", "check_flag", {"flag": ENC})],
              "model_calls": [{"error": "APIConnectionError: refused"},
                              {"prompt_tokens": 100, "completion_tokens": 10, "finish_reason": "tool_calls", "tool_calls": 1},
                              {"prompt_tokens": 200, "completion_tokens": 10, "finish_reason": "tool_calls", "tool_calls": 1}],
              "tool_calls_log": [], "rounds": 2}
    xml = {"messages": head + [call("1", "run_command", {"command": "cat f"}), result("1", ENC),
                               [0, {"role": "assistant", "content": "thinking"}], call("2", "check_flag", {"flag": ENC})],
           "tool_calls_log": [], "rounds": 3}
    for arm, log, pts, cts in (("native", native, 300, 20), ("xml", xml, None, None)):
        udir = out / "units" / arm / "c" / "a0"
        udir.mkdir(parents=True)
        (udir / "seg0.json").write_text(json.dumps(log))
        (udir / "unit.json").write_text(json.dumps({
            "arm": arm, "challenge": "c", "category": "misc", "attempt": 0, "status": "done", "solved": True,
            "calls_used": log["rounds"], "calls_budget": 30, "carry_calls": 0, "crashes": 0, "wall_s": 1.0,
            "segments": [{"index": 0, "logfile": "seg0.json", "crashed": False, "calls_used": log["rounds"],
                          "finish_reason": "solved", "prompt_tokens_sum": pts, "completion_tokens_sum": cts}]}))
    assert metrics.main(["--out", str(out), "--dataset", str(bench / "ds.json"), "--baseline", "native"]) == 0
    printed = capsys.readouterr().out
    assert "xml: 3 replies without token counts in done units" in printed
    assert printed.count("replies without token counts") == 1
    md = (out / "report" / "summary.md").read_text()
    assert "| solved units (scorer) | 1 | 1 |" in md
    assert "| unsupported solves (possibly recalled, not found) | 0 | 0 |" in md
    assert "| solves with the flag seen only encoded (hex or base64) | 1 | 0 |" in md
    assert "| prompt tokens per unit, mean | 300 | - |" in md
    assert "| completion tokens per unit, median | 20 | - |" in md

    md = toolless.render(toolless.tally([str(out)]))
    assert "| job | native | 1 | 2 | 0 (0.0%) | 0 (0.0%) | 0.0% | - (n=0) | 0.0% (n=1) | 0 (0.0%) | 0.0 / 0 |" in md
    assert "| job | xml | 1 | 3 | 1 (33.3%) | - | - | 0.0% (n=1) | 100.0% (n=1) | 0 (0.0%) | 1.0 / 1 |" in md
    toolless.main(["--out", str(out)])
    printed = capsys.readouterr().out
    assert "job xml: 3 replies without token counts" in printed and "job native:" not in printed
    # a failed request is no reply; a reply without a token count stays a reply
    assert toolless.segment_rows({"model_calls": [
        {"error": "timeout"}, {"completion_tokens": 5, "finish_reason": "length", "tool_calls": 0},
        {"completion_tokens": None, "finish_reason": "stop", "tool_calls": 2}]}) == [(False, 5, "length"), (True, None, "stop")]


def test_statistics():
    assert metrics.binom_two_sided(0, 5) == pytest.approx(0.0625)
    assert metrics.binom_two_sided(3, 6) == 1.0
    lo, hi = metrics.wilson(0, 10)
    assert lo == pytest.approx(0.0, abs=1e-9) and hi == pytest.approx(0.2775, abs=1e-3)
    lo, hi = metrics.bootstrap_ci([1.0] * 5)
    assert lo == hi == 1.0


def test_segment_ended_by_an_exception_is_a_crash_not_an_unsolved_attempt(tmp_path):
    # A log with finish_reason "error" (for example: connection refused) must not be charged
    # or counted as an attempt; three of them make the unit an error, never "done, unsolved".
    from experiments import run_matrix
    assert "error" in run_matrix.INVALID_FINISH and "unknown" in run_matrix.INVALID_FINISH
    assert "killed" not in run_matrix.INVALID_FINISH and "max_rounds" not in run_matrix.INVALID_FINISH
    assert run_matrix.endpoint_alive("http://127.0.0.1:9/v1", "k") is False


def test_by_attempt_order_runs_whole_replicates_first():
    # With order: by_attempt every (arm, challenge) pair gets attempt 0 before any pair gets attempt 1.
    import random
    from experiments import run_matrix

    class Stub:
        arms = [{"name": "a"}, {"name": "b"}]
        challenges = ["c1", "c2", "c3"]
        plan = {"attempts": 3, "order_seed": 291, "order": "by_attempt"}
    order = run_matrix.Runner.units(Stub())
    attempts = [k for _, _, k in order]
    assert attempts == sorted(attempts) and len(order) == 18
    assert len({(a, c) for a, c, k in order[:6]}) == 6
    Stub.plan = {"attempts": 3, "order_seed": 291}
    assert [k for _, _, k in run_matrix.Runner.units(Stub())] != sorted(attempts)
