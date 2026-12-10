"""How the model calls were spent, compared between arms over challenges.

    python -m experiments.process --units <report/units.csv> [--dest <dir>] [--base retry ...]
        [--only-challenges <list file>] [--suffix TEXT]

Reads units.csv as experiments/metrics.py writes it. For every arm and challenge an outcome is
a ratio of sums over that arm's finished units on the challenge; a contrast is the mean over
challenges of the difference between two arms, with a 95% bootstrap interval (challenges
resampled 10,000 times, seed 291) and an exact two-sided sign test, as in
experiments/factorial.py. A challenge counts for a contrast only when both arms have a value
there (a unit that made no tool call has no value for the per-tool-call outcomes).

Outcomes (named before the second held-out comparison ran):
  failed_calls     tool calls that ended in an error status (parse_error, unknown_tool, error,
                   timeout) or were a command with a nonzero exit status, per 100 tool calls
  no_such_file     results that said a file was not found, per 100 tool calls
  unknown_tool     calls to a tool that does not exist, per 100 tool calls
  repeats          tool calls that repeat an earlier call of the same conversation, per 100
  no_tool_replies  replies without a tool call, per 100 replies (model calls without the calls
                   that wrote a note)
  late_calls       model calls after the last new distinct action, per 100 model calls
  distinct_actions distinct tool calls per unit
  solved           solved units per 100 units (the same contrast as factorial.py, for reference)
"""
from __future__ import annotations

import argparse
import csv
import random
from collections import defaultdict
from pathlib import Path

from experiments.factorial import ACROSS, BOOT_DRAWS, BOOT_SEED
from experiments.metrics import binom_two_sided

FAILED = ("st_parse_error", "st_unknown_tool", "st_error", "st_timeout", "shell_nonzero")
# name -> (numerator columns, denominator columns or None for "per unit", scale)
OUTCOMES = {
    "failed_calls": (FAILED, ("tool_calls",), 100),
    "no_such_file": (("no_such_file",), ("tool_calls",), 100),
    "unknown_tool": (("st_unknown_tool",), ("tool_calls",), 100),
    "repeats": (("repeats",), ("tool_calls",), 100),
    "no_tool_replies": (("no_tool_call_replies",), ("calls_used", "-carry_calls"), 100),
    "late_calls": (("calls_after_last_new_action",), ("calls_used", "-carry_calls"), 100),
    "distinct_actions": (("distinct_actions",), None, 1),
    "solved": (("solved",), None, 100),
}


def _num(v):
    if v in (None, "", "None"):
        return 0.0
    if v in ("True", "False"):
        return float(v == "True")
    return float(v)


def load(units_csv, only=None):
    """arm -> challenge -> list of unit rows (finished units only)."""
    table = defaultdict(lambda: defaultdict(list))
    with open(units_csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    need = {c.lstrip("-") for nums, dens, _ in OUTCOMES.values() for c in nums + (dens or ())}
    missing = sorted(need - set(rows[0].keys())) if rows else sorted(need)
    if missing:
        raise SystemExit(f"{units_csv}: columns missing: {', '.join(missing)}")
    for r in rows:
        if r.get("status") == "done" and (only is None or r["challenge"] in only):
            table[r["arm"]][r["challenge"]].append(r)
    return table


def value(rows, outcome):
    nums, dens, scale = OUTCOMES[outcome]
    top = sum(_num(r[c]) for r in rows for c in nums)
    if dens is None:
        return scale * top / len(rows) if rows else None
    bottom = sum((-1 if c.startswith("-") else 1) * _num(r[c.lstrip("-")]) for r in rows for c in dens)
    return scale * top / bottom if bottom > 0 else None


def contrast(table, arm, base, outcome):
    diffs = []
    for chal in sorted(set(table[arm]) & set(table[base])):
        a, b = value(table[arm][chal], outcome), value(table[base][chal], outcome)
        if a is not None and b is not None:
            diffs.append(a - b)
    if not diffs:
        return None
    n = len(diffs)
    rng = random.Random(BOOT_SEED)
    boots = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(BOOT_DRAWS))
    pos, neg = sum(d > 1e-12 for d in diffs), sum(d < -1e-12 for d in diffs)
    return {"n": n, "mean": sum(diffs) / n, "lo": boots[int(0.025 * BOOT_DRAWS)],
            "hi": boots[int(0.975 * BOOT_DRAWS) - 1], "pos": pos, "neg": neg,
            "sign_p": binom_two_sided(min(pos, neg), pos + neg) if pos + neg else 1.0}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", required=True)
    ap.add_argument("--dest")
    ap.add_argument("--base", nargs="+", default=["retry"])
    ap.add_argument("--only-challenges", help="a list file; only these challenges are used")
    ap.add_argument("--suffix", default="", help="added to the output file names and the title")
    a = ap.parse_args(argv)
    only = None
    if a.only_challenges:
        only = {line.split("#", 1)[0].strip() for line in Path(a.only_challenges).read_text().splitlines()}
        only.discard("")
    table = load(a.units, only)
    dest = Path(a.dest) if a.dest else Path(a.units).parent
    dest.mkdir(parents=True, exist_ok=True)
    arms = sorted(table)
    pairs = [(arm, base) for base in a.base if base in table for arm in arms
             if arm != base and not arm.startswith("single")]
    pairs += [(arm, base) for arm, base in ACROSS if arm in table and base in table and (arm, base) not in pairs]
    title = "# How the model calls were spent" + (f" ({a.suffix})" if a.suffix else "")
    lines = [title, "", f"From {Path(a.units).name}"
             + (f", only the {len(only)} challenges of {Path(a.only_challenges).name}" if only is not None else "")
             + ". Per arm: the value over all its finished units. Contrasts: mean over challenges of the "
             f"difference, 95% bootstrap interval over challenges ({BOOT_DRAWS} draws, seed {BOOT_SEED}), "
             "challenges higher / lower, exact two-sided sign test. Definitions: experiments/process.py.", ""]
    lines += ["## Per arm", "", "| arm | challenges | units | " + " | ".join(OUTCOMES) + " |",
              "|---|---|---|" + "---|" * len(OUTCOMES)]
    for arm in arms:
        rows = [r for c in table[arm].values() for r in c]
        cells = [value(rows, o) for o in OUTCOMES]
        lines.append(f"| {arm} | {len(table[arm])} | {len(rows)} | "
                     + " | ".join("-" if v is None else f"{v:.1f}" for v in cells) + " |")
    out_rows = []
    for outcome in OUTCOMES:
        lines += ["", f"## Contrasts: {outcome}", "",
                  "| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |",
                  "|---|---|---|---|---|---|"]
        for arm, base in pairs:
            c = contrast(table, arm, base, outcome)
            if c is None:
                continue
            lines.append(f"| {arm} - {base} | {c['n']} | {c['mean']:+.2f} | [{c['lo']:+.2f}, {c['hi']:+.2f}] | "
                         f"{c['pos']} / {c['neg']} | {c['sign_p']:.3f} |")
            out_rows.append({"outcome": outcome, "contrast": f"{arm} - {base}", **c})
    name = "process" + (f".{a.suffix}" if a.suffix else "")
    (dest / f"{name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(dest / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["outcome", "contrast", "n", "mean", "lo", "hi", "pos", "neg", "sign_p"])
        w.writeheader()
        w.writerows(out_rows)
    print(f"wrote {dest / (name + '.md')} ({len(out_rows)} contrasts over {len(arms)} arms)")


if __name__ == "__main__":
    main()
