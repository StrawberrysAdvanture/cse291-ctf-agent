"""Tests for experiments.figures on a fabricated output directory.

make_run() writes a run_matrix output directory in the real file formats (plan.yaml,
challenges.txt, unit.json, seg<i>.json with messages, model_calls and tool_calls_log,
plus a benchmark dataset with challenge.json flags) and runs experiments.metrics on it,
so the CSVs the figures read come from the real report code.
"""
import json
import random
from pathlib import Path

import pytest
import yaml

from experiments import figures as F
from experiments import metrics as M

CATS = ["crypto", "forensics", "pwn", "rev"]
# name, segment_calls, max_segments, carry, solve chance per segment
ARMS = [("single", 24, 1, "none", 0.35), ("retry", 8, 3, "none", 0.2), ("restart", 8, None, "facts", 0.25)]
BUDGET, K, MIN_SEG = 24, 3, 4


def _log(rng, chal, flag, n, solve_at, reason, k):
    msgs = [{"role": "system", "content": "You solve CTF challenges."}, {"role": "user", "content": f"Solve {chal}."}]
    tcl, mcs = [], []
    seen = set()
    rounds = solve_at or n
    for r in range(1, rounds + 1):
        tcs = []
        cmd = f"cmd{rng.randint(0, 5)}"
        tcs.append(("run_command", {"command": cmd}, cmd))
        if solve_at == r:
            tcs.append(("check_flag", {"flag": flag}, None))
        assistant = {"role": "assistant", "content": "", "tool_calls": []}
        tool_msgs = []
        for j, (name, args, cmd_) in enumerate(tcs):
            cid = f"{chal}-s{k}-r{r}-{j}"
            assistant["tool_calls"].append({"id": cid, "type": "function",
                                            "function": {"name": name, "arguments": json.dumps(args)}})
            status = "ok"
            if name == "run_command" and rng.random() < 0.12:
                status = rng.choice(["parse_error", "error", "timeout"])
            key = (name, json.dumps(args, sort_keys=True))
            rep = key in seen
            seen.add(key)
            tcl.append({"round": r, "name": name, "id": cid, "seconds": 0.05, "status": status, "returncode": 0,
                        "timed_out": status == "timeout", "repeat": rep, "identical_repeat": rep, "command": cmd_,
                        "flag": args.get("flag"), "correct": True if name == "check_flag" else None})
            tool_msgs.append({"role": "tool", "tool_call_id": cid, "name": name,
                              "content": json.dumps({"stdout": "out", "stderr": "", "returncode": 0})})
        msgs.append(assistant)
        msgs += tool_msgs
        grow = 2600 if reason == "context_length" else 900
        mcs.append({"started": 0.0, "seconds": 2.0 + rng.random(), "prompt_tokens": min(32000, 900 + grow * (r - 1)
                                                                                       + rng.randint(0, 300)),
                    "completion_tokens": 150 + rng.randint(0, 100),
                    "finish_reason": "tool_calls", "tool_calls": len(tcs)})
    return {"messages": msgs, "challenge": {"name": chal}, "solved": bool(solve_at), "rounds": rounds,
            "finish_reason": "solved" if solve_at else reason, "tool_calls_log": tcl, "model_calls": mcs,
            "budget": {"model_call_budget": n, "model_calls_used": rounds}, "runtime": {"model": 2.0 * rounds,
                                                                                      "tools": 0.05 * len(tcl)},
            "no_tool_call": {"count": 0}}


def _unit(rng, udir, arm, chal, cat, attempt, flag, seg_calls, max_segs, carry, p, error=False):
    remaining, segs, carries, logs = BUDGET, [], [], 0
    solved, solved_seg, carry_calls, k = False, None, 0, 0
    stop = None
    if error:
        for k in range(3):
            segs.append({"index": k, "calls_budget": seg_calls, "calls_used": 0, "finish_reason": None,
                         "solved": False, "crashed": True, "crash_reason": "log missing", "logfile": f"seg{k}.json"})
        stop = "crashes"
    while not error:
        if solved:
            stop = "solved"
            break
        if remaining < MIN_SEG:
            stop = "budget"
            break
        if max_segs is not None and logs >= max_segs:
            stop = "max_segments"
            break
        n = min(seg_calls, remaining)
        if carry != "none" and logs:
            remaining -= 1
            carry_calls += 1
            carries.append({"before_segment": k, "model_calls": 1, "chars": 300, "stats": {}})
            (udir / f"seg{k}.carry.txt").write_text("facts so far", encoding="utf-8")
            n = min(n, remaining)
            if n < MIN_SEG:
                stop = "budget_after_carry"
                break
        solve_at = rng.randint(1, n) if rng.random() < p else None
        reason = rng.choice(["max_rounds", "max_rounds", "context_length", "stuck"])
        log = _log(rng, chal, flag, n, solve_at, reason, k)
        (udir / f"seg{k}.json").write_text(json.dumps(log), encoding="utf-8")
        pts = [c["prompt_tokens"] for c in log["model_calls"]]
        segs.append({"index": k, "calls_budget": n, "calls_used": log["rounds"], "finish_reason": log["finish_reason"],
                     "solved": bool(solve_at), "loop_solved": bool(solve_at), "wall_s": 3.0 * log["rounds"],
                     "model_s": 2.0 * log["rounds"], "tool_s": 0.1 * log["rounds"], "prompt_tokens_sum": sum(pts),
                     "completion_tokens_sum": sum(c["completion_tokens"] for c in log["model_calls"]),
                     "max_prompt_tokens": max(pts), "crashed": False, "logfile": f"seg{k}.json", "returncode": 0,
                     "killed_at_wall": False, "carry_chars": 300 if carries else 0, "calls_source": "rounds",
                     "calls_logged": len(pts), "over_budget": False})
        remaining -= log["rounds"]
        logs += 1
        if solve_at:
            solved, solved_seg = True, k
        k += 1
    calls_used = sum(s["calls_used"] for s in segs if not s["crashed"]) + carry_calls
    unit = {"arm": arm, "challenge": chal, "category": cat, "attempt": attempt, "status": "error" if error else "done",
            "stop_reason": stop, "error": None, "solved": solved, "solved_segment": solved_seg,
            "calls_used": calls_used, "calls_budget": BUDGET, "carry_calls": carry_calls, "carries": carries,
            "crashes": 3 if error else 0, "zero_call_segments": 0, "over_budget": False, "segments": segs,
            "wall_s": 3.0 * calls_used, "started": 0.0, "ended": 1.0}
    (udir / "unit.json").write_text(json.dumps(unit, indent=1), encoding="utf-8")


def make_run(root, arms=ARMS, n_chal=12, k=K, drop=(), errors=(), partial=(), seed=291):
    """Fabricated output directory (default 3 arms, 12 challenges in 4 categories, 3 attempts),
    with metrics run on it. drop: (arm, challenge index, attempt) with no unit directory;
    partial: a unit directory with seg0.json but no unit.json (still running);
    errors: units with status "error". Returns the output directory."""
    rng = random.Random(seed)
    root = Path(root)
    out, bench = root / "out", root / "bench"
    chals = [f"c{i:02d}-{CATS[i % 4]}" for i in range(n_chal)]
    ds = {}
    for c in chals:
        ds[c] = {"category": c.split("-")[1], "path": f"chals/{c}"}
        (bench / "chals" / c).mkdir(parents=True)
        (bench / "chals" / c / "challenge.json").write_text(json.dumps({"flag": f"flag{{{c}_x}}"}), encoding="utf-8")
    (bench / "dataset.json").write_text(json.dumps(ds), encoding="utf-8")
    out.mkdir(parents=True)
    plan = {"dataset": str(bench / "dataset.json"), "challenges": "x.txt", "attempts": k, "budget_calls": BUDGET,
            "segment_wall_s": 900, "min_segment_calls": MIN_SEG,
            "arms": [{"name": a, "config": "c.yaml", "segment_calls": sc, "max_segments": ms, "carry": cr}
                     for a, sc, ms, cr, _ in arms]}
    (out / "plan.yaml").write_text(yaml.safe_dump(plan, sort_keys=False), encoding="utf-8")
    (out / "challenges.txt").write_text("\n".join(chals) + "\n", encoding="utf-8")
    for arm, sc, ms, cr, p in arms:
        for ci, c in enumerate(chals):
            pc = min(0.95, p * [0.3, 1.0, 1.6, 2.2][ci % 4])
            for a in range(k):
                if (arm, ci, a) in drop:
                    continue
                udir = out / "units" / arm / c / f"a{a}"
                udir.mkdir(parents=True)
                if (arm, ci, a) in partial:
                    (udir / "seg0.json").write_text(json.dumps(_log(rng, c, "x", 4, None, "max_rounds", 0)))
                    continue
                _unit(rng, udir, arm, c, c.split("-")[1], a, f"flag{{{c}_x}}", sc, ms, cr, pc,
                      error=(arm, ci, a) in errors)
    assert M.main(["--out", str(out), "--dataset", str(bench / "dataset.json"), "--baseline", arms[0][0]]) == 0
    return out


@pytest.fixture(scope="module")
def full(tmp_path_factory):
    return make_run(tmp_path_factory.mktemp("full"))


@pytest.fixture(scope="module")
def partial(tmp_path_factory):
    drop = {("restart", ci, a) for ci in range(6, 12) for a in range(3)} | {("retry", 0, 2), ("single", 5, 1)}
    return make_run(tmp_path_factory.mktemp("partial"), drop=drop, partial={("retry", 1, 2), ("single", 2, 0)},
                    errors={("retry", 3, 0)}, seed=7)


def _files_ok(dest, names):
    for n in names:
        for ext in ("png", "svg"):
            f = dest / f"{n}.{ext}"
            assert f.is_file() and f.stat().st_size > 1000, f
    md = (dest / "figures.md").read_text(encoding="utf-8")
    for n in names:
        assert f"`{n}.png`" in md
    assert len([l for l in md.splitlines() if l.startswith("- `")]) == len(names)


def test_all_figures_written(full, tmp_path):
    dest = tmp_path / "figs"
    assert F.main(["--out", str(full), "--dest", str(dest), "--title-suffix", "fabricated, 12 challenges"]) == 0
    _files_ok(dest, F.FIGURES)


def test_arm_order_and_colours_follow_plan(full):
    run = F.load_run(full, ["restart", "single"])
    assert run["arms"] == ["restart", "single"]
    assert run["colors"]["single"] == F.SERIES[0] and run["colors"]["restart"] == F.SERIES[2]
    assert run["k"] == K and len(run["challenges"]) == 12


def test_counts_match_metrics(full):
    run = F.load_run(full)
    det = F.load_details(run)
    sr = F.prep_solve_rate(run)
    for a in run["arms"]:
        us = [u for u in run["units"] if u["arm"] == a and u["status"] == "done"]
        assert sr["all"][a][:2] == (sum(u["solved"] is True for u in us), len(us))
        ww = F.prep_wasted(run, det)[a]
        assert sum(ww[k] for k, _ in F.WASTE_KINDS) == sum(u["calls_used"] for u in us)
        assert ww["segs_no_log"] == 0
        sbc = F.prep_solved_by_call(run, det)[a]
        assert sbc["approx"] == 0 and len(sbc["solve_calls"]) == sum(u["solved"] is True for u in us)
        assert all(0 < c <= BUDGET for c in sbc["solve_calls"])
        assert F.solved_within(sbc, BUDGET) == pytest.approx(sr["all"][a][0] / sr["all"][a][1])
    # single-segment arm: a unit's solve call is its correct round
    sbc = F.prep_solved_by_call(run, det)["single"]
    want = sorted(u["correct_round"] for u in run["units"] if u["arm"] == "single" and u["solved"] is True)
    assert sbc["solve_calls"] == want
    # unsolved fabricated segments use their whole budget: retry starts at 8 and 16, restart after a carry call
    starts = {a: v["starts"] for a, v in F.prep_solved_by_call(run, det).items()}
    assert starts == {"single": [], "retry": [8, 16], "restart": [9, 18]}
    dl = F.prep_delta(run, "single")
    assert set(dl) == {"retry", "restart"}
    for a, d in dl.items():
        p = M.paired(run["pc"], a, "single", K)
        assert d["mean"] == pytest.approx(p["mean_diff"]) and d["n"] == 12
        assert d["mean"] == pytest.approx(sum(v for _, _, v in d["points"]) / len(d["points"]))
    ctx = F.prep_context(run, det)
    for a in run["arms"]:
        assert ctx[a]["idx"][0] == 1 and all(q1 <= m <= q3 for q1, m, q3 in zip(ctx[a]["q1"], ctx[a]["med"], ctx[a]["q3"]))
    fin = F.prep_finish(run)
    assert sum(sum(c.values()) for c in fin.values()) == len(F.live_segments(run))


def test_missing_units_are_not_unsolved(partial, tmp_path):
    run = F.load_run(partial)
    grid = {r["challenge"]: r for r in F.prep_outcome_grid(run)}
    # restart has no units on challenges 6-11: every attempt is missing, none unsolved
    for ci in range(6, 12):
        c = f"c{ci:02d}-{CATS[ci % 4]}"
        assert grid[c]["cells"]["restart"] == ["missing"] * K
    assert grid["c00-crypto"]["cells"]["retry"][2] == "missing"
    assert grid["c01-forensics"]["cells"]["retry"][2] == "missing"   # unit.json not written yet
    assert grid["c02-pwn"]["cells"]["single"][0] == "missing"
    assert grid["c03-rev"]["cells"]["retry"][0] == "error"
    sr = F.prep_solve_rate(run)
    n_done = {a: sum(1 for u in run["units"] if u["arm"] == a and u["status"] == "done") for a in run["arms"]}
    assert sr["all"]["restart"][1] == n_done["restart"] == 6 * K
    assert sr["all"]["retry"][1] == 12 * K - 3
    assert sr["all"]["single"][1] == 12 * K - 2
    sbc = F.prep_solved_by_call(run, F.load_details(run))
    assert sbc["restart"]["n"] == 6 * K
    dl = F.prep_delta(run, "single")
    assert dl["restart"]["n"] == 6          # only challenges where both arms have a done unit
    dest = tmp_path / "figs"
    F.make_figures(partial, dest, None, "single", "partial")
    _files_ok(dest, F.FIGURES)


def test_single_arm_and_missing_baseline(partial, tmp_path):
    dest = tmp_path / "one"
    made = F.make_figures(partial, dest, ["retry"], "single", None)
    _files_ok(dest, F.FIGURES)
    assert "No paired comparison" in dict(made)["per_challenge_delta"]
    assert F.load_run(partial, ["retry"])["colors"]["retry"] == F.SERIES[1]


def test_unknown_arm_is_all_missing(full, tmp_path):
    run = F.load_run(full, ["single", "nosuch"])
    rows = F.prep_outcome_grid(run)
    assert all(r["cells"]["nosuch"] == ["missing"] * K for r in rows)
    assert F.prep_solve_rate(run)["all"]["nosuch"][1] == 0
    F.make_figures(full, tmp_path / "x", ["single", "nosuch"], "single", None)
