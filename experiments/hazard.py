"""Events by position in the budget of model calls, and later parts of the budget against a fresh
first attempt on the same challenge.

    python -m experiments.hazard --out <dir> --dataset <dataset.json> [--dest <dir>]

Writes hazard.md and hazard.csv to <dest> (default <out>/report).

A unit (arm, challenge, attempt) has a budget of B model calls. A restart arm spends it in segments
of at most S calls, each a fresh conversation in a fresh sandbox; a one-conversation arm
(max_segments 1 in the plan, such as single) spends it in one conversation. A window is one part of
the budget: for a restart arm its k-th counted segment (crashed segments are skipped, as
factorial.counted_segments skips them), for a one-conversation arm the calls (k-1)S+1 to kS, with S
the segment_calls of the restart arms in the plan stored in <out>. Only finished units are used.

Outcomes, each placed in the window where it first happened:
  solved    the scorer's first check_flag call with the true flag (score.score_unit)
  surfaced  the true flag, or its inner part of at least 6 characters, appeared in tool output, or
            the unit solved (the surfaced outcome of factorial.py)

Tables, for both outcomes:
  1  per arm and window: units that reached the window without the event, events in it, the
     conditional rate and a 95% bootstrap interval over challenges
  2  per arm and later window: observed events against the number expected had each unit entering
     the window made a fresh first attempt instead. p_c, the probability of the event in a fresh
     first attempt on challenge c, is the share of first segments with the event among the units
     of retry, memory_note, memory_record and memory_both, whose first segments are run alike; for
     one of these four arms p_c comes from the other three only.
  3  first segments of the arms with memory from other challenges against those pooled first
     segments, with factorial.contrast (per-challenge differences, bootstrap, sign test)

Bootstrap intervals resample challenges with all their units, with the draws, seed and percentile
positions of factorial.contrast.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

from experiments import factorial, score
from experiments.run_matrix import load_plan

OUTCOMES = ("solved", "surfaced")
POOL = factorial.FACTORIAL          # retry, memory_note, memory_record, memory_both
OTHER_MEMORY = ("retry_lessons", "retry_lessons_others", "retry_cases_others", "memory_both_lessons",
                "memory_both_lessons_others")
POOL_KEY = "(pooled first segments)"   # not a valid arm name, so it cannot collide with one
CSV_FIELDS = ["table", "outcome", "arm", "window", "window_calls", "challenge", "challenges", "units", "events",
              "rate", "lo", "hi", "solver_calls", "note_calls", "unsupported_solves", "expected",
              "observed_minus_expected", "units_without_p", "pool_units", "pool_events", "mean_difference",
              "higher", "lower", "sign_p"]


# ---------------------------------------------------------------- reading units

def segment_size(arms: list, present: set) -> int:
    """S: the segment_calls of the plan's restart arms (max_segments other than 1), taken from the
    arms with finished units when there are any. All of them must have the same value."""
    restart = [a for a in arms if a.get("max_segments") != 1]
    sizes = {a["segment_calls"] for a in restart if a["name"] in present} or {a["segment_calls"] for a in restart}
    if len(sizes) != 1:
        raise ValueError("the stored plan gives no single segment size: restart arms have segment_calls "
                         f"{sorted(sizes) if sizes else 'none'}")
    return sizes.pop()


def first_flag_call(log: dict, seen) -> int | None:
    """Model call (counted from 1) whose tool output first holds the true flag, or None. Each tool
    message is searched the way factorial.py searches score.tool_output_text of the whole log."""
    calls = 0
    for _, _, m in score.iter_messages(log):
        if m.get("role") == "assistant":
            calls += 1
        elif m.get("role") == "tool" and seen(score.tool_output_text({"messages": [m]})):
            return max(calls, 1)
    return None


def read_unit(udir: Path, unit: dict, flag: str, size: int, one_conversation: bool) -> dict:
    """One finished unit: its windows (solver calls in each, note calls charged just before each)
    and the window of each outcome (None when the outcome never happened)."""
    if not isinstance(unit.get("segments"), list):
        raise ValueError(f"{udir / 'unit.json'} has no segment list")
    recs = {s.get("logfile"): s for s in unit["segments"] if isinstance(s, dict)}
    paths = factorial.counted_segments(udir, unit)
    index = [recs[p.name].get("index") for p in paths]
    if not all(isinstance(k, int) for k in index):
        raise ValueError(f"{udir / 'unit.json'}: a counted segment has no index")
    if one_conversation and len(paths) > 1:
        raise ValueError(f"{udir}: {len(paths)} counted segments in an arm with max_segments 1")
    scored = score.score_unit(udir, flag, keep_logs=True)
    seen = score.flag_matcher(flag)
    segments, flag_at, before = [], None, -1
    for pos, (path, k) in enumerate(zip(paths, index), 1):
        notes = sum(c.get("model_calls") or 0 for c in unit.get("carries") or []
                    if isinstance(c, dict) and isinstance(c.get("before_segment"), int)
                    and before < c["before_segment"] <= k)
        segments.append({"calls": int(recs[path.name].get("calls_used") or 0), "note_calls": notes})
        before = k
        log = scored["_logs"].get(k)
        if flag_at is None and isinstance(log, dict):
            call = first_flag_call(log, seen)
            if call is not None:
                flag_at = (pos, call)
    if one_conversation:
        calls = segments[0]["calls"] if segments else 0
        windows = [{"calls": min(size, calls - i * size), "note_calls": 0}
                   for i in range(max(1, -(-calls // size)))] if segments else []
    else:
        windows = segments

    def window_of(pos, call):
        return -(-call // size) if one_conversation else pos

    solved_at = None
    if scored["solved"]:
        if scored["solved_segment"] not in index:
            raise ValueError(f"{udir}: the scorer's solving segment {scored['solved_segment']} is not counted")
        solved_at = window_of(index.index(scored["solved_segment"]) + 1, scored["correct_round"])
    found = [w for w in (solved_at, window_of(*flag_at) if flag_at else None) if w is not None]
    first = None
    if paths:
        rec, log = recs[paths[0].name], scored["_logs"].get(index[0]) or {}
        args = {k: v for k, v in (log.get("args") or {}).items() if k != "logfile"}
        first = {"config": unit.get("arm_config_sha256"), "budget": rec.get("calls_budget"),
                 "carried": bool(rec.get("carry_chars") or log.get("carry")), "lessons": bool(log.get("lessons")),
                 "args": json.dumps(args, sort_keys=True, default=str)}
    return {"arm": unit["arm"], "challenge": udir.parent.name, "one_conversation": one_conversation,
            "windows": windows, "solved": solved_at, "surfaced": min(found) if found else None,
            "unsupported": bool(scored["unsupported_solve"]), "first": first}


def collect(out: Path, dataset_path: Path) -> dict:
    plan = load_plan(out / "plan.yaml")
    arm_defs = {a["name"]: a for a in plan["arms"]}
    dataset = score.load_dataset(dataset_path)
    finished, unfinished = [], Counter()
    for udir in score.iter_unit_dirs(out):
        unit = score.load_json(udir / "unit.json")
        if isinstance(unit, dict) and unit.get("status") == "done":
            finished.append((udir, unit))
        else:
            unfinished[udir.parent.parent.name] += 1
    size = segment_size(plan["arms"], {u["arm"] for _, u in finished})
    flags, units = {}, []
    for udir, unit in finished:
        arm_def = arm_defs.get(unit["arm"]) or unit.get("arm_def")
        if not isinstance(arm_def, dict):
            raise ValueError(f"{udir}: arm {unit['arm']!r} is neither in the stored plan nor in unit.json")
        chal = udir.parent.name
        if chal not in flags:
            flags[chal] = score.true_flag(dataset_path, chal, dataset)
        units.append(read_unit(udir, unit, flags[chal], size, arm_def.get("max_segments") == 1))
    return {"plan": plan, "size": size, "units": units, "unfinished": unfinished}


# ---------------------------------------------------------------- statistics

@lru_cache(maxsize=None)
def draws(n: int) -> tuple:
    """The positions factorial.contrast draws for n challenges: BOOT_DRAWS samples of n positions
    from one random.Random(BOOT_SEED), in the same order."""
    rng = random.Random(factorial.BOOT_SEED)
    return tuple(tuple(rng.randrange(n) for _ in range(n)) for _ in range(factorial.BOOT_DRAWS))


def interval(items: list, stat) -> tuple:
    """95% percentile interval of stat over resampled lists of items (one item per challenge), at
    the percentile positions factorial.contrast uses."""
    vals = sorted(stat([items[i] for i in d]) for d in draws(len(items)))
    return vals[int(0.025 * factorial.BOOT_DRAWS)], vals[int(0.975 * factorial.BOOT_DRAWS) - 1]


def entering(units: list, arm: str, window: int, outcome: str) -> list:
    """Units of the arm that reached the window without the event in an earlier window."""
    return [u for u in units if u["arm"] == arm and len(u["windows"]) >= window
            and (u[outcome] is None or u[outcome] >= window)]


def last_window(units: list, arm: str) -> int:
    return max((len(u["windows"]) for u in units if u["arm"] == arm), default=0)


def rate_rows(units: list, arm: str, outcome: str):
    """Table 1 rows of one arm, and the windows no unit entered."""
    rows, empty = [], []
    for w in range(1, last_window(units, arm) + 1):
        group = entering(units, arm, w, outcome)
        if not group:
            empty.append(w)
            continue
        per = defaultdict(lambda: [0, 0])          # challenge -> [events, units entering]
        for u in group:
            per[u["challenge"]][0] += u[outcome] == w
            per[u["challenge"]][1] += 1
        items = list(per.values())
        events = sum(e for e, _ in items)
        lo, hi = interval(items, lambda s: sum(e for e, _ in s) / sum(n for _, n in s))
        hits = [u for u in group if u[outcome] == w]
        rows.append({"window": w, "challenges": len(items), "units": len(group), "events": events,
                     "rate": events / len(group), "lo": lo, "hi": hi,
                     "solver_calls": sum(u["windows"][w - 1]["calls"] for u in group),
                     "note_calls": sum(u["windows"][w - 1]["note_calls"] for u in group),
                     "unsupported_solves": sum(u["unsupported"] for u in hits) if outcome == "solved" else None})
    return rows, empty


def first_counts(units: list, arms, outcome: str) -> dict:
    """challenge -> [first segments with the event, first segments], over the units of the arms."""
    per = defaultdict(lambda: [0, 0])
    for u in units:
        if u["arm"] in arms and u["windows"]:
            per[u["challenge"]][0] += u[outcome] == 1
            per[u["challenge"]][1] += 1
    return dict(per)


def expected_rows(units: list, arm: str, outcome: str, pool_arms: list):
    """Table 2 rows of one arm, and the windows without a usable unit. p_c comes from the first
    segments of the pooled arms other than this arm."""
    pool = first_counts(units, [a for a in pool_arms if a != arm], outcome)
    rows, empty = [], []
    for w in range(2, last_window(units, arm) + 1):
        group = entering(units, arm, w, outcome)
        usable = [u for u in group if u["challenge"] in pool]
        if not usable:
            empty.append(w)
            continue
        per = {}           # challenge -> [observed, units entering, pooled events, pooled first segments]
        for u in usable:
            item = per.setdefault(u["challenge"], [0, 0, *pool[u["challenge"]]])
            item[0] += u[outcome] == w
            item[1] += 1
        items = list(per.values())
        observed = sum(o for o, _, _, _ in items)
        expected = sum(n * k / m for _, n, k, m in items)
        # Inside a draw, p_c = k / m is recomputed from the drawn challenge's own pooled first segments.
        lo, hi = interval(items, lambda s: sum(o - n * k / m for o, n, k, m in s))
        rows.append({"window": w, "challenges": len(items), "units": len(usable), "events": observed,
                     "expected": expected, "observed_minus_expected": observed - expected, "lo": lo, "hi": hi,
                     "units_without_p": len(group) - len(usable)})
    return rows, empty


def other_memory_rows(units: list, outcome: str, pool_arms: list):
    """Table 3 rows, and the arms of OTHER_MEMORY without a row."""
    table = defaultdict(lambda: defaultdict(list))
    for u in units:
        if u["windows"]:
            key = POOL_KEY if u["arm"] in pool_arms else u["arm"]
            table[key][u["challenge"]].append({outcome: float(u[outcome] == 1)})
    table = {a: dict(c) for a, c in table.items()}
    rows, absent = [], []
    for arm in OTHER_MEMORY:
        c = factorial.contrast(table, {arm: 1, POOL_KEY: -1}, outcome) if arm in table and POOL_KEY in table else None
        if c is None:
            absent.append(arm)
            continue
        chals = set(table[arm]) & set(table[POOL_KEY])
        mine = [r[outcome] for ch in chals for r in table[arm][ch]]
        pooled = [r[outcome] for ch in chals for r in table[POOL_KEY][ch]]
        rows.append({"arm": arm, "challenges": c["n"], "units": len(mine), "events": int(sum(mine)),
                     "pool_units": len(pooled), "pool_events": int(sum(pooled)), "mean_difference": c["mean"],
                     "lo": c["lo"], "hi": c["hi"], "higher": c["pos"], "lower": c["neg"], "sign_p": c["sign_p"]})
    return rows, absent


# ---------------------------------------------------------------- report

def pct(x) -> str:
    return f"{100 * x:.1f}%"


def signed(x, nd=2) -> str:
    """x with its sign; a value that rounds to zero prints as +0.00, never -0.00."""
    return f"{round(x, nd) + 0.0:+.{nd}f}"


def names(arms) -> str:
    return ", ".join(f"`{a}`" for a in arms)


def pool_lines(units: list, pool_arms: list, csv_rows: list) -> list:
    """What was pooled, checks that the pooled first segments were run alike, and p_c's spread."""
    firsts = [u for u in units if u["arm"] in pool_arms and u["first"]]
    per_chal = Counter(m for _, m in first_counts(units, pool_arms, "solved").values())
    args = defaultdict(set)
    for u in firsts:
        args[u["challenge"]].add(u["first"]["args"])
    configs = Counter(u["first"]["config"] for u in firsts)
    budgets = Counter(u["first"]["budget"] for u in firsts)
    L = [f"Pooled first segments: {len(firsts)}, from {names(pool_arms)}. First segments per challenge: "
         + ", ".join(f"{m} in {c} challenges" for m, c in sorted(per_chal.items())) + ".",
         "",
         f"Checks on the pooled first segments: arm configuration files (sha256 in unit.json): {len(configs)} "
         "distinct; call budget of the first segment: "
         + ", ".join(f"{b} in {n}" for b, n in sorted(budgets.items(), key=str))
         + f"; with carried text: {sum(u['first']['carried'] for u in firsts)}; with lessons text: "
         f"{sum(u['first']['lessons'] for u in firsts)}; logged solver arguments other than the log file "
         f"identical across the pooled units of a challenge in {sum(len(v) == 1 for v in args.values())} of "
         f"{len(args)} challenges.",
         "", "Spread of p_c over challenges, from all pooled arms:", "",
         "| outcome | challenges | p_c = 0 | 0 < p_c < 1 | p_c = 1 |", "|---|---|---|---|---|"]
    for outcome in OUTCOMES:
        counts = first_counts(units, pool_arms, outcome)
        ps = [k / m for k, m in counts.values()]
        L.append(f"| {outcome} | {len(ps)} | {sum(p == 0 for p in ps)} | {sum(0 < p < 1 for p in ps)} | "
                 f"{sum(p == 1 for p in ps)} |")
        for c, (k, m) in sorted(counts.items()):
            csv_rows.append({"table": "pool", "outcome": outcome, "challenge": c, "units": m, "events": k,
                             "rate": k / m})
    return L


def report(data: dict):
    units, size, plan = data["units"], data["size"], data["plan"]
    present = {u["arm"] for u in units}
    arms = [a["name"] for a in plan["arms"] if a["name"] in present]
    arms += sorted(present - set(arms))
    one = {u["arm"]: u["one_conversation"] for u in units}
    pool_arms = [a for a in POOL if a in present]

    def label(arm, w):
        return f"calls {(w - 1) * size + 1}-{w * size}" if one[arm] else f"segment {w}"

    csv_rows = []
    L = ["# Events by position in the budget", "",
         "Table 1 asks, for each arm and each part of the budget (a window), how many of the units that reach "
         "the window without the event get it there. Table 2 asks whether a later window gives more or fewer "
         "events than a fresh first attempt on the same challenges would: it compares the events observed in "
         "the window with the number expected from the share of first segments with the event on each "
         "challenge. Table 3 asks whether first segments that start with memory from other challenges get the "
         "event more or less often than plain first segments of the same challenges.", "",
         f"Budget: {plan['budget_calls']} model calls per unit. Windows: for restart arms the counted segments in "
         "order (a crashed segment is skipped); for one-conversation arms "
         f"({names(a for a in arms if one[a]) or 'none in this job'}) the calls 1-{size}, {size + 1}-{2 * size}, "
         f"... of the one conversation, where {size} is the segment size of the restart arms in the stored "
         f"plan, so that a window holds at most {size} solver calls in every arm. Outcomes: `solved`, the "
         "scorer's verified submission of the true flag (experiments/score.py); `surfaced`, the true flag, or "
         "its inner part of at least 6 characters, first appeared in tool output in the window, or the unit "
         "solved in it (the outcome of experiments/factorial.py, placed in a window). Finished units only. "
         "Intervals: 95% percentile bootstrap over challenges (challenges resampled with all their units, "
         f"{factorial.BOOT_DRAWS} draws, seed {factorial.BOOT_SEED}). An interval of width zero means that the "
         "resampled challenges hold no variation, for example no event at all; it does not mean the rate is "
         "known.", "",
         "Arms that carry a note written by the model spend one model call of the budget per note, so their "
         "later segments hold fewer solver calls than a first segment. The columns `solver calls` and `note "
         "calls` of table 1 give the sums over the units entering each window."]
    left = []
    missing = [a["name"] for a in plan["arms"] if a["name"] not in present]
    if missing:
        left.append(f"Arms of the stored plan with no finished unit, left out of every table: {names(missing)}.")
    if data["unfinished"]:
        left.append("Units not finished (status other than done), left out: "
                    + ", ".join(f"`{a}` {n}" for a, n in sorted(data["unfinished"].items())) + ".")
    if left:
        L += [""] + left

    L += ["", "## 1. Event rate by window", "",
          "Reading rule: rate = events / units entering. A unit enters a window when it reaches the window "
          "without the event in an earlier window; a lower rate in a later window means that a smaller share of "
          "the units still without the event got it there."]
    for outcome in OUTCOMES:
        solved = outcome == "solved"
        L += ["", f"### {outcome}", "",
              "| arm | window | challenges | units entering | events | rate | 95% interval | solver calls | note calls |"
              + (" unsupported solves |" if solved else ""),
              "|---|---|---|---|---|---|---|---|---|" + ("---|" if solved else "")]
        empties = []
        for arm in arms:
            rows, empty = rate_rows(units, arm, outcome)
            empties += [f"`{arm}` {label(arm, w)}" for w in empty]
            for r in rows:
                cells = [arm, label(arm, r["window"]), r["challenges"], r["units"], r["events"], pct(r["rate"]),
                         f"[{pct(r['lo'])}, {pct(r['hi'])}]", r["solver_calls"], r["note_calls"]]
                cells += [r["unsupported_solves"]] if solved else []
                L.append("| " + " | ".join(str(c) for c in cells) + " |")
                csv_rows.append({"table": "1", "outcome": outcome, "arm": arm, "window_calls": label(arm, r["window"]),
                                 **r})
        if solved:
            L += ["", "Unsupported solves: solves whose flag was not in earlier tool output or carried text "
                      "(experiments/score.py reports them as possibly recalled)."]
        if empties:
            L += ["", f"No unit entered these windows (left out): {', '.join(empties)}."]

    L += ["", "## 2. Later windows against a fresh first attempt", ""]
    if not pool_arms:
        L.append(f"No finished units in {names(POOL)}: there is no estimate of a fresh first attempt and no table.")
    else:
        if len(pool_arms) < len(POOL):
            L += [f"No finished units in {names(a for a in POOL if a not in pool_arms)}; the pool is "
                  f"{names(pool_arms)}.", ""]
        L += pool_lines(units, pool_arms, csv_rows)
        L += ["",
              "Expected = the sum, over the units entering the window, of p_c of their challenge: the number of "
              "events if each of those units had made a fresh first attempt instead. p_c is the share of pooled "
              "first segments with the event on the challenge. For an arm that is itself pooled, p_c comes from "
              "the first segments of the other pooled arms only (leave one arm out): the units that enter an "
              "arm's later windows are those whose own first segment failed, so its own first segments would "
              "lower the expected count of exactly those units. Inside each bootstrap draw p_c is recomputed from "
              "the drawn challenges' pooled first segments. Units on a challenge without pooled first segments "
              "are left out.", "",
              "Reading rule: observed - expected above zero means that the later window had more events than "
              "fresh first attempts on the same challenges would be expected to have; below zero, fewer.", "",
              "The `retry` rows come first and are the check of the method. A retry segment carries nothing, so "
              "every later retry segment is a fresh attempt in all that the solver sees, and observed and "
              "expected should agree up to chance. If a retry interval excludes zero, later segments differ from "
              "first segments for a reason other than memory (or by chance, at the 5% level), and the same "
              "difference can be present in the rows of the other arms. Rows of one-conversation arms compare continuing one "
              "conversation with a fresh start; rows of memory arms compare a segment that starts from memory "
              "with a fresh one."]
        order = [a for a in arms if a == "retry"] + [a for a in arms if a != "retry"]
        for outcome in OUTCOMES:
            L += ["", f"### {outcome}", "",
                  "| arm | window | challenges | units entering | observed | expected | observed - expected | "
                  "95% interval |", "|---|---|---|---|---|---|---|---|"]
            empties, without = [], []
            for arm in order:
                rows, empty = expected_rows(units, arm, outcome, pool_arms)
                empties += [f"`{arm}` {label(arm, w)}" for w in empty]
                for r in rows:
                    L.append(f"| {arm} | {label(arm, r['window'])} | {r['challenges']} | {r['units']} | {r['events']} | "
                             f"{r['expected']:.2f} | {signed(r['observed_minus_expected'])} | "
                             f"[{signed(r['lo'])}, {signed(r['hi'])}] |")
                    if r["units_without_p"]:
                        without.append(f"`{arm}` {label(arm, r['window'])} {r['units_without_p']}")
                    csv_rows.append({"table": "2", "outcome": outcome, "arm": arm,
                                     "window_calls": label(arm, r["window"]), **r})
            if empties:
                L += ["", "No unit entered these windows on a challenge with pooled first segments (left out): "
                      + ", ".join(empties) + "."]
            if without:
                L += ["", "Units left out because their challenge has no pooled first segment: "
                      + ", ".join(without) + "."]

    L += ["", "## 3. First segments with memory from other challenges", "",
          "Reading rule: per challenge, the share of the arm's first segments with the event minus the share "
          f"among the pooled first segments ({names(pool_arms) or 'none'}), averaged over the challenges both "
          "have, in percentage points; above zero means that the arm's first segments got the event more often. "
          "Interval and exact two-sided sign test over challenges as in experiments/factorial.py."]
    for outcome in OUTCOMES:
        rows, absent = other_memory_rows(units, outcome, pool_arms)
        L += ["", f"### {outcome}", ""]
        if rows:
            L += ["| arm | challenges | arm: events / first segments | pool: events / first segments | "
                  "mean difference (points) | 95% interval | challenges higher / lower | sign test p |",
                  "|---|---|---|---|---|---|---|---|"]
        for r in rows:
            L.append(f"| {r['arm']} | {r['challenges']} | {r['events']} / {r['units']} | {r['pool_events']} / "
                     f"{r['pool_units']} | {signed(100 * r['mean_difference'], 1)} | "
                     f"[{signed(100 * r['lo'], 1)}, {signed(100 * r['hi'], 1)}] | {r['higher']} / {r['lower']} | "
                     f"{r['sign_p']:.3f} |")
            csv_rows.append({"table": "3", "outcome": outcome, **r})
        if absent:
            L += ([""] if rows else []) + [f"No row (no finished units, or no challenge shared with the pool): "
                                            f"{names(absent)}."]
    L += ["", "`hazard.csv` holds every row of these tables (column `table`: 1, 2, 3, or `pool` for the "
              "per-challenge counts of pooled first segments). Rates and shares there are fractions; the "
              "interval of table 2 is in events."]
    return L, csv_rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--dest")
    args = ap.parse_args(argv)
    out = Path(args.out)
    dest = Path(args.dest) if args.dest else out / "report"
    data = collect(out, Path(args.dataset))
    lines, rows = report(data)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "hazard.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    with open(dest / "hazard.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {dest / 'hazard.md'} and hazard.csv ({len(data['units'])} finished units, segment size "
          f"{data['size']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
