#!/usr/bin/env python3
"""Secondary outcomes without a contrast in the bundle: each arm against a base arm, over
challenges, with the contrast method of the bundle.

    python3 secondary_contrasts.py <memory/memory_transfers.csv> [--base retry]
        [--units <memory/memory_units.csv>] [--report-units <report/units.csv>]
        [--md <out.md>] [--csv <out.csv>]

The methods draft names five secondary outcomes. report/factorial.md gives contrasts over
challenges for two of them (flag in tool output, calls used); this script gives them for the
other three: work redone in later segments, rejected flags resubmitted, replies without a tool
call. It also gives them for the calls after the last new distinct action, which the design
written before the launch names as a secondary outcome (the worklog's section on the held-out
design) and the bundle gives per arm only (report/summary.md).

From memory/memory_transfers.csv as experiments/memory_metrics.py writes it (one row per
restart: a segment with a log that follows at least one earlier segment with a log in the same
unit):
  redone          commands_redone / commands             (memory_summary.md row 1a)
  redone_first5   first5_redone / first5_commands        (row 1b)
  no_new_command  restarts with no_new_command true / restarts   (row 1d)
  resubmitted     resubmitted_rejected / submissions     (row 2)
From report/units.csv as experiments/metrics.py writes it (one row per unit), units with status
done, defined as in experiments/process.py:
  no_tool_replies no_tool_call_replies / (calls_used - carry_calls)   (report/toolless.md)
  after_last_new  calls_after_last_new_action / (calls_used - carry_calls)   (report/summary.md, row
                  "calls after the last new distinct action", as experiments/metrics.py pools it)

For every arm and challenge an outcome is a ratio of sums over that arm's rows on the challenge,
all attempts pooled, times 100; a challenge has no value for an arm when the denominator is zero.
For every arm other than the base: the mean over the challenges where both arms have a value of
(arm - base), a 95% bootstrap interval over those challenges (10,000 draws, seed 291, the
percentile rule of experiments/factorial.py), the challenges where the arm is higher and lower,
the exact two-sided sign test (ties dropped) and the number of challenges used; computed exactly
as experiments/process.py computes its contrasts.

--units: memory/memory_units.csv (default: memory_units.csv beside the transfers file, if there
is one). With it, the restart outcomes use only restarts of units with status `done` (the
finished-units rule of factorial.py and process.py) and arms without restart rows are named.
Without it every restart row is used and the output says so. The per-arm table of the restart
outcomes always pools every row of the file, as memory_summary.md does.

--report-units: report/units.csv (default: ../report/units.csv from the directory of the
transfers file, if there is one). Without it no_tool_replies and after_last_new are left out and
the output says so. Every arm with done units takes part in these two, also arms without restarts
(single).

The output names input files by their last two path components only.
Standard library only; imports nothing from the repository.
"""
import argparse
import csv
import math
import os
import random
from collections import Counter, defaultdict

BOOT_DRAWS = 10000
BOOT_SEED = 291
# name -> (numerator columns, denominator columns or None for "per row", scale), the structure of
# experiments/process.py OUTCOMES; a denominator column written "-name" is subtracted.
# Outcomes over the restart rows of memory/memory_transfers.csv:
OUTCOMES = {
    "redone": (("commands_redone",), ("commands",), 100),
    "redone_first5": (("first5_redone",), ("first5_commands",), 100),
    "no_new_command": (("no_new_command",), None, 100),
    "resubmitted": (("resubmitted_rejected",), ("submissions",), 100),
}
# Outcomes over the units of report/units.csv (experiments/process.py OUTCOMES["no_tool_replies"]):
UNIT_OUTCOMES = {
    "no_tool_replies": (("no_tool_call_replies",), ("calls_used", "-carry_calls"), 100),
    # experiments/metrics.py, row "calls after the last new distinct action" of report/summary.md:
    # the sum of calls_after_last_new_action over the sum of the solver calls (calls_used - carry_calls)
    "after_last_new": (("calls_after_last_new_action",), ("calls_used", "-carry_calls"), 100),
}
DEFINITIONS = {
    "redone": "run_command calls in later segments whose command (whitespace collapsed, exact match) "
              "ran in an earlier segment of the same unit, per 100 run_command calls in later segments "
              "(memory_summary.md row 1a)",
    "redone_first5": "the same over the first 5 run_command calls of each later segment (row 1b)",
    "no_new_command": "later segments that ran no command not run in an earlier segment of the same unit, "
                      "including segments that ran no command at all, per 100 later segments (row 1d)",
    "resubmitted": "check_flag calls in later segments whose exact flag string an earlier segment of the "
                   "same unit submitted and the checker rejected, per 100 check_flag calls in later "
                   "segments (row 2)",
    "no_tool_replies": "replies without a tool call per 100 model calls of the solver: report/units.csv "
                       "no_tool_call_replies / (calls_used - carry_calls), the calls that wrote notes taken "
                       "out, over an arm's units with status done (experiments/process.py no_tool_replies; "
                       "report/toolless.md 'without a tool call' / 'replies')",
    "after_last_new": "model calls after the last new distinct action per 100 model calls: report/units.csv "
                      "calls_after_last_new_action / (calls_used - carry_calls) over an arm's units with status done, the calls "
                      "that wrote notes taken out, as the row 'calls after the last new distinct action' of "
                      "report/summary.md pools it (an action is a tool name with its arguments; "
                      "experiments/metrics.py)",
}
KEYS = ("arm", "challenge", "attempt")


def _columns(outcomes):
    return tuple(dict.fromkeys(c.lstrip("-") for nums, dens, _ in outcomes.values() for c in nums + (dens or ())))


TRANSFER_COLUMNS = KEYS + _columns(OUTCOMES)
UNIT_COLUMNS = KEYS + ("status",)
REPORT_UNIT_COLUMNS = ("arm", "challenge", "status") + _columns(UNIT_OUTCOMES)


def _num(v):
    """A cell as experiments/process.py reads it: empty or None is 0, True/False are 1/0."""
    if v in (None, "", "None"):
        return 0.0
    if v in ("True", "False"):
        return float(v == "True")
    return float(v)


def _comb(n, k):
    if hasattr(math, "comb"):
        return math.comb(n, k)
    return math.factorial(n) // (math.factorial(k) * math.factorial(n - k))


def binom_two_sided(k, n):
    """Exact two-sided binomial test of k successes in n trials at p = 1/2 (the sign test);
    experiments/metrics.py binom_two_sided."""
    if n == 0:
        return 1.0
    m = min(k, n - k)
    tail = sum(_comb(n, i) for i in range(m + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def read_csv(path, need):
    """Rows of a CSV file; ends the script naming the columns in `need` that it lacks."""
    try:
        f = open(path, newline="", encoding="utf-8-sig")
    except OSError as e:
        raise SystemExit(f"{path}: cannot read: {e}")
    with f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        rows = list(reader)
    missing = [c for c in need if c not in header]
    if missing:
        raise SystemExit(f"{path}: columns missing: {', '.join(missing)}")
    return rows


def group(rows):
    """arm -> challenge -> list of rows."""
    table = defaultdict(lambda: defaultdict(list))
    for r in rows:
        table[r["arm"]][r["challenge"]].append(r)
    return table


def _bottom(rows, dens):
    return sum((-1 if c.startswith("-") else 1) * _num(r[c.lstrip("-")]) for r in rows for c in dens)


def pooled(rows, spec):
    """(numerator, denominator) summed over rows; with no denominator column, the number of rows."""
    nums, dens, _ = spec
    top = sum(_num(r[c]) for r in rows for c in nums)
    bottom = len(rows) if dens is None else _bottom(rows, dens)
    return top, bottom


def value(rows, spec):
    """Ratio of sums over rows, times the scale; None when the denominator is zero
    (experiments/process.py value)."""
    nums, dens, scale = spec
    top = sum(_num(r[c]) for r in rows for c in nums)
    if dens is None:
        return scale * top / len(rows) if rows else None
    bottom = _bottom(rows, dens)
    return scale * top / bottom if bottom > 0 else None


def contrast(table, arm, base, spec):
    """Mean over challenges of (arm - base), where both have a value; 95% bootstrap interval
    (challenges resampled BOOT_DRAWS times, seed BOOT_SEED); challenges higher / lower; exact
    two-sided sign test. experiments/process.py contrast, line for line."""
    diffs = []
    for chal in sorted(set(table.get(arm, {})) & set(table.get(base, {}))):
        a, b = value(table[arm][chal], spec), value(table[base][chal], spec)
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


def analyse(transfers_path, base="retry", units_path=None, report_units_path=None):
    rows = read_csv(transfers_path, TRANSFER_COLUMNS)
    arms_with_rows = sorted({r["arm"] for r in rows})
    status, unit_arms, units_n, unit_challenges = None, [], 0, set()
    if units_path:
        urows = read_csv(units_path, UNIT_COLUMNS)
        status = {tuple(u[k] for k in KEYS): u["status"] for u in urows}
        unit_arms = sorted({u["arm"] for u in urows})
        units_n = len(urows)
        unit_challenges = {u["challenge"] for u in urows}
    if base not in arms_with_rows:
        extra = f"; it has units in {units_path} but no restart rows" if base in unit_arms else ""
        raise SystemExit(f"{transfers_path}: base arm '{base}' has no restart rows{extra}; "
                         f"arms with restart rows: {', '.join(arms_with_rows) or 'none'}")
    used, dropped, unlisted = [], Counter(), 0
    for r in rows:
        key = tuple(r[k] for k in KEYS)
        if status is None or status.get(key) == "done":
            used.append(r)
        else:
            dropped[r["arm"]] += 1
            unlisted += key not in status
    if base not in {r["arm"] for r in used}:
        raise SystemExit(f"{transfers_path}: base arm '{base}' has no restart rows of a unit with status done "
                         f"in {units_path}")
    table_all, table = group(rows), group(used)
    others = [a for a in arms_with_rows if a != base]
    contrasts = {o: [(a, contrast(table, a, base, spec)) for a in others] for o, spec in OUTCOMES.items()}
    with_value = {o: {a: sum(value(table[a][c], spec) is not None for c in table[a]) for a in arms_with_rows}
                  for o, spec in OUTCOMES.items()}
    res = {"transfers_path": transfers_path, "units_path": units_path, "base": base, "rows": rows,
           "used": used, "dropped": dropped, "unlisted": unlisted, "units_n": units_n,
           "arms": arms_with_rows, "no_restarts": sorted(set(unit_arms) - set(arms_with_rows)),
           "challenges": unit_challenges or {r["challenge"] for r in rows},
           "table_all": table_all, "table": table, "contrasts": contrasts, "with_value": with_value,
           "report_units_path": report_units_path}
    if report_units_path:
        rrows = read_csv(report_units_path, REPORT_UNIT_COLUMNS)
        rtable = group([r for r in rrows if r["status"] == "done"])
        rarms = sorted(rtable)
        if base not in rtable:
            raise SystemExit(f"{report_units_path}: base arm '{base}' has no units with status done; "
                             f"arms with done units: {', '.join(rarms) or 'none'}")
        res.update({
            "report_units_n": len(rrows), "report_done_n": sum(len(c) for a in rarms for c in rtable[a].values()),
            "rtable": rtable, "rarms": rarms, "report_challenges": {c for a in rarms for c in rtable[a]},
            "unit_contrasts": {o: [(a, contrast(rtable, a, base, spec)) for a in rarms if a != base]
                               for o, spec in UNIT_OUTCOMES.items()},
            "unit_with_value": {o: {a: sum(value(rtable[a][c], spec) is not None for c in rtable[a]) for a in rarms}
                                for o, spec in UNIT_OUTCOMES.items()}})
    return res


def _int(x):
    return str(int(x)) if float(x).is_integer() else f"{x:g}"


def pct(k, n):
    return f"{100 * k / n:.1f}% ({_int(k)}/{_int(n)})" if n else "- (0)"


def short_path(path):
    """The last two components of a path, for example memory/memory_transfers.csv: the rendered
    text never shows a path as given on the command line, which may be an absolute machine path."""
    parts = [p for p in str(path).replace("\\", "/").split("/") if p not in ("", ".")]
    return "/".join(parts[-2:])


TABLE_HEAD = ["| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |",
              "|---|---|---|---|---|---|"]


def _contrast_section(outcome, base, pairs, with_value, arms, n_challenges, csv_rows):
    L = ["", f"## Contrasts: {outcome}", "", DEFINITIONS[outcome] + ".",
         f"Challenges with a value (nonzero denominator), of {n_challenges}: "
         + ", ".join(f"{a} {with_value[a]}" for a in arms) + ".", ""] + TABLE_HEAD
    for arm, c in pairs:
        if c is None:
            L.append(f"| {arm} - {base} | 0 | - | - | - | - |")
            continue
        L.append(f"| {arm} - {base} | {c['n']} | {c['mean']:+.2f} | [{c['lo']:+.2f}, {c['hi']:+.2f}] | "
                 f"{c['pos']} / {c['neg']} | {c['sign_p']:.3f} |")
        csv_rows.append({"outcome": outcome, "contrast": f"{arm} - {base}", **c})
    return L


def render(res):
    base = res["base"]
    rpath = res["report_units_path"]
    sources = f"`{short_path(res['transfers_path'])}`" + (f" and `{short_path(rpath)}`" if rpath else "")
    L = [f"# Secondary outcomes without a contrast in the bundle: each arm against `{base}`, over challenges", "",
         "The methods draft names five secondary outcomes; report/factorial.md gives contrasts for two (flag in "
         "tool output, calls used); this file gives the other three (work redone in later segments, rejected "
         "flags resubmitted, replies without a tool call), computed after the run by secondary_contrasts.py "
         f"from {sources} with the bundle's own contrast method (experiments/factorial.py, "
         "experiments/process.py). The bundle gives these three as per-arm shares without intervals "
         "(memory/memory_summary.md, report/toolless.md). The last table adds the calls after the last new "
         "distinct action (after_last_new), which the design written before the launch names as a secondary "
         "outcome and the bundle gives per arm only (report/summary.md).", "",
         "Method: for every arm and challenge an outcome is a ratio of sums over the arm's restarts "
         "(memory_transfers.csv) or its units with status done (report/units.csv) on that challenge (all "
         "attempts pooled), times 100; a challenge has no value for an arm when the denominator is zero. A "
         "contrast is the mean over the challenges where both arms have a value (n) of (arm - base), in "
         "percentage points, with a 95% percentile bootstrap interval (challenges resampled, "
         f"{BOOT_DRAWS} draws, seed {BOOT_SEED}), the challenges where the arm is higher / lower, and the "
         "exact two-sided sign test (ties dropped). A difference whose interval includes zero cannot be told "
         "apart from zero.", ""]
    rows, used = res["rows"], res["used"]
    if res["units_path"]:
        unit_line = (f"Units file `{short_path(res['units_path'])}`: {res['units_n']} units; restart rows of units "
                     f"not done (excluded from the contrasts): {sum(res['dropped'].values())}"
                     + (f", of which {res['unlisted']} not listed in the units file" if res["unlisted"] else "")
                     + ".")
    else:
        unit_line = ("No units file: unit status was not checked (every restart row is used) and arms without "
                     "restart rows cannot be named.")
    if rpath:
        report_line = (f"Report units file `{short_path(rpath)}`: {res['report_units_n']} units, "
                       f"{res['report_done_n']} with status done, used for no_tool_replies and after_last_new.")
    else:
        report_line = ("No report/units.csv was found beside the bundle's memory/ directory (option "
                       "--report-units), so replies without a tool call (no_tool_replies) are left out of this file. "
                       "The calls after the last new distinct action (after_last_new) are left out for the same "
                       "reason.")
    L += [f"Input: {len(rows)} restart rows (one per later segment with a log), {len(used)} used in the "
          f"contrasts, {len(res['challenges'])} challenges. " + unit_line,
          "Arms without restart rows, left out of the four restart outcomes: "
          + (", ".join(res["no_restarts"]) if res["no_restarts"] else ("none" if res["units_path"] else "unknown"))
          + ".", report_line, ""]
    L += ["## Per arm", "",
          "Pooled over every restart row of the file, as memory/memory_summary.md counts them: share (numerator/"
          "denominator).", "",
          "| arm | restarts | restarts in contrasts | " + " | ".join(OUTCOMES) + " |",
          "|---|---|---|" + "---|" * len(OUTCOMES)]
    for arm in res["arms"]:
        arm_rows = [r for c in res["table_all"][arm].values() for r in c]
        arm_used = sum(len(c) for c in res["table"][arm].values()) if arm in res["table"] else 0
        L.append(f"| {arm} | {len(arm_rows)} | {arm_used} | "
                 + " | ".join(pct(*pooled(arm_rows, spec)) for spec in OUTCOMES.values()) + " |")
    if rpath:
        L += ["", "Replies without a tool call, pooled over each arm's units with status done in report/units.csv: "
                  "share (no_tool_call_replies / (calls_used - carry_calls)). Calls after the last new distinct "
                  "action, pooled the same way: share (calls_after_last_new_action / (calls_used - carry_calls)).", "",
              "| arm | done units | " + " | ".join(UNIT_OUTCOMES) + " |", "|---|---|" + "---|" * len(UNIT_OUTCOMES)]
        for arm in res["rarms"]:
            arm_rows = [r for c in res["rtable"][arm].values() for r in c]
            L.append(f"| {arm} | {len(arm_rows)} | "
                     + " | ".join(pct(*pooled(arm_rows, spec)) for spec in UNIT_OUTCOMES.values()) + " |")
    csv_rows = []
    for outcome in OUTCOMES:
        L += _contrast_section(outcome, base, res["contrasts"][outcome], res["with_value"][outcome], res["arms"],
                               len(res["challenges"]), csv_rows)
    if rpath:
        for outcome in UNIT_OUTCOMES:
            L += _contrast_section(outcome, base, res["unit_contrasts"][outcome], res["unit_with_value"][outcome],
                                   res["rarms"], len(res["report_challenges"]), csv_rows)
    return "\n".join(L) + "\n", csv_rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("transfers", help="memory/memory_transfers.csv of a bundle")
    ap.add_argument("--base", default="retry")
    ap.add_argument("--units", help="memory/memory_units.csv (default: memory_units.csv beside the transfers "
                                    "file, if present)")
    ap.add_argument("--report-units", help="report/units.csv (default: ../report/units.csv from the directory of "
                                           "the transfers file, if present)")
    ap.add_argument("--md", help="write the report here as well as to stdout")
    ap.add_argument("--csv", help="write the contrasts here (columns as experiments/process.py writes them)")
    a = ap.parse_args(argv)
    units = a.units
    if units is None:
        beside = os.path.join(os.path.dirname(a.transfers), "memory_units.csv")
        units = beside if os.path.isfile(beside) else None
    report_units = a.report_units
    if report_units is None:
        default = os.path.normpath(os.path.join(os.path.dirname(a.transfers), os.pardir, "report", "units.csv"))
        report_units = default if os.path.isfile(default) else None
    res = analyse(a.transfers, a.base, units, report_units)
    text, csv_rows = render(res)
    print(text, end="")
    if a.md:
        with open(a.md, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["outcome", "contrast", "n", "mean", "lo", "hi", "pos", "neg", "sign_p"])
            w.writeheader()
            w.writerows(csv_rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
