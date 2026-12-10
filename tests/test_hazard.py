"""Tests for experiments.hazard on fabricated run directories in the real unit and segment format.

The run has five challenges A to E, a budget of 30 calls and segments of 10. Every expected number
below is counted by hand from the units written in build(); the comments give the counts.
"""
import csv
import json

import pytest

from experiments import factorial, hazard

TRUE = "flag{hazard_true_value}"
CHALS = ("A", "B", "C", "D", "E")
PLAN = """dataset: {dataset}
challenges: list.txt
attempts: 2
budget_calls: 30
min_segment_calls: 5
endpoint: http://127.0.0.1:1/v1
key_file: key
arms:
  - {{name: single, config: base.yaml, segment_calls: 30, max_segments: 1, carry: none}}
  - {{name: retry, config: base.yaml, segment_calls: 10, carry: none}}
  - {{name: memory_note, config: base.yaml, segment_calls: 10, carry: summary}}
  - {{name: memory_record, config: base.yaml, segment_calls: 10, carry: facts}}
  - {{name: memory_both, config: base.yaml, segment_calls: 10, carry: hybrid}}
  - {{name: retry_lessons_others, config: others.yaml, segment_calls: 10, carry: none}}
"""


def seg(calls=10, solve=None, flag=None, finish=None):
    """A segment log with one tool call per model call. The true flag is in the tool output of call
    `flag`; call `solve` submits it, and the segment ends there."""
    calls = solve or calls
    msgs = [["t", {"role": "system", "content": "sys"}], ["t", {"role": "user", "content": "Solve it."}]]
    tcl = []
    for r in range(1, calls + 1):
        cid = f"id{r}"
        if r == solve:
            name, args, result = "check_flag", {"flag": TRUE}, {"correct": True}
        else:
            text = f"output of step {r}" + (f" {TRUE}" if r == flag else "")
            name, args, result = "run_command", {"command": f"step {r}"}, {"stdout": text, "returncode": 0}
        msgs.append(["t", {"role": "assistant", "content": "", "tool_calls": [
            {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}])
        msgs.append(["t", {"role": "tool", "tool_call_id": cid, "name": name, "content": json.dumps(result)}])
        tcl.append({"round": r, "name": name, "id": cid, "flag": args.get("flag"), "correct": result.get("correct")})
    return {"messages": msgs, "tool_calls_log": tcl, "rounds": calls, "solved": bool(solve),
            "finish_reason": finish or ("solved" if solve else "max_rounds"),
            "args": {"config": "base.yaml", "model_call_budget": 10, "carry_file": None}}


def unit(out, arm, chal, logs, notes=(), crashed=(), attempt=0, status="done", seg_budget=10):
    """units/<arm>/<chal>/a<attempt> with the logs in run order. `crashed`: indices of crashed
    segments (their log is written but does not count). `notes`: indices of segments preceded by
    a note that cost one model call."""
    udir = out / "units" / arm / chal / f"a{attempt}"
    udir.mkdir(parents=True)
    segs, carries = [], []
    for k, log in enumerate(logs):
        log = dict(log, args=dict(log["args"], logfile=str(udir / f"seg{k}.json")))
        (udir / f"seg{k}.json").write_text(json.dumps(log), encoding="utf-8")
        if k in notes:
            carries.append({"before_segment": k, "model_calls": 1, "chars": 40})
        segs.append({"index": k, "logfile": f"seg{k}.json", "calls_used": log["rounds"], "calls_budget": seg_budget,
                     "crashed": k in crashed, "solved": log["solved"] and k not in crashed, "carry_chars": 0})
    solved = [s["index"] for s in segs if s["solved"]]
    (udir / "unit.json").write_text(json.dumps({
        "arm": arm, "challenge": chal, "category": "rev", "attempt": attempt, "status": status,
        "solved": bool(solved), "solved_segment": solved[0] if solved else None,
        "calls_used": sum(s["calls_used"] for s in segs if not s["crashed"]) + len(carries), "calls_budget": 30,
        "carries": carries, "segments": segs, "arm_config_sha256": "base"}), encoding="utf-8")


def build(tmp_path):
    bench = tmp_path / "bench"
    for c in CHALS:
        (bench / c).mkdir(parents=True)
        (bench / c / "challenge.json").write_text(json.dumps({"flag": TRUE}), encoding="utf-8")
    dataset = bench / "dataset.json"
    dataset.write_text(json.dumps({c: {"path": c, "category": "rev"} for c in CHALS}), encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    (out / "plan.yaml").write_text(PLAN.format(dataset=dataset), encoding="utf-8")
    # retry: A solved in the third segment (the flag never in tool output: an unsupported solve);
    # B after a crashed segment whose output held the flag, then in its second counted segment;
    # C surfaced in the second segment, never solved; D and E solved in the first segment.
    unit(out, "retry", "A", [seg(), seg(), seg(solve=4)])
    unit(out, "retry", "A", [seg()], attempt=1, status="error")
    unit(out, "retry", "B", [seg(3, flag=2, finish="error"), seg(), seg(solve=2, flag=1)], crashed=(0,))
    unit(out, "retry", "C", [seg(), seg(flag=5), seg()])
    unit(out, "retry", "D", [seg(solve=3)])
    unit(out, "retry", "E", [seg(solve=1)])
    # memory_note: a one-call note before each later segment, so the third segment has 8 calls.
    # A solves at call 10 of its second segment, which is call 21 of the budget.
    unit(out, "memory_note", "A", [seg(), seg(solve=10)], notes=(1,))
    unit(out, "memory_note", "B", [seg(solve=5)])
    unit(out, "memory_note", "C", [seg(), seg(), seg(8)], notes=(1, 2))
    unit(out, "memory_note", "D", [seg(), seg(), seg(8)], notes=(1, 2))
    unit(out, "memory_note", "E", [seg(solve=2)])
    # memory_record: C has the flag in tool output in its first segment and never solves
    unit(out, "memory_record", "A", [seg(solve=7)])
    unit(out, "memory_record", "B", [seg(), seg(), seg()])
    unit(out, "memory_record", "C", [seg(flag=2), seg(), seg()])
    unit(out, "memory_record", "D", [seg(), seg(), seg()])
    unit(out, "memory_record", "E", [seg(solve=4)])
    # single: one conversation; solves at calls 15, 25 (flag in output at call 9), 4 and 13; D gives up at 12
    unit(out, "single", "A", [seg(solve=15)], seg_budget=30)
    unit(out, "single", "B", [seg(solve=25, flag=9)], seg_budget=30)
    unit(out, "single", "C", [seg(solve=4)], seg_budget=30)
    unit(out, "single", "D", [seg(12, finish="give_up")], seg_budget=30)
    unit(out, "single", "E", [seg(solve=13)], seg_budget=30)
    # retry_lessons_others: solved in the first segment on A, D and E
    unit(out, "retry_lessons_others", "A", [seg(solve=2)])
    unit(out, "retry_lessons_others", "B", [seg(), seg(), seg()])
    unit(out, "retry_lessons_others", "C", [seg(), seg(), seg()])
    unit(out, "retry_lessons_others", "D", [seg(solve=6)])
    unit(out, "retry_lessons_others", "E", [seg(solve=3)])
    # memory_both is in the plan and has no units
    return out, dataset


@pytest.fixture
def run(tmp_path):
    out, dataset = build(tmp_path)
    return hazard.collect(out, dataset), out, dataset


def by_window(rows):
    return {r["window"]: r for r in rows}


def test_windows_and_event_positions(run):
    data, _, _ = run
    u = {(x["arm"], x["challenge"]): x for x in data["units"]}
    assert data["size"] == 10 and len(data["units"]) == 25 and data["unfinished"] == {"retry": 1}
    assert u["retry", "A"]["solved"] == 3 and u["retry", "D"]["solved"] == 1
    # the crashed segment is skipped: B's solve is in its second counted segment, and the flag in the
    # crashed segment's output does not make B surface in window 1
    assert (u["retry", "B"]["solved"], u["retry", "B"]["surfaced"]) == (2, 2)
    assert [w["calls"] for w in u["retry", "B"]["windows"]] == [10, 2]
    # single: calls 15, 25 and 4 fall in windows 2, 3 and 1; D's 12 calls span windows 1 and 2
    assert (u["single", "A"]["solved"], u["single", "B"]["solved"], u["single", "C"]["solved"]) == (2, 3, 1)
    assert [w["calls"] for w in u["single", "D"]["windows"]] == [10, 2] and u["single", "D"]["solved"] is None
    # the note shifts the budget by one call, not the windows: call 21 of the budget is in segment 2
    assert u["memory_note", "A"]["solved"] == 2
    assert u["memory_note", "C"]["windows"] == [{"calls": 10, "note_calls": 0}, {"calls": 10, "note_calls": 1},
                                                {"calls": 8, "note_calls": 1}]
    # surfaced without solved, and surfaced before solved
    assert (u["retry", "C"]["solved"], u["retry", "C"]["surfaced"]) == (None, 2)
    assert (u["memory_record", "C"]["solved"], u["memory_record", "C"]["surfaced"]) == (None, 1)
    assert (u["single", "B"]["solved"], u["single", "B"]["surfaced"]) == (3, 1)
    assert u["retry", "A"]["unsupported"] and not u["retry", "B"]["unsupported"]


def test_unit_outcomes_agree_with_factorial(run):
    data, out, _ = run
    for x in data["units"]:
        f = factorial.unit_outcomes(out / "units" / x["arm"] / x["challenge"] / "a0", TRUE)
        assert (f["solved"], f["surfaced"]) == (float(x["solved"] is not None), float(x["surfaced"] is not None))


def test_rate_by_window(run):
    units = run[0]["units"]
    r = by_window(hazard.rate_rows(units, "retry", "solved")[0])
    # window 1: A..E enter, D and E solve; window 2: A, B, C enter, B solves; window 3: A, C enter, A solves
    assert [(r[w]["units"], r[w]["events"]) for w in (1, 2, 3)] == [(5, 2), (3, 1), (2, 1)]
    # solver calls: 10+10+10+3+1, then A 10 + B 2 + C 10, then A 4 + C 10
    assert [r[w]["solver_calls"] for w in (1, 2, 3)] == [34, 22, 14] and r[3]["unsupported_solves"] == 1
    r = by_window(hazard.rate_rows(units, "memory_note", "solved")[0])
    assert [(r[w]["units"], r[w]["events"]) for w in (1, 2, 3)] == [(5, 2), (3, 1), (2, 0)]
    assert [(r[w]["solver_calls"], r[w]["note_calls"]) for w in (2, 3)] == [(30, 3), (16, 2)]
    r = by_window(hazard.rate_rows(units, "single", "solved")[0])
    # window 2: A (5 calls), B (10), D (2), E (3) enter; A and E solve. window 3: B alone (5 calls)
    assert [(r[w]["units"], r[w]["events"], r[w]["solver_calls"]) for w in (1, 2, 3)] == \
        [(5, 1, 44), (4, 2, 20), (1, 1, 5)]
    rows, empty = hazard.rate_rows(units, "single", "surfaced")
    # B surfaces at call 9; A and E surface when they solve in window 2; no unit is left for window 3
    assert [(x["window"], x["units"], x["events"]) for x in rows] == [(1, 5, 2), (2, 3, 2)] and empty == [3]
    rows, _ = hazard.rate_rows(units, "retry", "surfaced")
    assert [(x["units"], x["events"]) for x in rows] == [(5, 2), (3, 2), (1, 1)]
    assert all(x["lo"] <= x["rate"] <= x["hi"] for x in rows)


def test_pool_of_first_segments(run):
    units = run[0]["units"]
    # first segments of retry, memory_note, memory_record (memory_both has none); retry B's first is seg1
    assert hazard.first_counts(units, hazard.POOL, "solved") == \
        {"A": [1, 3], "B": [1, 3], "C": [0, 3], "D": [1, 3], "E": [3, 3]}
    assert hazard.first_counts(units, hazard.POOL, "surfaced") == \
        {"A": [1, 3], "B": [1, 3], "C": [1, 3], "D": [1, 3], "E": [3, 3]}


def test_expected_counts_leave_the_arm_out(run):
    units = run[0]["units"]
    pool = list(hazard.POOL)
    # retry: p_c from memory_note and memory_record only: A 1/2, B 1/2, C 0. With retry's own first
    # segments it would be 1/3, 1/3, 0 and the expected count 0.67 instead of 1.
    r = by_window(hazard.expected_rows(units, "retry", "solved", pool)[0])
    assert (r[2]["units"], r[2]["events"], r[2]["expected"]) == (3, 1, pytest.approx(1.0))
    assert (r[3]["units"], r[3]["events"], r[3]["expected"]) == (2, 1, pytest.approx(0.5))
    # memory_note: p_c from retry and memory_record: A 1/2, C 0, D 1/2
    r = by_window(hazard.expected_rows(units, "memory_note", "solved", pool)[0])
    assert (r[2]["events"], r[2]["expected"], r[3]["events"], r[3]["expected"]) == \
        (1, pytest.approx(1.0), 0, pytest.approx(0.5))
    # memory_record: p_c from retry and memory_note: B 1/2, C 0, D 1/2 (with its own: 1/3, 0, 1/3)
    r = by_window(hazard.expected_rows(units, "memory_record", "solved", pool)[0])
    assert (r[2]["events"], r[2]["expected"], r[2]["observed_minus_expected"]) == \
        (0, pytest.approx(1.0), pytest.approx(-1.0))
    # single is not pooled: p_c from all three pooled arms, A, B, D 1/3 and E 1 (all pooled first
    # segments solve); C (none solves) enters no later window
    r = by_window(hazard.expected_rows(units, "single", "solved", pool)[0])
    assert (r[2]["units"], r[2]["events"], r[2]["expected"]) == (4, 2, pytest.approx(2.0))
    assert (r[3]["units"], r[3]["events"], r[3]["expected"]) == (1, 1, pytest.approx(1 / 3))
    # surfaced, retry: p_c A 1/2, B 1/2, C 1/2 (memory_record C surfaced in its first segment)
    r = by_window(hazard.expected_rows(units, "retry", "surfaced", pool)[0])
    assert (r[2]["events"], r[2]["expected"], r[3]["events"], r[3]["expected"]) == \
        (2, pytest.approx(1.5), 1, pytest.approx(0.5))
    assert all(x["lo"] <= x["observed_minus_expected"] <= x["hi"] for x in r.values())
    # an arm whose challenges have no pooled first segment gets no row
    assert hazard.expected_rows(units, "retry", "solved", ["retry"]) == ([], [2, 3])


def test_first_segments_with_memory_from_other_challenges(run):
    units = run[0]["units"]
    rows, absent = hazard.other_memory_rows(units, "solved", list(hazard.POOL))
    (row,) = rows
    # per challenge: A 1 - 1/3, B 0 - 1/3, C 0 - 0, D 1 - 1/3, E 1 - 1; mean 0.2
    assert (row["arm"], row["challenges"], row["events"], row["units"], row["pool_events"], row["pool_units"]) == \
        ("retry_lessons_others", 5, 3, 5, 6, 15)
    assert row["mean_difference"] == pytest.approx(0.2) and (row["higher"], row["lower"]) == (2, 1)
    assert row["sign_p"] == pytest.approx(1.0)
    assert "retry_lessons" in absent and "retry_lessons_others" not in absent
    (row,), _ = hazard.other_memory_rows(units, "surfaced", list(hazard.POOL))
    # surfaced: pool C is 1/3, so C gives 0 - 1/3; mean (2/3 - 1/3 - 1/3 + 2/3 + 0) / 5
    assert row["mean_difference"] == pytest.approx(2 / 15) and (row["higher"], row["lower"]) == (2, 2)


def test_bootstrap_uses_the_draws_of_factorial():
    diffs = [0.5, -0.25, 0.0, 1.0, 0.25, -1.0, 0.75]
    t = {"x": {str(i): [{"solved": d}] for i, d in enumerate(diffs)},
         "y": {str(i): [{"solved": 0.0}] for i in range(len(diffs))}}
    c = factorial.contrast(t, {"x": 1, "y": -1}, "solved")
    assert hazard.interval(diffs, lambda s: sum(s) / len(s)) == (c["lo"], c["hi"])


def test_report_files(run, tmp_path):
    _, out, dataset = run
    dest = tmp_path / "rep"
    assert hazard.main(["--out", str(out), "--dataset", str(dataset), "--dest", str(dest)]) == 0
    md = (dest / "hazard.md").read_text(encoding="utf-8")
    with open(dest / "hazard.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    # memory_both is in the plan without units: named as left out, never a row of zeros
    assert "with no finished unit, left out of every table: `memory_both`." in md
    assert not any(r["arm"] == "memory_both" for r in rows)
    assert "Units not finished (status other than done), left out: `retry` 1." in md
    assert "No unit entered these windows (left out): `single` calls 21-30." in md
    assert "No finished units in `memory_both`; the pool is `retry`, `memory_note`, `memory_record`." in md
    assert "First segments per challenge: 3 in 5 challenges." in md
    assert "identical across the pooled units of a challenge in 5 of 5 challenges" in md
    assert "| solved | 5 | 1 | 3 | 1 |" in md       # p_c = 0 on C, 1/3 on A, B, D, 1 on E
    table2 = md.split("## 2.")[1].split("## 3.")[0]
    assert table2.index("| retry | segment 2 |") < table2.index("| single | calls 11-20 |")
    assert "| single | calls 11-20 | 4 | 4 | 2 | 2.00 | +0.00 |" in table2
    first = [r for r in rows if r["table"] == "2" and r["outcome"] == "solved"][0]
    assert (first["arm"], first["window"], first["events"]) == ("retry", "2", "1")
    assert {r["challenge"] for r in rows if r["table"] == "pool"} == set(CHALS)
