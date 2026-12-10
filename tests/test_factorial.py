"""Tests for the 2x2 memory contrasts (experiments/factorial.py)."""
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
