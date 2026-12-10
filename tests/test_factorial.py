"""Tests for the 2x2 memory contrasts (experiments/factorial.py)."""
import json

from experiments import factorial


def table(values):
    """values: arm -> challenge -> list of solved outcomes (0/1)."""
    return {arm: {c: [{"solved": float(v), "surfaced": float(v), "calls_used": 30.0} for v in vs]
                  for c, vs in chals.items()} for arm, chals in values.items()}


def test_record_and_note_effects_and_interaction():
    t = table({"retry": {"a": [0, 0], "b": [0, 0]},
               "memory_note": {"a": [0, 0], "b": [1, 0]},
               "memory_record": {"a": [1, 1], "b": [0, 0]},
               "memory_both": {"a": [1, 1], "b": [1, 1]}})
    named = dict(factorial.contrasts_for(t))
    record = factorial.contrast(t, named["record effect: (record + both)/2 - (retry + note)/2"], "solved")
    note = factorial.contrast(t, named["note effect: (note + both)/2 - (retry + record)/2"], "solved")
    inter = factorial.contrast(t, named["interaction: (both - record) - (note - retry)"], "solved")
    # per challenge: a: retry 0, note 0, record 1, both 1; b: retry 0, note .5, record 0, both 1
    assert abs(record["mean"] - ((1.0 - 0.0) + (0.5 - 0.25)) / 2) < 1e-9 and record["n"] == 2
    assert abs(note["mean"] - ((0.5 - 0.5) + (0.75 - 0.0)) / 2) < 1e-9
    assert abs(inter["mean"] - ((1 - 1 - 0 + 0) + (1 - 0 - 0.5 + 0)) / 2) < 1e-9
    assert record["pos"] == 2 and record["neg"] == 0 and record["lo"] <= record["mean"] <= record["hi"]


def test_only_challenges_present_in_every_arm_are_used():
    t = table({"retry": {"a": [0], "b": [0]}, "memory_record": {"a": [1]}})
    c = factorial.contrast(t, {"memory_record": 1, "retry": -1}, "solved")
    assert c["n"] == 1 and c["mean"] == 1.0
    assert factorial.contrast(t, {"memory_both": 1, "retry": -1}, "solved") is None


def test_across_challenge_contrasts_are_listed_once():
    t = table({"retry": {"a": [0]}, "retry_lessons_others": {"a": [1]}, "single": {"a": [0]}})
    names = [n for n, _ in factorial.contrasts_for(t)]
    assert names.count("retry_lessons_others - retry") == 1 and "retry - single" in names


def test_surfaced_counts_hex_and_base64(tmp_path):
    flag = "flag{abc_123}"
    bench = tmp_path / "bench"
    (bench / "c").mkdir(parents=True)
    (bench / "c" / "challenge.json").write_text(json.dumps({"flag": flag}))
    (bench / "ds.json").write_text(json.dumps({"c": {"path": "c", "category": "misc"}}))
    out = tmp_path / "out"
    outputs = {"retry": "666c61677b6162635f3132337d",          # hex of the flag
               "memory_note": "ZmxhZ3thYmNfMTIzfQ==",           # base64 of the flag
               "memory_record": "flag{abc_124}",                # one byte differs
               "memory_both": "666c61677b6162635f3132347d"}     # hex of flag{abc_124}
    for arm, stdout in outputs.items():
        udir = out / "units" / arm / "c" / "a0"
        udir.mkdir(parents=True)
        log = {"messages": [
            [0, {"role": "assistant", "content": "", "tool_calls": [
                {"id": "1", "type": "function", "function": {"name": "run_command", "arguments": "{}"}}]}],
            [0, {"role": "tool", "tool_call_id": "1", "name": "run_command", "content": json.dumps({"stdout": stdout})}]]}
        (udir / "seg0.json").write_text(json.dumps(log))
        (udir / "unit.json").write_text(json.dumps({"arm": arm, "challenge": "c", "attempt": 0, "status": "done",
                                                    "calls_used": 1, "segments": [{"index": 0, "logfile": "seg0.json"}]}))
    got = {arm: factorial.unit_outcomes(out / "units" / arm / "c" / "a0", flag) for arm in outputs}
    assert {arm: (r["surfaced"], r["solved"]) for arm, r in got.items()} == {
        "retry": (1.0, 0.0), "memory_note": (1.0, 0.0), "memory_record": (0.0, 0.0), "memory_both": (0.0, 0.0)}
    factorial.main(["--out", str(out), "--dataset", str(bench / "ds.json")])
    md = (out / "report" / "factorial.md").read_text()
    assert ("appeared in some tool output of the unit as plain text, or as hex or base64 of its UTF-8 bytes; "
            "a solved unit always counts as surfaced.") in md
    assert "| retry | 1 | 1 | 0 | 1 | 1.0 |" in md and "| memory_record | 1 | 1 | 0 | 0 | 1.0 |" in md
