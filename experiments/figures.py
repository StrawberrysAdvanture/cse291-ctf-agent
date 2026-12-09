"""Figures for the report of a run_matrix output directory.

Usage:
  python -m experiments.figures --out <dir> [--dest <dir>/report/figures] [--arms a,b,c]
                                [--baseline single] [--title-suffix "held-out, 59 challenges"]

Reads <out>/report/units.csv, segments.csv and per_challenge.csv (written by
experiments.metrics), <out>/plan.yaml and, for per-call quantities, the unit.json and
segment logs of done units. Writes a PNG (200 dpi) and an SVG per figure, and
figures.md with one caption per figure, to --dest.

Units without a unit.json are missing; units whose status is not "done" are errors.
Neither enters a rate, and the outcome grid draws both apart from unsolved attempts.
The data-preparation functions (prep_*) are separate from the drawing (draw_*), so
the numbers can be tested without looking at a picture.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator  # noqa: E402
from matplotlib.transforms import offset_copy  # noqa: E402

import yaml  # noqa: E402

from experiments.metrics import BOOT_DRAWS, BOOT_SEED, INVALID, paired, quantile, wilson  # noqa: E402

CONTEXT_LIMIT = 32768
MIN_SEGS_PER_INDEX = 3      # context_growth: call indices with fewer segments are not drawn
REGULAR_SHARE = 0.75        # solved_by_call: a segment start is "regular" if this share of units shares it

# Reference palette of the dataviz skill (light mode), slots in their validated order.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X", "h"]  # second channel for arm identity (greyscale)
OVERFLOW = "#8f8f8f"        # arms past the eighth slot
INK, INK2, GRID, AXIS, SURFACE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
# Non-arm nominal classes (finish reasons, kinds of calls) take neutral greys so they never
# impersonate an arm colour; every class is also named in the legend and, where it fits, inside.
GREYS = ["#2b2b2b", "#5e5e5e", "#8f8f8f", "#bdbdbd", "#e3e3e3"]
SOLVED_INK = "#2b2b2b"

STR_COLS = {"arm", "challenge", "category", "status", "unit_status", "stop_reason", "finish_reason",
            "logfile", "calls_source", "crash_reason"}


# ---------------------------------------------------------------- loading

def _val(s):
    if s is None:
        return None
    s = s.strip()
    if s == "":
        return None
    if s == "True":
        return True
    if s == "False":
        return False
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s)
    except ValueError:
        return s


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [{k: ((v or None) if k in STR_COLS else _val(v)) for k, v in r.items()} for r in csv.DictReader(f)]


def _load_json(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def load_run(out, arms=None):
    """CSV tables of one output directory, filtered to `arms`, with the arm order and colours."""
    out = Path(out)
    rep = out / "report"
    for name in ("units.csv", "segments.csv", "per_challenge.csv"):
        if not (rep / name).is_file():
            raise FileNotFoundError(f"{rep / name} is missing: run python -m experiments.metrics --out {out} "
                                    f"--dataset <dataset.json> first")
    plan = yaml.safe_load((out / "plan.yaml").read_text(encoding="utf-8")) if (out / "plan.yaml").is_file() else {}
    plan = plan or {}
    units = read_csv(rep / "units.csv")
    segs = read_csv(rep / "segments.csv")
    pc = read_csv(rep / "per_challenge.csv")
    plan_arms = [a["name"] for a in plan.get("arms") or []]
    all_arms = list(dict.fromkeys(plan_arms + [u["arm"] for u in units] + [r["arm"] for r in pc]))
    order = list(dict.fromkeys(arms)) if arms else all_arms
    # Colour follows the arm's position in the plan, not in the filtered list, so a subset keeps its colours.
    slot = {a: i for i, a in enumerate(list(dict.fromkeys(all_arms + order)))}
    colors = {a: SERIES[slot[a]] if slot[a] < len(SERIES) else OVERFLOW for a in order}
    markers = {a: MARKERS[slot[a] % len(MARKERS)] for a in order}
    keep = set(order)
    units = [u for u in units if u["arm"] in keep]
    segs = [s for s in segs if s["arm"] in keep]
    pc = [r for r in pc if r["arm"] in keep]
    k = int(plan.get("attempts") or 0)
    k = max([k] + [u["attempt"] + 1 for u in units if _num(u.get("attempt"))]
            + [r["attempts_expected"] for r in pc if _num(r.get("attempts_expected"))])
    challenges = []
    if (out / "challenges.txt").is_file():
        challenges = [l.strip() for l in (out / "challenges.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    challenges = list(dict.fromkeys(challenges + [r["challenge"] for r in pc] + [u["challenge"] for u in units]))
    cat = {}
    for r in pc + units:
        if r.get("category") and r["challenge"] not in cat:
            cat[r["challenge"]] = str(r["category"])
    cat = {c: cat.get(c, "unknown") for c in challenges}
    budget = plan.get("budget_calls") or max([u["calls_budget"] for u in units if _num(u.get("calls_budget"))],
                                            default=0)
    return {"out": out, "plan": plan, "units": units, "segs": segs, "pc": pc, "arms": order, "colors": colors,
            "markers": markers, "k": k, "challenges": challenges, "cat": cat, "budget": int(budget or 0),
            "arm_defs": {a["name"]: a for a in plan.get("arms") or []}}


def done_units(run, arm=None):
    return [u for u in run["units"] if u["status"] == "done" and (arm is None or u["arm"] == arm)]


def live_segments(run, arm=None):
    """Segments of done units that produced a log (the set metrics.summary_md uses)."""
    return [s for s in run["segs"] if s["unit_status"] == "done" and not s.get("crashed")
            and (arm is None or s["arm"] == arm)]


def load_details(run):
    """Per done unit: the carries from unit.json, and per live segment the per-call fields of
    its log. Keyed (arm, challenge, attempt). A segment whose log is missing is absent."""
    det = {}
    segs_by_unit = defaultdict(list)
    for s in live_segments(run):
        segs_by_unit[(s["arm"], s["challenge"], s["attempt"])].append(s)
    for u in done_units(run):
        key = (u["arm"], u["challenge"], u["attempt"])
        udir = run["out"] / "units" / u["arm"] / u["challenge"] / f"a{u['attempt']}"
        uj = _load_json(udir / "unit.json") or {}
        d = {"carries": [c for c in uj.get("carries") or [] if isinstance(c, dict)], "segs": {}}
        for s in segs_by_unit.get(key, []):
            log = _load_json(udir / (s.get("logfile") or f"seg{s['index']}.json"))
            if not isinstance(log, dict):
                continue
            tcl = [e for e in log.get("tool_calls_log") or [] if isinstance(e, dict)]
            # Tool-log rounds are 1-based in current logs; metrics.segment_metrics shifts 0-based ones by one.
            base = 1 if any(e.get("round") == 0 for e in tcl) else 0
            by_call = defaultdict(list)
            for e in tcl:
                if _num(e.get("round")):
                    by_call[int(e["round"]) + base].append(e)
            pts = [c.get("prompt_tokens") if isinstance(c, dict) else None for c in log.get("model_calls") or []]
            d["segs"][s["index"]] = {"base": base, "prompt_tokens": pts, "by_call": dict(by_call)}
        det[key] = d
    return det


# ---------------------------------------------------------------- data preparation

def prep_outcome_grid(run):
    """One row per challenge: per arm the state of each of the K attempts
    ('solved', 'unsolved', 'error', 'missing'). Rows grouped by category, sorted within
    a category by total solves (descending), then by name."""
    idx = {(u["arm"], u["challenge"], u["attempt"]): u for u in run["units"]}
    rows = []
    for c in run["challenges"]:
        cells = {}
        for a in run["arms"]:
            st = []
            for k in range(run["k"]):
                u = idx.get((a, c, k))
                if u is None:
                    st.append("missing")
                elif u["status"] != "done":
                    st.append("error")
                else:
                    st.append("solved" if u["solved"] is True else "unsolved")
            cells[a] = st
        rows.append({"challenge": c, "category": run["cat"][c], "cells": cells,
                     "solves": sum(v.count("solved") for v in cells.values())})
    cats = sorted({r["category"] for r in rows}, key=lambda x: (x == "unknown", x))
    rows.sort(key=lambda r: (cats.index(r["category"]), -r["solves"], r["challenge"]))
    return rows


def prep_solve_rate(run):
    """{panel: {arm: (solved, done, lo, hi)}}; panel 'all' then each category."""
    cats = sorted(set(run["cat"].values()), key=lambda x: (x == "unknown", x))
    out = {}
    for panel in ["all"] + cats:
        out[panel] = {}
        for a in run["arms"]:
            us = [u for u in done_units(run, a) if panel == "all" or run["cat"].get(u["challenge"]) == panel]
            n, k = len(us), sum(u["solved"] is True for u in us)
            lo, hi = wilson(k, n)
            out[panel][a] = (k, n, lo, hi)
    return out


def _segment_starts(run, det, u):
    """Cumulative calls charged before the first call of each live segment of a unit,
    carry-builder calls included. {segment index: calls before it}."""
    d = det.get((u["arm"], u["challenge"], u["attempt"]), {"carries": [], "segs": {}})
    segs = sorted((s for s in live_segments(run, u["arm"])
                   if s["challenge"] == u["challenge"] and s["attempt"] == u["attempt"]), key=lambda s: s["index"])
    starts, used = {}, 0
    for s in segs:
        carry = sum(c.get("model_calls") or 0 for c in d["carries"] if (c.get("before_segment") or 0) <= s["index"])
        starts[s["index"]] = used + carry
        used += s.get("calls_used") or 0
    return starts, segs, d


def prep_solved_by_call(run, det):
    """{arm: {'n': done units, 'solve_calls': sorted call counts at which units solved,
    'starts': regular segment starts, 'approx': solved units whose log was missing}}.
    A unit's solve call counts every call charged before it: earlier segments, carry-builder
    calls and the calls of the solving segment up to the correct check_flag."""
    res = {}
    for a in run["arms"]:
        us = done_units(run, a)
        calls, approx = [], 0
        per_pos = defaultdict(list)
        for u in us:
            starts, segs, d = _segment_starts(run, det, u)
            for j, s in enumerate(segs):
                if j >= 1:
                    per_pos[j].append(starts[s["index"]])
            if u["solved"] is not True:
                continue
            ss = u.get("solved_segment")
            sd = d["segs"].get(ss)
            if ss in starts and sd is not None and _num(u.get("correct_round")):
                calls.append(starts[ss] + int(u["correct_round"]) + sd["base"])
            else:
                calls.append(u.get("calls_used") or 0)  # upper bound: the unit's total
                approx += 1
        regular = []
        for j, v in sorted(per_pos.items()):
            if len(v) >= 2:
                x, cnt = Counter(v).most_common(1)[0]
                if cnt >= REGULAR_SHARE * len(v):
                    regular.append(x)
        res[a] = {"n": len(us), "solve_calls": sorted(calls), "starts": regular, "approx": approx}
    return res


def solved_within(info, x):
    """Fraction of done units solved within x model calls."""
    return sum(c <= x for c in info["solve_calls"]) / info["n"] if info["n"] else None


def prep_delta(run, baseline):
    """Per non-baseline arm: per-challenge differences in solve fraction against the baseline
    and the mean with its bootstrap interval, computed by metrics.paired (the numbers in
    summary.md; that table is not written to a CSV)."""
    res = {}
    if baseline not in run["arms"]:
        return res
    pcs = [r for r in run["pc"] if _num(r.get("attempts_done"))]
    for a in run["arms"]:
        if a == baseline:
            continue
        fa = {r["challenge"]: r for r in pcs if r["arm"] == a and r["attempts_done"]}
        fb = {r["challenge"]: r for r in pcs if r["arm"] == baseline and r["attempts_done"]}
        pts = [(c, run["cat"].get(c, "unknown"), fa[c]["solve_fraction"] - fb[c]["solve_fraction"])
               for c in fa if c in fb]
        p = paired(pcs, a, baseline, run["k"])
        res[a] = {"points": sorted(pts, key=lambda t: (t[2], t[0])), "mean": p["mean_diff"], "lo": p["ci_lo"],
                  "hi": p["ci_hi"], "n": p["n"], "incomplete": p["incomplete"]}
    return res


def prep_context(run, det):
    """{arm: {'idx', 'med', 'q1', 'q3', 'n_at', 'n_segs', 'ends'}}: prompt tokens by call index
    (1-based) within a segment over live segments of done units; 'ends' are (index, tokens) of
    the last call with a token count in segments that finished by context_length."""
    res = {}
    for a in run["arms"]:
        by_idx = defaultdict(list)
        ends, nseg = [], 0
        for s in live_segments(run, a):
            sd = det.get((a, s["challenge"], s["attempt"]), {"segs": {}})["segs"].get(s["index"])
            if sd is None:
                continue
            nseg += 1
            last = None
            for i, p in enumerate(sd["prompt_tokens"], start=1):
                if _num(p):
                    by_idx[i].append(p)
                    last = (i, p)
            if s.get("finish_reason") == "context_length" and last:
                ends.append(last)
        need = min(MIN_SEGS_PER_INDEX, max(nseg, 1))
        idx = [i for i in sorted(by_idx) if len(by_idx[i]) >= need]
        res[a] = {"idx": idx, "med": [quantile(by_idx[i], 0.5) for i in idx],
                  "q1": [quantile(by_idx[i], 0.25) for i in idx], "q3": [quantile(by_idx[i], 0.75) for i in idx],
                  "n_at": [len(by_idx[i]) for i in idx], "n_segs": nseg, "ends": ends, "min_n": need}
    return res


def prep_finish(run):
    """{arm: Counter(finish_reason)} over live segments of done units."""
    return {a: Counter(str(s.get("finish_reason") or "none") for s in live_segments(run, a)) for a in run["arms"]}


COST_METRICS = [("calls_used", "model calls"), ("prompt_tokens", "prompt tokens"),
                ("completion_tokens", "completion tokens"), ("wall_s", "wall seconds")]


def prep_cost(run):
    """{metric: {arm: {'solved': [...], 'unsolved': [...]}}} per done unit."""
    res = {}
    for m, _ in COST_METRICS:
        res[m] = {}
        for a in run["arms"]:
            us = done_units(run, a)
            res[m][a] = {"solved": [u[m] for u in us if u["solved"] is True and _num(u.get(m))],
                         "unsolved": [u[m] for u in us if u["solved"] is not True and _num(u.get(m))]}
    return res


WASTE_KINDS = [("solve", "up to the solve (solved units)"),
               ("after_new", "after the last new distinct action"),
               ("invalid", "invalid action"),
               ("repeat", "repeated tool call"),
               ("rest", "other")]


def prep_wasted(run, det):
    """{arm: Counter(kind -> model calls)} over done units; kinds in WASTE_KINDS, first match wins.

    'solve': calls of a solved unit up to and including the correct check_flag (earlier
    segments and carry-builder calls before the solving segment included).
    'after_new': calls after the last new distinct action of the segment, from the CSV column
    calls_after_last_new_action (metrics.segment_metrics), i.e. call indices above
    calls_used - calls_after_last_new_action.
    'invalid' and 'repeat' are not in the CSVs per call; they are computed here from the
    segment log with the metrics definitions: a call issuing a tool call whose status is in
    metrics.INVALID, or one with repeat == True (the 'repeats' count).
    'rest': everything else, including carry-builder calls of unsolved units.
    The counts per arm add up to the sum of calls_used over done units. 'segs_no_log' counts
    live segments whose log could not be read (their calls go to 'after_new' or 'rest')."""
    res = {}
    for a in run["arms"]:
        cnt = Counter()
        no_log = 0
        for u in done_units(run, a):
            starts, segs, d = _segment_starts(run, det, u)
            solved = u["solved"] is True
            ss = u.get("solved_segment") if solved else None
            for c in d["carries"]:
                b = c.get("before_segment") or 0
                cnt["solve" if solved and ss is not None and b <= ss else "rest"] += c.get("model_calls") or 0
            for s in segs:
                n = s.get("calls_used") or 0
                after = s.get("calls_after_last_new_action") or 0
                sd = d["segs"].get(s["index"])
                if sd is None:
                    no_log += 1
                    by_call = {}
                    cstar = n
                else:
                    by_call = sd["by_call"]
                    cstar = int(u["correct_round"]) + sd["base"] if _num(u.get("correct_round")) else n
                for j in range(1, n + 1):
                    if solved and ss is not None and (s["index"] < ss or (s["index"] == ss and j <= cstar)):
                        cnt["solve"] += 1
                    elif j > n - after:
                        cnt["after_new"] += 1
                    elif any(e.get("status") in INVALID for e in by_call.get(j, [])):
                        cnt["invalid"] += 1
                    elif any(e.get("repeat") is True for e in by_call.get(j, [])):
                        cnt["repeat"] += 1
                    else:
                        cnt["rest"] += 1
        cnt["segs_no_log"] = no_log
        res[a] = cnt
    return res


# ---------------------------------------------------------------- drawing helpers

def _style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 8.5, "axes.titlelocation": "left",
        "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.labelcolor": INK2, "axes.labelsize": 8,
        "axes.spines.top": False, "axes.spines.right": False, "axes.facecolor": SURFACE,
        "xtick.color": AXIS, "ytick.color": AXIS, "xtick.labelcolor": INK2, "ytick.labelcolor": INK2,
        "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "text.color": INK, "grid.color": GRID,
        "grid.linewidth": 0.6, "legend.frameon": False, "legend.fontsize": 7.5, "svg.fonttype": "none",
        "figure.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    })


def _title(fig, text, sub, suffix):
    """Bold title; the subtitle is placed in the reserved second line at save time (_save)."""
    t = text + (f" ({suffix})" if suffix else "")
    fig.suptitle(t + ("\n" if sub else ""), x=0.01, ha="left", fontsize=10, fontweight="bold", color=INK)
    fig._viz_sub = sub


def _compact_axis(ax):
    """Tick formatter with one style per axis: in full below 10,000, compact (10K) on an axis that reaches it."""
    def f(x, _pos=None):
        top = ax.get_ylim()[1]
        if x == 0:
            return "0"
        if top >= 1_000_000:
            return f"{x / 1e6:g}M"
        if top >= 10_000:
            return f"{x / 1e3:g}K"
        return f"{x:,.0f}"
    return FuncFormatter(f)


def _pct(x, _pos=None):
    return f"{100 * x:.0f}%"


def _ygrid(ax):
    ax.yaxis.grid(True)
    ax.set_axisbelow(True)


def _empty(fig, ax, msg):
    ax.axis("off")
    ax.text(0.5, 0.5, msg, ha="center", va="center", color=INK2, fontsize=9, transform=ax.transAxes)


def _text_on(fill):
    return SURFACE if fill in GREYS[:3] else INK


def _save(fig, dest, name):
    dest.mkdir(parents=True, exist_ok=True)
    sub = getattr(fig, "_viz_sub", None)
    if sub:
        fig.canvas.draw()
        bb = fig._suptitle.get_window_extent().transformed(fig.transFigure.inverted())
        fig.text(0.01, bb.y0 + bb.height * 0.22, sub, ha="left", va="center", fontsize=7.5, color=INK2)
        fig._viz_sub = None
    fig.savefig(dest / f"{name}.png", dpi=200, bbox_inches="tight", pad_inches=0.08)
    fig.savefig(dest / f"{name}.svg", bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)


# ---------------------------------------------------------------- figures

def draw_outcome_grid(run, rows, suffix):
    arms, K = run["arms"], max(run["k"], 1)
    cats = list(dict.fromkeys(r["category"] for r in rows))
    u = 0.16  # inches per data unit on both axes, so squares stay square
    block = max(K + 1.2, (0.072 * max([len(a) for a in arms] + [3]) + 0.15) / u)
    nrows = len(rows) + len(cats)
    x0, x1 = -0.7, (len(arms) - 1) * block + K - 0.3
    y0, y1 = nrows - 0.4, -2.6
    label_w = 0.3 + 0.052 * max([len(r["challenge"]) for r in rows] + [10])
    data_w, data_h = (x1 - x0) * u, (y0 - y1) * u
    top, bottom = 0.85, 0.1
    W, H = label_w + data_w + 0.3, top + data_h + bottom
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([label_w / W, bottom / H, data_w / W, data_h / H])
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.axis("off")
    ylab = ax.get_yaxis_transform()
    y = 0
    counts = Counter()
    cat_sum = defaultdict(lambda: [0, 0])
    for r in rows:
        for a in arms:
            for s in r["cells"][a]:
                if s in ("solved", "unsolved"):
                    cat_sum[(r["category"], a)][1] += 1
                    cat_sum[(r["category"], a)][0] += s == "solved"
    for ai, a in enumerate(arms):
        x0 = ai * block
        ax.text(x0 + (K - 1) / 2, -2.0, a, ha="center", va="center", fontsize=8, color=INK, fontweight="bold")
        ax.plot([x0 - 0.4, x0 + K - 0.6], [-1.45, -1.45], color=run["colors"][a], lw=2.5, solid_capstyle="butt")
        for k in range(K):
            ax.text(x0 + k, -0.9, str(k + 1), ha="center", va="center", fontsize=6, color=INK2)
    for c in cats:
        ax.text(-0.01, y + 0.1, c, transform=ylab, ha="right", va="center", fontsize=8, fontweight="bold", color=INK)
        for ai, a in enumerate(arms):
            s, n = cat_sum[(c, a)]
            ax.text(ai * block + (K - 1) / 2, y + 0.1, f"{s}/{n}" if n else "-", ha="center", va="center",
                    fontsize=6.5, color=INK2)
        ax.axhline(y + 0.55, color=GRID, lw=0.6)
        y += 1
        for r in [r for r in rows if r["category"] == c]:
            ax.text(-0.01, y, r["challenge"], transform=ylab, ha="right", va="center", fontsize=6.5, color=INK2)
            for ai, a in enumerate(arms):
                for k, st in enumerate(r["cells"][a]):
                    x = ai * block + k
                    counts[st] += 1
                    if st == "solved":
                        ax.add_patch(Rectangle((x - 0.36, y - 0.36), 0.72, 0.72, facecolor=SOLVED_INK, lw=0))
                    elif st == "unsolved":
                        ax.add_patch(Rectangle((x - 0.33, y - 0.33), 0.66, 0.66, facecolor=SURFACE,
                                               edgecolor="#8f8f8f", lw=0.8))
                    elif st == "error":
                        ax.plot([x], [y], marker="x", ms=4, mew=1.0, color=INK2)
                    else:
                        ax.plot([x], [y], marker="o", ms=1.8, color="#bdbdbd", mew=0)
            y += 1
    handles = [Line2D([], [], ls="", marker="s", ms=6, mfc=SOLVED_INK, mec=SOLVED_INK, label="solved"),
               Line2D([], [], ls="", marker="s", ms=6, mfc=SURFACE, mec="#8f8f8f", label="unsolved"),
               Line2D([], [], ls="", marker="x", ms=5, color=INK2, label="error (excluded)"),
               Line2D([], [], ls="", marker="o", ms=2.5, color="#bdbdbd", label="missing (not run yet)")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.08 / W, 1 - 0.42 / H), ncol=4,
               handletextpad=0.3, columnspacing=1.2, borderaxespad=0)
    fig.text(0.08 / W, 1 - 0.06 / H, "Outcome of every attempt, by challenge and arm" + (f" ({suffix})" if suffix else ""),
             ha="left", va="top", fontsize=10, fontweight="bold", color=INK)
    fig.text(0.08 / W, 1 - 0.26 / H, f"One square per attempt (1-{K}); category rows give solved/done units per arm",
             ha="left", va="top", fontsize=7.5, color=INK2)
    n_ch = len(rows)
    cap = (f"Outcome of each of the {K} attempts per challenge and arm ({n_ch} challenges, {len(arms)} arms): "
           f"filled square solved, hollow square unsolved, cross error, dot missing "
           f"({counts['solved']} solved, {counts['unsolved']} unsolved, {counts['error']} error, "
           f"{counts['missing']} missing); rows grouped by category and sorted by total solves; no error bars.")
    return fig, cap


def draw_solve_rate(run, sr, suffix):
    arms = run["arms"]
    panels = list(sr)
    ncol = min(4, len(panels))
    nrow = -(-len(panels) // ncol)
    w = max(1.6, 0.42 * len(arms) + 0.7)
    fig, axs = plt.subplots(nrow, ncol, figsize=(w * ncol + 0.4, 2.3 * nrow + 0.7), sharey=True,
                            layout="constrained", squeeze=False)
    top = 1.0
    for i, p in enumerate(panels):
        ax = axs[i // ncol][i % ncol]
        n_ch = sum(1 for c in run["challenges"] if p == "all" or run["cat"][c] == p)
        ax.set_title("all categories" if p == "all" else p, color=INK, fontweight="bold" if p == "all" else None)
        _ygrid(ax)
        labels = []
        for j, a in enumerate(arms):
            k, n, lo, hi = sr[p][a]
            labels.append(f"{a}\nn={n}")
            if not n:
                ax.text(j, 0.02, "no data", ha="center", va="bottom", fontsize=6.5, color=INK2, rotation=90)
                continue
            ax.bar(j, k / n, width=0.62, color=run["colors"][a], lw=0)
            ax.errorbar(j, k / n, yerr=[[max(0.0, k / n - lo)], [max(0.0, hi - k / n)]], fmt="none", ecolor=INK, elinewidth=1,
                        capsize=2.5, capthick=1)
            ax.text(j, hi + 0.02, f"{100 * k / n:.0f}%", ha="center", va="bottom", fontsize=6.5, color=INK2)
        ax.set_xticks(range(len(arms)))
        ax.set_xticklabels(labels, rotation=0 if len(arms) <= 4 else 35, ha="center" if len(arms) <= 4 else "right")
        ax.set_xlim(-0.6, len(arms) - 0.4)
        ax.text(1.0, 1.0, f"{n_ch} challenges", transform=ax.transAxes, ha="right", va="bottom", fontsize=6.5,
                color=INK2)
    for i in range(len(panels), nrow * ncol):
        axs[i // ncol][i % ncol].axis("off")
    for row in axs:
        row[0].yaxis.set_major_formatter(FuncFormatter(_pct))
        row[0].set_ylabel("solve rate (done units)")
    axs[0][0].set_ylim(0, top + 0.1)
    axs[0][0].set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    _title(fig, "Solve rate per arm, overall and by category",
           "Bars: solved / done units; whiskers: 95% Wilson interval; n = done units", suffix)
    tot = {a: sr["all"][a] for a in arms}
    cap = (f"Share of done units solved per arm, overall and per category; n under each bar is the number of done "
           f"units (overall: " + ", ".join(f"{a} {tot[a][0]}/{tot[a][1]}" for a in arms) + "); error bars are 95% "
           f"Wilson intervals over units (attempts of one challenge treated as independent); missing and error "
           f"units excluded.")
    return fig, cap


def draw_solved_by_call(run, sbc, suffix):
    arms, budget = run["arms"], run["budget"] or max([max(v["solve_calls"], default=0) for v in sbc.values()] + [1])
    fig, ax = plt.subplots(figsize=(6.4, 3.4), layout="constrained")
    _ygrid(ax)
    ymax = 0.0
    ends = []
    for a in arms:
        info = sbc[a]
        if not info["n"]:
            continue
        xs = list(range(0, budget + 1))
        ys = [solved_within(info, x) for x in xs]
        ymax = max(ymax, max(ys))
        ax.step(xs, ys, where="post", color=run["colors"][a], lw=2, solid_joinstyle="round", label=a)
        ax.plot([budget], [ys[-1]], ls="", marker=run["markers"][a], ms=6, mfc=run["colors"][a], mec=SURFACE,
                mew=1.5, zorder=5)
        ends.append((ys[-1], a))
        for x in info["starts"]:
            ax.plot([x, x], [0, 0.04], transform=ax.get_xaxis_transform(), color=run["colors"][a], lw=1.5)
    top = min(1.0, max(0.1, (int((ymax + 0.05) * 10) + 1) / 10))
    ax.set_ylim(0, top)
    ax.set_xlim(0, budget * 1.0 + 0.5)
    ax.yaxis.set_major_formatter(FuncFormatter(_pct))
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlabel("model calls charged to the unit (all segments, carry-builder calls included)")
    ax.set_ylabel("done units solved within x calls")
    ends.sort()
    gap = min([b[0] - a_[0] for a_, b in zip(ends, ends[1:])], default=1.0)
    if gap >= 0.05 * top:
        for yv, a in ends:
            ax.text(budget + 0.9, yv, f"{a} {100 * yv:.0f}%", va="center", ha="left", fontsize=7.5, color=INK,
                    clip_on=False)
    handles = [Line2D([], [], color=run["colors"][a], lw=2, marker=run["markers"][a], ms=5, mec=SURFACE,
                      label=f"{a} (n={sbc[a]['n']})") for a in arms if sbc[a]["n"]]
    if any(sbc[a]["starts"] for a in arms):
        handles.append(Line2D([], [], color=INK2, lw=1.5, marker="|", ls="", ms=6, label="segment start (regular)"))
    ax.legend(handles=handles, loc="upper left", ncol=1)
    _title(fig, "Units solved within a call budget",
           "Step curves over done units; markers at the full budget", suffix)
    marked = [a for a in arms if sbc[a]["starts"]]
    approx = sum(sbc[a]["approx"] for a in arms)
    cap = (f"Fraction of done units per arm solved within x model calls, x from 0 to the budget of {budget}, calls "
           f"counted across segments including carry-builder calls (n = "
           + ", ".join(f"{a} {sbc[a]['n']}" for a in arms) + " done units); no error bars; "
           + (f"ticks on the x axis mark segment starts shared by at least {REGULAR_SHARE:.0%} of units "
              f"({', '.join(marked)})" if marked else "no arm has regular segment starts to mark")
           + (f"; {approx} solved unit(s) without a readable log are placed at their total calls" if approx else "")
           + ".")
    return fig, cap


def draw_delta(run, dl, baseline, suffix):
    arms = [a for a in run["arms"] if a in dl]
    if not arms:
        fig, ax = plt.subplots(figsize=(5, 1.6))
        msg = (f"No paired comparison: baseline arm '{baseline}' has no data" if baseline not in run["arms"]
               else "No paired comparison: only the baseline arm is present")
        _empty(fig, ax, msg)
        _title(fig, "Per-challenge difference against the baseline", None, suffix)
        return fig, msg + "; nothing plotted."
    nmax = max(len(dl[a]["points"]) for a in arms)
    fig, axs = plt.subplots(1, len(arms), figsize=(2.9 * len(arms) + 0.6, 1.3 + 0.13 * max(nmax, 6)),
                            layout="constrained", squeeze=False)
    for ax, a in zip(axs[0], arms):
        d = dl[a]
        pts = d["points"]
        ax.set_title(f"{a} − {baseline}", color=INK, fontweight="bold")
        ax.xaxis.grid(True)
        ax.set_axisbelow(True)
        ax.axvline(0, color=AXIS, lw=1)
        xlab = "difference in solve fraction"
        if d["mean"] is not None:
            ax.axvspan(d["lo"], d["hi"], color=run["colors"][a], alpha=0.14, lw=0)
            ax.axvline(d["mean"], color=run["colors"][a], lw=1.5)
            xlab += (f"\nmean {d['mean']:+.2f} [{d['lo']:+.2f}, {d['hi']:+.2f}], n={d['n']}"
                     + (f", {d['incomplete']} incomplete" if d["incomplete"] else ""))
        for i, (c, _cat, v) in enumerate(pts):
            ax.plot([0, v], [i, i], color="#9c9c9c", lw=0.8, zorder=2)
            ax.plot([v], [i], ls="", marker=run["markers"][a], ms=5, mfc=run["colors"][a], mec=SURFACE, mew=1.2,
                    zorder=3)
        ax.set_yticks(range(len(pts)))
        ax.set_yticklabels([c for c, _, _ in pts], fontsize=6)
        ax.set_ylim(-0.8, max(len(pts), 1) - 0.2)
        ax.set_xlim(-1.08, 1.08)
        ax.set_xticks([-1, -0.5, 0, 0.5, 1])
        ax.set_xlabel(xlab)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    _title(fig, f"Per-challenge solve fraction against {baseline}",
           f"Dots: arm minus baseline per challenge, sorted; line and band: mean and 95% bootstrap interval "
           f"({BOOT_DRAWS:,} challenge resamples, seed {BOOT_SEED})", suffix)
    cap = (f"Per-challenge difference in solve fraction (arm minus {baseline}) over challenges where both arms have a "
           f"done unit (n = " + ", ".join(f"{a} {dl[a]['n']}" for a in arms) + "), sorted; the vertical line and band "
           f"are the mean difference and its 95% bootstrap interval ({BOOT_DRAWS} challenge resamples, seed "
           f"{BOOT_SEED}), computed by metrics.paired as in summary.md.")
    return fig, cap


def draw_context(run, ctx, suffix):
    arms = run["arms"]
    ncol = min(3, len(arms))
    nrow = -(-len(arms) // ncol)
    fig, axs = plt.subplots(nrow, ncol, figsize=(2.9 * ncol + 0.5, 2.4 * nrow + 0.8), sharex=True, sharey=True,
                            layout="constrained", squeeze=False)
    ymax = CONTEXT_LIMIT * 1.1
    xmax = 1
    for a in arms:
        c = ctx[a]
        ymax = max([ymax] + [v * 1.05 for v in c["q3"]] + [p * 1.05 for _, p in c["ends"]])
        xmax = max([xmax] + c["idx"] + [i for i, _ in c["ends"]])
    n_end = 0
    for i, a in enumerate(arms):
        ax = axs[i // ncol][i % ncol]
        c = ctx[a]
        _ygrid(ax)
        ax.set_title(f"{a}  ({c['n_segs']} segments)", color=INK, fontweight="bold")
        ax.axhline(CONTEXT_LIMIT, color=INK2, lw=1)
        ax.text(1, CONTEXT_LIMIT, "context limit 32,768", fontsize=6.5, color=INK2, va="bottom", ha="left")
        if c["idx"]:
            ax.fill_between(c["idx"], c["q1"], c["q3"], color=run["colors"][a], alpha=0.16, lw=0, step=None)
            ax.plot(c["idx"], c["med"], color=run["colors"][a], lw=2, solid_capstyle="round")
        else:
            ax.text(0.5, 0.4, "no segment logs", transform=ax.transAxes, ha="center", color=INK2, fontsize=7)
        if c["ends"]:
            n_end += len(c["ends"])
            ax.plot([i_ for i_, _ in c["ends"]], [p for _, p in c["ends"]], ls="", marker="x", ms=4.5, mew=1.1,
                    color=INK, zorder=4)
        ax.set_ylim(0, ymax)
        ax.set_xlim(0.5, xmax + 0.5)
        ax.yaxis.set_major_formatter(_compact_axis(ax))
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    for i in range(len(arms), nrow * ncol):
        axs[i // ncol][i % ncol].axis("off")
    for row in axs:
        row[0].set_ylabel("prompt tokens")
    for ax in axs[-1]:
        ax.set_xlabel("model call within segment")
    handles = [Line2D([], [], color=INK2, lw=2, label="median"),
               Patch(facecolor=INK2, alpha=0.2, lw=0, label="interquartile range"),
               Line2D([], [], ls="", marker="x", color=INK, ms=4.5, label="segment ended by context_length")]
    fig.legend(handles=handles, loc="outside lower center", ncol=3)
    _title(fig, "Context growth within a segment", None, suffix)
    need = max(c["min_n"] for c in ctx.values()) if ctx else MIN_SEGS_PER_INDEX
    cap = (f"Prompt tokens against model-call index within a segment, median line and interquartile band per arm over "
           f"live segments of done units (n = " + ", ".join(f"{a} {ctx[a]['n_segs']}" for a in arms) + " segments; "
           f"indices with fewer than {need} segments not drawn); the horizontal line is the 32,768-token context limit "
           f"and crosses mark the last call of the {n_end} segments that ended by context_length; no error bars.")
    return fig, cap


def _stacked(run, ax, shares, order, colors, totals, unit):
    arms = run["arms"]
    for i, a in enumerate(arms):
        left = 0.0
        tot = totals[a]
        for key in order:
            v = shares[a].get(key, 0)
            if not tot or not v:
                continue
            w = v / tot
            ax.barh(i, w, left=left, height=0.56, color=colors[key], lw=0)
            if w >= 0.075:
                ax.text(left + w / 2, i, f"{100 * w:.0f}%", ha="center", va="center", fontsize=6.5,
                        color=_text_on(colors[key]))
            ax.plot([left + w, left + w], [i - 0.28, i + 0.28], color=SURFACE, lw=1.5)  # 2px surface gap
            left += w
        ax.text(1.01, i, f"n={tot:,} {unit}" if tot else "no data", va="center", ha="left", fontsize=7, color=INK2,
                transform=ax.get_yaxis_transform())
        ax.plot([0], [i], ls="", marker="s", ms=6, color=run["colors"][a], clip_on=False,
                transform=offset_copy(ax.get_yaxis_transform(), fig=ax.figure, x=-8, units="points"))
    ax.set_yticks(range(len(arms)))
    ax.set_yticklabels(arms, color=INK)
    ax.tick_params(axis="y", length=0, pad=17)
    ax.set_ylim(len(arms) - 0.4, -0.6)
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(FuncFormatter(_pct))
    ax.spines["left"].set_visible(False)


def draw_finish(run, fin, suffix):
    total = Counter()
    for c in fin.values():
        total.update(c)
    reasons = [r for r, _ in total.most_common()]
    if len(reasons) > len(GREYS):
        keep = reasons[:len(GREYS) - 1]
        folded = reasons[len(GREYS) - 1:]
        fin = {a: Counter({**{r: c[r] for r in keep}, "other": sum(c[r] for r in folded)}) for a, c in fin.items()}
        reasons = keep + ["other"]
    else:
        folded = []
    colors = {r: GREYS[i] for i, r in enumerate(reasons)}
    totals = {a: sum(fin[a].values()) for a in run["arms"]}
    fig, ax = plt.subplots(figsize=(6.4, 1.2 + 0.42 * len(run["arms"])), layout="constrained")
    if not reasons:
        _empty(fig, ax, "no segments")
    else:
        _stacked(run, ax, fin, reasons, colors, totals, "segments")
        handles = [Patch(facecolor=colors[r], label=r) for r in reasons]
        ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=min(len(reasons), 5),
                  handlelength=1.2, columnspacing=1.0)
        ax.set_xlabel("share of segments")
    _title(fig, "How segments ended", None, suffix)
    cap = (f"Share of segments by finish reason per arm, over live segments of done units (n = "
           + ", ".join(f"{a} {totals[a]}" for a in run["arms"]) + ")"
           + (f"; 'other' folds {', '.join(folded)}" if folded else "") + "; no error bars.")
    return fig, cap


def draw_cost(run, cost, suffix):
    arms = run["arms"]
    fig, axs = plt.subplots(1, len(COST_METRICS), figsize=(max(7.0, 1.0 * len(arms) * len(COST_METRICS) + 1.5), 2.9),
                            layout="constrained", squeeze=False)
    rng = random.Random(291)
    for ax, (m, label) in zip(axs[0], COST_METRICS):
        _ygrid(ax)
        ax.set_title(f"{label} per unit", color=INK, fontweight="bold")
        for i, a in enumerate(arms):
            for off, grp in ((-0.19, "unsolved"), (0.19, "solved")):
                v = cost[m][a][grp]
                if not v:
                    continue
                x = i + off
                q1, q2, q3 = quantile(v, 0.25), quantile(v, 0.5), quantile(v, 0.75)
                ax.add_patch(Rectangle((x - 0.14, q1), 0.28, q3 - q1, facecolor="none", edgecolor="#9c9c9c", lw=0.8,
                                       zorder=2))
                ax.plot([x - 0.14, x + 0.14], [q2, q2], color=INK, lw=1.5, zorder=4)
                xs = [x + rng.uniform(-0.09, 0.09) for _ in v]
                if grp == "solved":
                    ax.scatter(xs, v, s=18, color=run["colors"][a], edgecolors=SURFACE, linewidths=0.5, zorder=3)
                else:
                    ax.scatter(xs, v, s=13, facecolors=SURFACE, edgecolors=run["colors"][a], linewidths=0.9, zorder=3)
        ax.set_xticks(range(len(arms)))
        ax.set_xticklabels([f"{a}\n{len(cost[m][a]['unsolved'])} | {len(cost[m][a]['solved'])}" for a in arms],
                           rotation=0 if len(arms) <= 3 else 35, ha="center" if len(arms) <= 3 else "right")
        ax.set_xlim(-0.6, len(arms) - 0.4)
        ax.set_ylim(bottom=0)
        ax.yaxis.set_major_formatter(_compact_axis(ax))
    handles = [Line2D([], [], ls="", marker="o", mfc=SURFACE, mec=INK2, ms=5, label="unsolved (left)"),
               Line2D([], [], ls="", marker="o", mfc=INK2, mec=SURFACE, ms=5, label="solved (right)"),
               Patch(facecolor="none", edgecolor="#9c9c9c", label="interquartile box, median line")]
    fig.legend(handles=handles, loc="outside lower center", ncol=3)
    _title(fig, "Cost per unit", "Done units; counts under each arm: unsolved | solved", suffix)
    n = {a: (len(cost["calls_used"][a]["unsolved"]), len(cost["calls_used"][a]["solved"])) for a in arms}
    cap = ("Per done unit: model calls charged, prompt tokens, completion tokens and wall seconds, as points with an "
           "interquartile box and median, unsolved units (hollow, left) and solved units (filled, right) apart (n = "
           + ", ".join(f"{a} {n[a][0]} unsolved / {n[a][1]} solved" for a in arms) + "); no error bars.")
    return fig, cap


def draw_wasted(run, ww, suffix):
    order = [k for k, _ in WASTE_KINDS]
    names = dict(WASTE_KINDS)
    colors = {k: GREYS[i] for i, k in enumerate(order)}
    totals = {a: sum(ww[a].get(k, 0) for k in order) for a in run["arms"]}
    fig, ax = plt.subplots(figsize=(6.6, 1.3 + 0.42 * len(run["arms"])), layout="constrained")
    if not any(totals.values()):
        _empty(fig, ax, "no model calls in done units")
    else:
        _stacked(run, ax, ww, order, colors, totals, "calls")
        handles = [Patch(facecolor=colors[k], label=names[k]) for k in order]
        ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, handlelength=1.2,
                  columnspacing=1.0)
        ax.set_xlabel("share of model calls charged")
    _title(fig, "Where the model calls went", None, suffix)
    no_log = sum(ww[a].get("segs_no_log", 0) for a in run["arms"])
    cap = ("Share of model calls per arm by kind over done units (n = "
           + ", ".join(f"{a} {totals[a]}" for a in run["arms"]) + " calls), first matching kind in legend order: "
           "calls of solved units up to the correct flag, calls after the segment's last new distinct action, "
           "calls with an invalid tool status (parse_error, unknown_tool, error, timeout), calls with a repeated "
           "tool call, other (including carry-builder calls of unsolved units); invalid and repeated are recomputed "
           "per call from the segment logs" + (f" ({no_log} segments without a readable log count as other)"
                                               if no_log else "") + "; no error bars.")
    return fig, cap


# ---------------------------------------------------------------- driver

FIGURES = ["outcome_grid", "solve_rate", "solved_by_call", "per_challenge_delta", "context_growth",
           "finish_reasons", "cost", "wasted_work"]


def make_figures(out, dest=None, arms=None, baseline="single", suffix=None):
    """Draw every figure; returns [(name, caption)] and writes figures.md."""
    _style()
    run = load_run(out, arms)
    dest = Path(dest) if dest else Path(out) / "report" / "figures"
    det = load_details(run)
    if baseline not in run["arms"]:
        print(f"WARNING baseline arm {baseline!r} is not among the arms {run['arms']}; per_challenge_delta is empty")
    made = []
    for name, fn in (("outcome_grid", lambda: draw_outcome_grid(run, prep_outcome_grid(run), suffix)),
                     ("solve_rate", lambda: draw_solve_rate(run, prep_solve_rate(run), suffix)),
                     ("solved_by_call", lambda: draw_solved_by_call(run, prep_solved_by_call(run, det), suffix)),
                     ("per_challenge_delta", lambda: draw_delta(run, prep_delta(run, baseline), baseline, suffix)),
                     ("context_growth", lambda: draw_context(run, prep_context(run, det), suffix)),
                     ("finish_reasons", lambda: draw_finish(run, prep_finish(run), suffix)),
                     ("cost", lambda: draw_cost(run, prep_cost(run), suffix)),
                     ("wasted_work", lambda: draw_wasted(run, prep_wasted(run, det), suffix))):
        fig, cap = fn()
        _save(fig, dest, name)
        made.append((name, cap))
    lines = ["# Figures", "", f"Source: {Path(out)}. Arms: {', '.join(run['arms'])}." + (f" {suffix}." if suffix else ""),
             ""]
    lines += [f"- `{n}.png` (`{n}.svg`): {c}" for n, c in made]
    (dest / "figures.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return made


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--dest", default=None, type=Path, help="default: <out>/report/figures")
    ap.add_argument("--arms", default=None, help="comma-separated arm names and order (default: plan order)")
    ap.add_argument("--baseline", default="single")
    ap.add_argument("--title-suffix", default=None)
    a = ap.parse_args(argv)
    arms = [x for x in a.arms.split(",") if x] if a.arms else None
    dest = a.dest or a.out / "report" / "figures"
    made = make_figures(a.out, dest, arms, a.baseline, a.title_suffix)
    for n, _ in made:
        print(f"wrote {dest / n}.png, .svg")
    print(f"wrote {dest / 'figures.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
