"""Per-arm unit durations of a finished or running matrix job, and an estimate of the time one
replicate of another arm set would take on the same server at the same concurrency.

usage: python timing.py <job out directory> <concurrency>
Reads only unit.json files (no transcripts, no flags).
"""
import glob
import json
import os
import statistics
import sys
import time

out, conc = sys.argv[1], int(sys.argv[2])
units = []
for p in glob.glob(os.path.join(out, "units", "*", "*", "a*", "unit.json")):
    try:
        u = json.load(open(p))
    except Exception:
        continue
    if u.get("status") != "done":
        continue
    segs = u.get("segments") or []
    units.append({
        "arm": u["arm"], "attempt": u["attempt"], "wall": u["wall_s"],
        "started": u["started"], "ended": u["ended"],
        "model": sum(s.get("model_s") or 0 for s in segs),
        "tool": sum(s.get("tool_s") or 0 for s in segs),
        "prompt": sum(s.get("prompt_tokens_sum") or 0 for s in segs),
        "completion": sum(s.get("completion_tokens_sum") or 0 for s in segs),
        "calls": u.get("calls_used") or 0,
    })
print("units read:", len(units))
arms = sorted({u["arm"] for u in units})
reps = sorted({u["attempt"] for u in units})
print("\nreplicates: first start, last end, span in minutes, units, sum of unit wall / concurrency in minutes")
for r in reps:
    us = [u for u in units if u["attempt"] == r]
    s, e = min(u["started"] for u in us), max(u["ended"] for u in us)
    print("  a%d  %s  %s  span %6.1f  units %4d  wall/conc %6.1f" % (
        r, time.strftime("%H:%M:%S", time.gmtime(s)), time.strftime("%H:%M:%S", time.gmtime(e)),
        (e - s) / 60, len(us), sum(u["wall"] for u in us) / conc / 60))
print("\nper arm, per replicate: units, mean wall s, mean model s, mean tool s, mean calls, mean prompt tokens, mean completion tokens")
mean_wall = {}
for a in arms:
    for r in reps:
        us = [u for u in units if u["arm"] == a and u["attempt"] == r]
        if not us:
            continue
        m = lambda k: statistics.mean(u[k] for u in us)
        print("  %-28s a%d  n %3d  wall %7.1f  model %7.1f  tool %6.1f  calls %5.1f  prompt %8.0f  completion %6.0f" % (
            a, r, len(us), m("wall"), m("model"), m("tool"), m("calls"), m("prompt"), m("completion")))
    whole = [u for u in units if u["arm"] == a and u["attempt"] in (0, 1)]
    if whole:
        mean_wall[a] = statistics.mean(u["wall"] for u in whole)
print("\nmean unit wall over replicates a0 and a1, seconds:")
for a in arms:
    if a in mean_wall:
        print("  %-28s %7.1f" % (a, mean_wall[a]))
# The second comparison's arms, each matched to the arm of this job that is closest in shape.
analog = {
    "retry": "retry",
    "retry_pool": "retry_cases_others",          # a text in every segment, the first included
    "retry_pool_history": "retry_cases_others",
    "retry_skills": "retry_lessons",
    "retry_team_notes": "retry_lessons",
    "single_team_harness": "single",
    "single_team_memory": "single",
}
if all(v in mean_wall for v in analog.values()):
    n_chal = len({(u["arm"], u["attempt"]) for u in units}) and 59
    total = sum(mean_wall[v] for v in analog.values()) * n_chal
    print("\nestimate for one replicate of the seven-arm set: %.1f minutes at concurrency %d" % (total / conc / 60, conc))
    for lo, hi in ((0.9, 1.1), (0.85, 1.15)):
        print("  with unit cost between %.0f%% and %.0f%% of that: %.1f to %.1f minutes" % (
            lo * 100, hi * 100, total * lo / conc / 60, total * hi / conc / 60))
