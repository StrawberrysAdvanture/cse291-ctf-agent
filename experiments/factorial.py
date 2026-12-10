"""Contrasts for the memory design, computed over challenges.

    python -m experiments.factorial --out <dir> --dataset <dataset.json> [--dest <dir>]

The four arms retry, memory_note, memory_record and memory_both are a 2x2 design: a restart
carries the code-built record or not, and the model's note or not. This script reports

  record effect   mean(memory_record, memory_both) - mean(retry, memory_note)
  note effect     mean(memory_note, memory_both)   - mean(retry, memory_record)
  interaction     (memory_both - memory_record)    - (memory_note - retry)

and simple differences: every arm against `single` and against `retry`, and each arm with
memory across challenges against the same arm without it. The unit of analysis is the
challenge: for each challenge and arm the outcome is the mean over that arm's finished units,
and a contrast is the mean over challenges of the per-challenge contrast, with a 95% bootstrap
interval (challenges resampled 10,000 times, seed 291) and an exact two-sided sign test.
Only challenges with at least one finished unit in every arm of a contrast are used; n is
printed with every number.

Outcomes:
  solved       the unit submitted the true flag (experiments/score.py)
  surfaced     the true flag, or its inner part of at least 6 characters, appeared in some
               tool output of the unit, whether or not it was submitted; as plain text, or as
               hex or base64 of its UTF-8 bytes (experiments.score.flag_form_matcher)
  calls_used   model calls charged to the unit (lower is cheaper)
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

from experiments import score
from experiments.metrics import binom_two_sided

BOOT_DRAWS = 10000
BOOT_SEED = 291
OUTCOMES = ("solved", "surfaced", "calls_used")
FACTORIAL = ("retry", "memory_note", "memory_record", "memory_both")
ACROSS = [("retry_lessons", "retry"), ("retry_lessons_others", "retry"), ("retry_cases_others", "retry"),
          ("memory_both_lessons", "memory_both"), ("memory_both_lessons_others", "memory_both"),
          # second held-out comparison (experiments/plans/heldout_second.yaml): the pooled record
          # with and without what failed, and the team's in-conversation memory against its
          # own no-memory reference
          ("retry_pool_history", "retry_pool"), ("single_team_memory", "single_team_harness")]


def counted_segments(udir: Path, unit: dict):
    """Logs of the segments that count: a segment that crashed or ended by an exception was
    rerun by the runner and is not part of the attempt."""
    listed = unit.get("segments")
    if not isinstance(listed, list):
        return sorted(udir.glob("seg*.json"))
    return [udir / s["logfile"] for s in listed if isinstance(s, dict) and not s.get("crashed") and s.get("logfile")]


def unit_outcomes(udir: Path, flag: str) -> dict | None:
    unit = score.load_json(udir / "unit.json")
    if not isinstance(unit, dict) or unit.get("status") != "done":
        return None
    seen = score.flag_matcher(flag)
    solved = surfaced = False
    for seg in counted_segments(udir, unit):
        log = score.load_json(seg)
        if not isinstance(log, dict):
            continue
        if seen(score.tool_output_text(log)):
            surfaced = True
        if score.score_segment(log, flag).get("solved"):
            solved = True
    return {"arm": unit["arm"], "challenge": unit["challenge"], "category": unit.get("category"),
            "solved": float(solved), "surfaced": float(surfaced or solved),
            "calls_used": float(unit.get("calls_used") or 0)}


def collect(out: Path, dataset_path: Path):
    dataset = score.load_dataset(dataset_path)
    flags = {}
    table = defaultdict(lambda: defaultdict(list))     # arm -> challenge -> [unit outcome dicts]
    for udir in score.iter_unit_dirs(out):
        chal = udir.parent.name
        if chal not in flags:
            flags[chal] = score.true_flag(dataset_path, chal, dataset)
        row = unit_outcomes(udir, flags[chal])
        if row is not None:
            table[row["arm"]][chal].append(row)
    return table


def cell(table, arm, chal, outcome):
    rows = table.get(arm, {}).get(chal) or []
    return sum(r[outcome] for r in rows) / len(rows) if rows else None


def contrast(table, weights: dict, outcome: str):
    """weights: arm -> coefficient. Returns statistics over the challenges present in every arm."""
    arms = list(weights)
    challenges = sorted(set.intersection(*(set(table.get(a, {})) for a in arms))) if all(a in table for a in arms) else []
    diffs = [sum(w * cell(table, a, c, outcome) for a, w in weights.items()) for c in challenges]
    if not diffs:
        return None
    mean = sum(diffs) / len(diffs)
    rng = random.Random(BOOT_SEED)
    n = len(diffs)
    boots = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(BOOT_DRAWS))
    pos, neg = sum(d > 1e-12 for d in diffs), sum(d < -1e-12 for d in diffs)
    return {"n": n, "mean": mean, "lo": boots[int(0.025 * BOOT_DRAWS)], "hi": boots[int(0.975 * BOOT_DRAWS) - 1],
            "pos": pos, "neg": neg, "sign_p": binom_two_sided(min(pos, neg), pos + neg) if pos + neg else 1.0}


def contrasts_for(table):
    out = []
    if all(a in table for a in FACTORIAL):
        out += [("record effect: (record + both)/2 - (retry + note)/2",
                 {"memory_record": .5, "memory_both": .5, "retry": -.5, "memory_note": -.5}),
                ("note effect: (note + both)/2 - (retry + record)/2",
                 {"memory_note": .5, "memory_both": .5, "retry": -.5, "memory_record": -.5}),
                ("interaction: (both - record) - (note - retry)",
                 {"memory_both": 1, "memory_record": -1, "memory_note": -1, "retry": 1})]
    for base in ("single", "retry"):
        for arm in sorted(table):
            if arm != base and base in table and not arm.startswith("single"):
                out.append((f"{arm} - {base}", {arm: 1, base: -1}))
    for arm, base in ACROSS:
        if arm in table and base in table and (f"{arm} - {base}", {arm: 1, base: -1}) not in out:
            out.append((f"{arm} - {base}", {arm: 1, base: -1}))
    seen, unique = set(), []
    for name, w in out:
        if name not in seen:
            seen.add(name)
            unique.append((name, w))
    return unique


def fmt(x, outcome):
    return f"{x:+.2f}" if outcome == "calls_used" else f"{100 * x:+.1f}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--dest")
    args = ap.parse_args(argv)
    out = Path(args.out)
    dest = Path(args.dest) if args.dest else out / "report"
    dest.mkdir(parents=True, exist_ok=True)
    table = collect(out, Path(args.dataset))
    lines = ["# Memory contrasts over challenges", "",
             "Per-challenge means over finished units; differences in percentage points for `solved` and "
             "`surfaced`, in model calls for `calls_used`; 95% bootstrap interval over challenges "
             f"({BOOT_DRAWS} draws, seed {BOOT_SEED}); exact two-sided sign test.", "",
             "`surfaced`: the true flag, or its inner part of at least "
             f"{score.INNER_MIN} characters, appeared in some tool output of the unit as plain text, or as "
             "hex or base64 of its UTF-8 bytes; a solved unit always counts as surfaced.", "",
             "## Arms", "", "| arm | challenges | units | solved units | units with the flag in tool output | mean calls |",
             "|---|---|---|---|---|---|"]
    for arm in sorted(table):
        rows = [r for c in table[arm].values() for r in c]
        lines.append(f"| {arm} | {len(table[arm])} | {len(rows)} | {int(sum(r['solved'] for r in rows))} | "
                     f"{int(sum(r['surfaced'] for r in rows))} | {sum(r['calls_used'] for r in rows) / len(rows):.1f} |")
    csv_rows = []
    for outcome in OUTCOMES:
        lines += ["", f"## Outcome: {outcome}", "",
                  "| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |",
                  "|---|---|---|---|---|---|"]
        for name, weights in contrasts_for(table):
            c = contrast(table, weights, outcome)
            if c is None:
                continue
            lines.append(f"| {name} | {c['n']} | {fmt(c['mean'], outcome)} | [{fmt(c['lo'], outcome)}, "
                         f"{fmt(c['hi'], outcome)}] | {c['pos']} / {c['neg']} | {c['sign_p']:.3f} |")
            csv_rows.append({"outcome": outcome, "contrast": name, **c})
    (dest / "factorial.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(dest / "factorial.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["outcome", "contrast", "n", "mean", "lo", "hi", "pos", "neg", "sign_p"])
        w.writeheader()
        w.writerows(csv_rows)
    print(f"wrote {dest / 'factorial.md'} ({len(csv_rows)} contrasts over {len(table)} arms)")


if __name__ == "__main__":
    main()
