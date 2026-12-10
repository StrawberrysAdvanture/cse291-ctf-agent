#!/usr/bin/env python3
"""Rerun (32768-token window) next to the original runs (8000), from scripts/run_report.py's counters.
Usage: compare.py  (run from the repository root)"""
import sys, json
from collections import Counter
sys.path.insert(0, "scripts"); import run_report as rr
R = "logs/runs/"
COLS = [("control 8000", R + "20261209-143638-guidance-vs-m3-phase1dev/logs/Qwen7B_Memory_M3_facts"),
        ("control 32768", R + "Jackie_rerun/logs/Qwen7B_Memory_M3_facts"),
        ("guidance v1 8000", R + "20261209-143638-guidance-vs-m3-phase1dev/logs/Qwen7B_Memory_M3_facts_guidance"),
        ("guidance v2 8000", R + "20261209-154453-guidance-v2-phase1dev/logs/Qwen7B_Memory_M3_facts_guidance"),
        ("guidance 32768", R + "Jackie_rerun/logs/Qwen7B_Memory_M3_facts_guidance")]
S = {}; P = {}
for name, d in COLS:
    t = Counter(); P[name] = {}
    for ch, log in rr.load_logs(d).items():
        s = rr.mistake_stats(log); t.update(s)
        reg = sum(v for k, v in s.items() if k.startswith("outcome_"))
        replies = sum(1 for m in rr.messages(log) if m.get("role") == "assistant")
        nt = (log.get("no_tool_call") or {}).get("count", 0); rt = log.get("runtime") or {}; pt = log.get("prompt_tokens") or [0]
        t.update(n=1, replies=replies, no_tool=nt, solved=int(bool(log.get("solved"))), wall=rt.get("total", 0), tools=rt.get("tools", 0),
                 psum=sum(pt), pn=len(pt)); t["pmax"] = max(t["pmax"], max(pt)); t["fin_" + str(log.get("finish_reason"))] += 1
        P[name][ch] = f"{'**solved** ' if log.get('solved') else ''}{s['outcome_ok']}/{reg}, {nt}, {s['repeats']}"
    S[name] = t
reg = lambda s: sum(v for k, v in s.items() if k.startswith("outcome_"))
p = lambda a, b: f"{a} ({100 * a / b:.1f}%)" if b else f"{a} (–)"
names = [n for n, _ in COLS]
def row(label, fn): print(f"| {label} | " + " | ".join(str(fn(S[n])) for n in names) + " |")
print("| Metric | " + " | ".join(names) + " |"); print("|---|" + "---|" * len(names))
row("Challenges", lambda s: s["n"]); row("Solved", lambda s: s["solved"])
row("Finish: max_rounds / solved / other", lambda s: f"{s['fin_max_rounds']} / {s['fin_solved']} / {s['n'] - s['fin_max_rounds'] - s['fin_solved']}")
row("Model replies", lambda s: s["replies"]); row("Replies with no tool call", lambda s: p(s["no_tool"], s["replies"]))
row("`<invoke>` blocks", lambda s: s["raw_invokes"]); row("Registered calls (parse rate)", lambda s: p(reg(s), s["raw_invokes"]))
row("Rejected by the harness", lambda s: p(s["outcome_error"], reg(s)))
row("&nbsp;&nbsp;function not found (Ghidra)", lambda s: s["error_function_not_found"])
row("&nbsp;&nbsp;file or tool unavailable", lambda s: s["error_tool_unavailable"])
row("Timed out", lambda s: p(s["outcome_timeout"], reg(s))); row("Ran, non-zero exit", lambda s: p(s["outcome_failed"], reg(s)))
row("Ran, empty output", lambda s: p(s["outcome_empty"], reg(s))); row("Wrong flag", lambda s: p(s["outcome_wrong_flag"], reg(s)))
row("**Productive calls**", lambda s: p(s["outcome_ok"], reg(s)))
row("Productive calls per model reply", lambda s: f"{s['outcome_ok'] / s['replies']:.3f}")
row("Repeated calls", lambda s: p(s["repeats"], reg(s))); row("Repeats with identical output", lambda s: p(s["repeats_identical"], s["repeats"]))
row("Repeats after a non-productive result", lambda s: p(s["repeats_after_failure"], s["repeats"]))
row("New calls", lambda s: p(s["new_calls"], reg(s))); row("Challenges with a loop", lambda s: s["looped"])
row("Made-up tool output in a call", lambda s: s["fabricated_output"])
row("check_flag calls / placeholder", lambda s: f"{s['flag_checks']} / {s['placeholder_flags']}")
row("Mean prompt tokens per model call", lambda s: f"{s['psum'] / s['pn']:.0f}"); row("Largest prompt (tokens)", lambda s: s["pmax"])
row("Wall time per challenge (s)", lambda s: f"{s['wall'] / s['n']:.0f}"); row("Tool time per challenge (s)", lambda s: f"{s['tools'] / s['n']:.1f}")
print(); print("Per challenge: productive/registered calls, replies with no tool call, repeats"); print()
print("| Challenge | " + " | ".join(names) + " |"); print("|---|" + "---|" * len(names))
for ch in sorted(set().union(*[set(v) for v in P.values()])): print(f"| {ch} | " + " | ".join(P[n].get(ch, "no log") for n in names) + " |")
