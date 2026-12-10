"""Metrics report for a run_matrix output directory.

Usage:
  python -m experiments.metrics --out <dir> --dataset <dataset.json> [--arms a,b,...] [--baseline single]

Writes <out>/report/: units.csv, segments.csv, per_challenge.csv, summary.md.
Every unit is rescored from its logs with experiments.score (the runner's and the
agent loop's verdicts are not used). Units without a unit.json are counted as
missing, units with status "error" as errors; neither enters a solve rate.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path

import yaml

from experiments.score import (answer_markers, content_text, iter_messages, iter_unit_dirs, load_dataset,
                               load_json, parse_arguments, score_unit, true_flag)

INVALID = ("parse_error", "unknown_tool", "error", "timeout")
OTHER_STATUS = ("blocked", "skipped_repeat")
CTX_CALLS = (1, 5, 10, 20)
BOOT_DRAWS = 10000
BOOT_SEED = 291


# ---------------------------------------------------------------- statistics

def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def mean(v):
    v = [x for x in v if _num(x)]
    return sum(v) / len(v) if v else None


def median(v):
    v = [x for x in v if _num(x)]
    return statistics.median(v) if v else None


def token_sum(values):
    """Sum of the numeric values, or None when there is none."""
    v = [x for x in values if _num(x)]
    return sum(v) if v else None


def quantile(v, q):
    v = sorted(x for x in v if _num(x))
    if not v:
        return None
    pos = (len(v) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return None, None
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, c - h), min(1.0, c + h)


def binom_two_sided(k, n):
    """Exact two-sided binomial test of k successes in n trials at p = 1/2
    (the sign test, and McNemar's exact test on the discordant pairs)."""
    if n == 0:
        return 1.0
    m = min(k, n - k)
    tail = sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def bootstrap_ci(diffs, draws=BOOT_DRAWS, seed=BOOT_SEED):
    """95% percentile interval of the mean of diffs, resampling its entries."""
    n = len(diffs)
    if n == 0:
        return None, None
    rng = random.Random(seed)
    means = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(draws))
    return quantile(means, 0.025), quantile(means, 0.975)


def fmt(x, nd=1):
    if x is None:
        return "-"
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


# ---------------------------------------------------------------- per segment

def reply_rows(log: dict) -> list:
    """(has_tool_call, completion_tokens, finish_reason) for each model call that returned a reply.
    A model_calls record with an error is a failed request and has no reply. A log without a
    model_calls list (the XML-format backend writes none) gives one row per assistant message.
    completion_tokens and finish_reason are None where the log does not record them."""
    calls = log.get("model_calls")
    if not isinstance(calls, list):
        return [(bool(m.get("tool_calls")), None, None) for _, _, m in iter_messages(log) if m.get("role") == "assistant"]
    rows = []
    for c in calls:
        if not isinstance(c, dict) or c.get("error"):
            continue
        tokens = c.get("completion_tokens")
        rows.append(((c.get("tool_calls") or 0) > 0, tokens if _num(tokens) else None, c.get("finish_reason")))
    return rows


def segment_metrics(log: dict) -> tuple[dict, list]:
    """Derived counts for one segment log, and its tool-call latencies."""
    tcl = [e for e in log.get("tool_calls_log") or [] if isinstance(e, dict)]
    st = Counter(e.get("status") for e in tcl)
    lat = [e.get("seconds") for e in tcl if _num(e.get("seconds"))]
    tool_text = {}
    call_args = {}
    n_assist = no_call_msgs = 0
    for _, _, m in iter_messages(log):
        if m.get("role") == "tool":
            tool_text[m.get("tool_call_id")] = content_text(m)
        elif m.get("role") == "assistant":
            n_assist += 1
            tcs = m.get("tool_calls") or []
            if not tcs:
                no_call_msgs += 1
            for tc in tcs:
                if isinstance(tc, dict):
                    fn = tc.get("function") or {}
                    a = parse_arguments(fn.get("arguments"))
                    call_args[tc.get("id")] = json.dumps(a, sort_keys=True) if a is not None else str(fn.get("arguments"))
    shell_nonzero = not_found = no_such = 0
    for e in tcl:
        if e.get("name") != "run_command":
            continue
        rc = e.get("returncode")
        if isinstance(rc, int) and not isinstance(rc, bool) and rc != 0 and not e.get("timed_out"):
            shell_nonzero += 1
        raw = tool_text.get(e.get("id"), "")
        a = parse_arguments(raw)
        stderr = a.get("stderr") if a and isinstance(a.get("stderr"), str) else raw
        not_found += "command not found" in stderr
        no_such += "No such file" in stderr
    rounds = log.get("rounds") if _num(log.get("rounds")) else len(log.get("model_calls") or [])
    # calls after the last new distinct action: an action is the tool name plus its
    # arguments (the whitespace-normalised command for run_command).
    base = 1 if any(e.get("round") == 0 for e in tcl) else 0
    seen = set()
    last_new = 0
    for e in tcl:
        if e.get("name") == "run_command" and isinstance(e.get("command"), str):
            key = ("run_command", " ".join(e["command"].split()))
        else:
            key = (e.get("name"), call_args.get(e.get("id"), "id:" + str(e.get("id"))))
        if key not in seen:
            seen.add(key)
            if _num(e.get("round")):
                last_new = max(last_new, int(e["round"]) + base)
    ntc = (log.get("no_tool_call") or {}).get("count") if isinstance(log.get("no_tool_call"), dict) else None
    mc = [c for c in log.get("model_calls") or [] if isinstance(c, dict)]
    pts = [c.get("prompt_tokens") for c in mc]
    out = {
        "tool_calls": len(tcl),
        **{f"st_{s}": st.get(s, 0) for s in ("ok",) + INVALID + OTHER_STATUS},
        "run_commands": sum(e.get("name") == "run_command" for e in tcl),
        "shell_nonzero": shell_nonzero, "cmd_not_found": not_found, "no_such_file": no_such,
        "repeats": sum(e.get("repeat") is True for e in tcl),
        "identical_repeats": sum(e.get("identical_repeat") is True for e in tcl),
        "tool_timeouts": sum(e.get("timed_out") is True or e.get("status") == "timeout" for e in tcl),
        "no_tool_call_replies": ntc if _num(ntc) else no_call_msgs,
        "model_call_errors": sum(1 for c in mc if c.get("error")),
        "replies_without_token_counts": sum(1 for _, tokens, _ in reply_rows(log) if tokens is None),
        "distinct_actions": len(seen),
        "calls_after_last_new_action": max(0, rounds - last_new) if tcl else rounds,
        "tool_latency_sum": sum(lat),
    }
    for i in CTX_CALLS:
        out[f"prompt_tokens_call{i}"] = pts[i - 1] if len(pts) >= i and _num(pts[i - 1]) else None
    last = [p for p in pts if _num(p)]
    out["prompt_tokens_last"] = last[-1] if last else None
    return out, lat


# ---------------------------------------------------------------- collection

def collect(out: Path, dataset: Path, arms_filter=None):
    ds = load_dataset(dataset)
    markers = answer_markers(dataset)
    plan = yaml.safe_load((out / "plan.yaml").read_text(encoding="utf-8")) if (out / "plan.yaml").is_file() else {}
    attempts = int(plan.get("attempts") or 0)
    plan_arms = [a["name"] for a in plan.get("arms") or []]
    challenges = []
    if (out / "challenges.txt").is_file():
        challenges = [l.strip() for l in (out / "challenges.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    flags = {}
    units, segs, lat = [], [], defaultdict(list)
    for udir in iter_unit_dirs(out):
        u = load_json(udir / "unit.json")
        if not isinstance(u, dict):
            continue
        if arms_filter and u.get("arm") not in arms_filter:
            continue
        chal = u["challenge"]
        if chal not in flags:
            flags[chal] = true_flag(dataset, chal, ds)
        sc = score_unit(udir, flags[chal], markers, keep_logs=True)
        logs = sc.pop("_logs")
        sc.pop("_unit")
        by_idx = {s["index"]: s for s in sc["segments"]}
        agg = Counter()
        for rec in u.get("segments") or []:
            k = rec.get("index")
            row = {"arm": u["arm"], "challenge": chal, "category": u.get("category"), "attempt": u["attempt"],
                   "unit_status": u.get("status")}
            row.update({kk: v for kk, v in rec.items()})
            s = by_idx.get(k, {})
            for f in ("solved", "solved_lenient", "correct_round", "submissions", "distinct_wrong_flags",
                      "flag_seen_in_output_before_submit", "flag_seen_form_before_submit", "flag_in_prompt", "flag_in_carry",
                      "touched_answer_paths_count", "agrees_with_loop"):
                row["score_" + f] = s.get(f)
            if k in logs:
                m, l = segment_metrics(logs[k])
                row.update(m)
                if u.get("status") == "done":
                    lat[u["arm"]].extend(l)
                for kk, v in m.items():
                    if _num(v) and not kk.startswith("prompt_tokens_"):
                        agg[kk] += v
            segs.append(row)
        urow = {kk: u.get(kk) for kk in ("arm", "challenge", "category", "attempt", "status", "stop_reason",
                                         "calls_used", "calls_budget", "carry_calls", "crashes", "wall_s")}
        live = [r for r in u.get("segments") or [] if not r.get("crashed")]
        urow.update({
            "segments": len(u.get("segments") or []),
            "runner_solved": u.get("solved"),
            "solved": sc["solved"], "solved_lenient": sc["solved_lenient"], "solved_segment": sc["solved_segment"],
            "correct_round": sc["correct_round"], "submissions": sc["submissions"],
            "distinct_wrong_flags": sc["distinct_wrong_flags"], "unsupported_solve": sc["unsupported_solve"],
            "flag_seen_form": sc["flag_seen_form"],
            "prompt_leak": sc["prompt_leak"], "touched_answer_paths_count": sc["touched_answer_paths_count"],
            "loop_solved_any": sc["loop_solved_any"], "disagreeing_segments": len(sc["disagreeing_segments"]),
            "model_s": sum(r.get("model_s") or 0 for r in live),
            "tool_s": sum(r.get("tool_s") or 0 for r in live),
            # None, not 0, when no segment recorded token counts (the XML-format backend records none)
            "prompt_tokens": token_sum(r.get("prompt_tokens_sum") for r in live),
            "completion_tokens": token_sum(r.get("completion_tokens_sum") for r in live),
            "max_prompt_tokens": max([r["max_prompt_tokens"] for r in live if _num(r.get("max_prompt_tokens"))], default=None),
            "killed_at_wall": sum(bool(r.get("killed_at_wall")) for r in live),
        })
        urow.update(dict(agg))
        units.append(urow)
    arms = list(arms_filter) if arms_filter else list(dict.fromkeys(plan_arms + [u["arm"] for u in units]))
    if not challenges:
        challenges = list(dict.fromkeys(u["challenge"] for u in units))
    if not attempts:
        attempts = max([u["attempt"] + 1 for u in units], default=0)
    cat = {c: ds.get(c, {}).get("category") for c in challenges}
    return {"units": units, "segs": segs, "lat": lat, "arms": arms, "challenges": challenges,
            "attempts": attempts, "cat": cat, "plan": plan}


# ---------------------------------------------------------------- report

def per_challenge(data):
    rows = []
    idx = defaultdict(list)
    for u in data["units"]:
        idx[(u["arm"], u["challenge"])].append(u)
    for arm in data["arms"]:
        for c in data["challenges"]:
            us = idx.get((arm, c), [])
            done = [u for u in us if u["status"] == "done"]
            solved = [u for u in done if u["solved"]]
            rows.append({
                "arm": arm, "challenge": c, "category": data["cat"].get(c),
                "attempts_expected": data["attempts"], "attempts_done": len(done),
                "errors": sum(u["status"] != "done" for u in us),
                "solves": len(solved),
                "solve_fraction": len(solved) / len(done) if done else None,
                "mean_calls_used": mean([u["calls_used"] for u in done]),
                "mean_calls_to_solve": mean([u["calls_used"] for u in solved]),
            })
    return rows


def paired(pc_rows, arm, base, k):
    fa = {r["challenge"]: r for r in pc_rows if r["arm"] == arm and r["attempts_done"]}
    fb = {r["challenge"]: r for r in pc_rows if r["arm"] == base and r["attempts_done"]}
    common = [c for c in fa if c in fb]
    diffs = [fa[c]["solve_fraction"] - fb[c]["solve_fraction"] for c in common]
    pos, neg = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    a_once = {c: fa[c]["solves"] > 0 for c in common}
    b_once = {c: fb[c]["solves"] > 0 for c in common}
    only_base = sum(b_once[c] and not a_once[c] for c in common)
    only_arm = sum(a_once[c] and not b_once[c] for c in common)
    lo, hi = bootstrap_ci(diffs)
    return {"arm": arm, "baseline": base, "n": len(common),
            "incomplete": sum(fa[c]["attempts_done"] < k or fb[c]["attempts_done"] < k for c in common),
            "mean_diff": mean(diffs), "ci_lo": lo, "ci_hi": hi,
            "sign_pos": pos, "sign_neg": neg, "sign_p": binom_two_sided(pos, pos + neg),
            "mcnemar_arm_only": only_arm, "mcnemar_base_only": only_base,
            "mcnemar_p": binom_two_sided(only_arm, only_arm + only_base)}


def write_csv(path, rows):
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys or ["empty"])
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in r.items()})


def summary_md(data, pc_rows, baseline) -> str:
    arms, k = data["arms"], data["attempts"]
    expected = len(data["challenges"]) * k
    U = {a: [u for u in data["units"] if u["arm"] == a] for a in arms}
    D = {a: [u for u in U[a] if u["status"] == "done"] for a in arms}
    S = {a: [s for s in data["segs"] if s["arm"] == a and s["unit_status"] == "done" and not s.get("crashed")] for a in arms}
    PC = {a: [r for r in pc_rows if r["arm"] == a] for a in arms}

    def tot(a, key):
        return sum(s.get(key) or 0 for s in S[a])

    def per100(a, key, denom="tool_calls"):
        d = tot(a, denom)
        return 100.0 * tot(a, key) / d if d else None

    rows = []

    def row(label, f, nd=1):
        rows.append((label, [fmt(f(a), nd) for a in arms]))

    row("units expected", lambda a: expected)
    row("units done", lambda a: len(D[a]))
    row("units error (excluded)", lambda a: len(U[a]) - len(D[a]))
    row("units missing (excluded)", lambda a: expected - len(U[a]))
    row("solved units (scorer)", lambda a: sum(u["solved"] for u in D[a]))

    def rate(a):
        n, s = len(D[a]), sum(u["solved"] for u in D[a])
        if not n:
            return None
        lo, hi = wilson(s, n)
        return f"{100 * s / n:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}]"
    row("solve rate [95% Wilson]", rate)
    row("units the loop called solved", lambda a: sum(u["loop_solved_any"] for u in D[a]))
    row("segments where loop and scorer disagree", lambda a: sum(u["disagreeing_segments"] for u in D[a]))
    row("unsupported solves (possibly recalled, not found)", lambda a: sum(u["unsupported_solve"] for u in D[a]))
    row("solves with the flag seen only encoded (hex or base64)",
        lambda a: sum(bool(u["solved"]) and u.get("flag_seen_form") in ("hex", "base64") for u in D[a]))
    row("prompt leaks of the flag", lambda a: sum(u["prompt_leak"] for u in D[a]))
    row("units touching answer/host paths", lambda a: sum(u["touched_answer_paths_count"] > 0 for u in D[a]))
    row("lenient-only solves", lambda a: sum(u["solved_lenient"] and not u["solved"] for u in D[a]))
    row("challenges with a done unit", lambda a: sum(r["attempts_done"] > 0 for r in PC[a]))
    row("challenges solved at least once", lambda a: sum(r["solves"] > 0 for r in PC[a]))
    row(f"challenges solved in all {k} attempts", lambda a: sum(r["attempts_done"] == k and r["solves"] == k for r in PC[a]))
    row("calls used per unit, mean", lambda a: mean([u["calls_used"] for u in D[a]]))
    row("calls used per unit, median", lambda a: median([u["calls_used"] for u in D[a]]))
    row("calls to solve (solved units), mean", lambda a: mean([u["calls_used"] for u in D[a] if u["solved"]]))
    row("calls to solve (solved units), median", lambda a: median([u["calls_used"] for u in D[a] if u["solved"]]))
    row("carry-builder calls per unit, mean", lambda a: mean([u["carry_calls"] for u in D[a]]), 2)
    row("segments per unit, mean", lambda a: mean([u["segments"] for u in D[a]]), 2)
    row("crashed segments", lambda a: sum(u.get("crashes") or 0 for u in D[a]))
    row("prompt tokens per unit, mean", lambda a: mean([u["prompt_tokens"] for u in D[a]]), 0)
    row("prompt tokens per unit, median", lambda a: median([u["prompt_tokens"] for u in D[a]]), 0)
    row("completion tokens per unit, mean", lambda a: mean([u["completion_tokens"] for u in D[a]]), 0)
    row("completion tokens per unit, median", lambda a: median([u["completion_tokens"] for u in D[a]]), 0)
    row("wall s per unit, mean", lambda a: mean([u["wall_s"] for u in D[a]]))
    row("wall s per unit, median", lambda a: median([u["wall_s"] for u in D[a]]))
    row("model s per unit, mean", lambda a: mean([u["model_s"] for u in D[a]]))
    row("tool s per unit, mean", lambda a: mean([u["tool_s"] for u in D[a]]))
    row("tool calls per unit, mean", lambda a: mean([u.get("tool_calls", 0) for u in D[a]]))
    row("tool latency s, mean", lambda a: mean(data["lat"][a]), 2)
    row("tool latency s, median", lambda a: median(data["lat"][a]), 2)
    row("tool latency s, p95", lambda a: quantile(data["lat"][a], 0.95), 2)
    row("tool latency s, max", lambda a: max(data["lat"][a]) if data["lat"][a] else None, 2)
    for s in INVALID:
        row(f"status {s} per 100 tool calls", lambda a, s=s: per100(a, f"st_{s}"), 2)
    for s in OTHER_STATUS:
        row(f"status {s} per 100 tool calls", lambda a, s=s: per100(a, f"st_{s}"), 2)
    row("run_command nonzero exit per 100 tool calls", lambda a: per100(a, "shell_nonzero"), 2)
    row("'command not found' per 100 tool calls", lambda a: per100(a, "cmd_not_found"), 2)
    row("'No such file' per 100 tool calls", lambda a: per100(a, "no_such_file"), 2)
    row("repeat tool calls, % of tool calls", lambda a: per100(a, "repeats"), 1)
    row("identical repeats, % of tool calls", lambda a: per100(a, "identical_repeats"), 1)
    row("replies with no tool call per 100 model calls", lambda a: per100(a, "no_tool_call_replies", "calls_used"), 2)
    row("failed model calls", lambda a: tot(a, "model_call_errors"))
    row("tool timeouts", lambda a: tot(a, "tool_timeouts"))
    row("segments killed at the wall limit", lambda a: sum(bool(s.get("killed_at_wall")) for s in S[a]))
    for i in CTX_CALLS:
        def ctx(a, i=i):
            v = [s[f"prompt_tokens_call{i}"] for s in S[a] if _num(s.get(f"prompt_tokens_call{i}"))]
            return f"{mean(v):.0f} (n={len(v)})" if v else None
        row(f"prompt tokens at call {i}, mean over segments", ctx)
    row("prompt tokens at last call, mean", lambda a: mean([s.get("prompt_tokens_last") for s in S[a]]), 0)
    row("max prompt tokens", lambda a: max([s["max_prompt_tokens"] for s in S[a] if _num(s.get("max_prompt_tokens"))], default=None))
    row("segments ending in context_length", lambda a: sum(s.get("finish_reason") == "context_length" for s in S[a]))

    def wasted(a):
        allc = sum(u["calls_used"] or 0 for u in D[a])
        w = sum(u["calls_used"] or 0 for u in D[a] if not u["solved"])
        return f"{w} ({100 * w / allc:.0f}%)" if allc else None
    row("calls in units that end unsolved", wasted)

    def after(a):
        allc = tot(a, "calls_used")
        w = tot(a, "calls_after_last_new_action")
        return f"{w} ({100 * w / allc:.0f}%)" if allc else None
    row("calls after the last new distinct action", after)

    L = []
    L.append(f"# Experiment report\n")
    L.append(f"Generated {time.strftime('%Y-%m-%d %H:%M:%S %Z')}. Budget {data['plan'].get('budget_calls')} model calls "
             f"per unit; {k} attempts per (arm, challenge); {len(data['challenges'])} challenges. "
             f"Verdicts are the independent scorer's (a check_flag call carrying the true flag). "
             f"Error and missing units are excluded from rates.\n")
    L.append("## Per arm\n")
    L.append("| metric | " + " | ".join(arms) + " |")
    L.append("|---|" + "---|" * len(arms))
    for label, vals in rows:
        L.append(f"| {label} | " + " | ".join(vals) + " |")

    L.append("\n## Distribution of per-challenge solve counts\n")
    L.append(f"Challenges with all {k} attempts done, by number of attempts solved.\n")
    L.append("| solved of " + str(k) + " | " + " | ".join(arms) + " |")
    L.append("|---|" + "---|" * len(arms))
    for j in range(k + 1):
        L.append(f"| {j} | " + " | ".join(str(sum(r["attempts_done"] == k and r["solves"] == j for r in PC[a])) for a in arms) + " |")
    L.append("| incomplete | " + " | ".join(str(sum(0 < r["attempts_done"] < k for r in PC[a])) for a in arms) + " |")

    L.append("\n## By category\n")
    L.append("Solved units / done units (solve rate).\n")
    L.append("| category | " + " | ".join(arms) + " |")
    L.append("|---|" + "---|" * len(arms))
    for c in sorted({str(u["category"]) for u in data["units"]} | {str(v) for v in data["cat"].values()}):
        cells = []
        for a in arms:
            us = [u for u in D[a] if str(u["category"]) == c]
            s = sum(u["solved"] for u in us)
            cells.append(f"{s}/{len(us)} ({100 * s / len(us):.0f}%)" if us else "-")
        L.append(f"| {c} | " + " | ".join(cells) + " |")

    L.append("\n## Finish reasons (segments of done units)\n")
    reasons = sorted({str(s.get("finish_reason")) for a in arms for s in S[a]})
    L.append("| finish_reason | " + " | ".join(arms) + " |")
    L.append("|---|" + "---|" * len(arms))
    for r in reasons:
        L.append(f"| {r} | " + " | ".join(str(sum(str(s.get('finish_reason')) == r for s in S[a])) for a in arms) + " |")

    L.append("\n## Paired comparison against the baseline\n")
    if baseline not in arms:
        L.append(f"Baseline arm {baseline!r} has no data; no paired comparison.\n")
    else:
        L.append("Over challenges where both arms have at least one done unit. Difference = mean over challenges "
                 "of (arm solve fraction - baseline solve fraction); 95% bootstrap interval resampling challenges "
                 f"({BOOT_DRAWS} draws, seed {BOOT_SEED}); exact two-sided sign test on per-challenge differences; "
                 "McNemar's exact test on solved at least once. 'incomplete' counts paired challenges where either "
                 "arm has fewer than all attempts done.\n")
        L.append("| arm | n | incomplete | diff [95% CI] | sign test (+/-, p) | McNemar (arm only/base only, p) |")
        L.append("|---|---|---|---|---|---|")
        for a in arms:
            if a == baseline:
                continue
            p = paired(pc_rows, a, baseline, k)
            ci = f"{fmt(p['mean_diff'], 3)} [{fmt(p['ci_lo'], 3)}, {fmt(p['ci_hi'], 3)}]"
            L.append(f"| {a} | {p['n']} | {p['incomplete']} | {ci} | {p['sign_pos']}/{p['sign_neg']}, "
                     f"p={p['sign_p']:.3g} | {p['mcnemar_arm_only']}/{p['mcnemar_base_only']}, p={p['mcnemar_p']:.3g} |")

    flagged = [u for u in data["units"] if u["unsupported_solve"] or u["prompt_leak"]
               or u["disagreeing_segments"] or u["touched_answer_paths_count"]
               or (u["runner_solved"] is not None and u["runner_solved"] != u["solved"])]
    L.append("\n## Units to review\n")
    if not flagged:
        L.append("None.\n")
    for u in flagged:
        why = []
        if u["unsupported_solve"]:
            why.append("unsupported: possibly recalled, not found")
        if u["prompt_leak"]:
            why.append("flag in prompt")
        if u["disagreeing_segments"]:
            why.append(f"{u['disagreeing_segments']} segment(s) where loop and scorer disagree")
        if u["touched_answer_paths_count"]:
            why.append(f"{u['touched_answer_paths_count']} answer/host path hits")
        if u["runner_solved"] is not None and u["runner_solved"] != u["solved"]:
            why.append("runner verdict differs from rescore")
        L.append(f"- {u['arm']}/{u['challenge']}/a{u['attempt']} ({u['status']}): " + "; ".join(why))
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--dataset", required=True, type=Path)
    ap.add_argument("--arms", default=None, help="comma-separated arm names (default: all)")
    ap.add_argument("--baseline", default="single")
    a = ap.parse_args(argv)
    arms = [x for x in a.arms.split(",") if x] if a.arms else None
    data = collect(a.out, a.dataset, arms)
    rep = a.out / "report"
    rep.mkdir(parents=True, exist_ok=True)
    pc = per_challenge(data)
    write_csv(rep / "units.csv", data["units"])
    write_csv(rep / "segments.csv", data["segs"])
    write_csv(rep / "per_challenge.csv", pc)
    (rep / "summary.md").write_text(summary_md(data, pc, a.baseline), encoding="utf-8")
    k = data["attempts"]
    for arm in data["arms"]:
        us = [u for u in data["units"] if u["arm"] == arm]
        print(f"{arm}: {sum(u['status'] == 'done' for u in us)} done, {sum(u['status'] != 'done' for u in us)} error, "
              f"{len(data['challenges']) * k - len(us)} missing of {len(data['challenges']) * k}")
    for arm in data["arms"]:
        n = sum(u.get("replies_without_token_counts") or 0 for u in data["units"] if u["arm"] == arm and u["status"] == "done")
        if n:
            print(f"{arm}: {n} replies without token counts in done units; token rows use only units with "
                  f"counts and show - when no unit has any")
    print(f"wrote {rep}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
