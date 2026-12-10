#!/usr/bin/env python3
"""Side-by-side table of the arms of this run, from scripts/run_report.py's own counters
(the "Mistakes" metrics) plus counts specific to the three changes. Usage: compare.py RUN_DIR"""
import json, re, sys, statistics
from collections import Counter
from pathlib import Path
RUN = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(RUN.parents[2] / "scripts"))
import run_report as rr

ARMS = ["control", "callfmt", "pyrun", "all"]
INLINE = re.compile(r"\bpython3?\s+-c\b|\bpython3?\s+-?\s*<<|\bpython3?\s*<<")
MIMIC = re.compile(r"Tool call:\s*\w+\(|^\s*(run_command|check_flag|createfile|python_run)\(", re.M)
QUOTING = re.compile(r"SyntaxError|unexpected EOF|unterminated|syntax error near|unexpected token|"
                     r"IndentationError|EOL while scanning|here-document", re.I)

def arm_stats(arm):
    logs = rr.load_logs(RUN / "logs" / arm)
    t = Counter(); per = {}
    for name, log in logs.items():
        s = rr.mistake_stats(log); t.update(s); c = Counter()
        calls = rr.challenge_calls(log)
        for x in calls:
            res = x["result"] or {}
            out = rr.result_outcome(x["name"], res) if x["result"] else "none"
            kind = None
            if x["name"] == "python_run": kind = "pyrun"
            elif x["name"] == "run_command":
                cmd = str((x["arguments"] or {}).get("command", ""))
                if INLINE.search(cmd): kind = "inline"
                elif re.search(r"\bpython3?\s+\S+\.py\b", cmd): kind = "script"
            if kind:
                c[f"py_{kind}"] += 1; c[f"py_{kind}_{'ok' if out == 'ok' else 'bad'}"] += 1
                if out != "ok" and QUOTING.search(str(res.get("stderr") or "")): c[f"py_{kind}_syntax"] += 1
            if x["name"] == "createfile": c["createfile"] += 1
        replies = [m for m in rr.messages(log) if m.get("role") == "assistant"]
        c["replies"] = len(replies)
        c["no_tool"] = (log.get("no_tool_call") or {}).get("count", 0)
        c["mimic_no_tool"] = 0
        c["solved"] = int(bool(log.get("solved")))
        rt = log.get("runtime") or {}
        c["calls"] = len(calls)
        per[name] = dict(c, finish=log.get("finish_reason"), ok=s["outcome_ok"], reg=sum(v for k, v in s.items() if k.startswith("outcome_")),
                         repeats=s["repeats"], loop=s["looped"], wall=rt.get("total", 0), tools=rt.get("tools", 0),
                         prompt_max=max(log.get("prompt_tokens") or [0]), text=s["text_calls"])
        t.update(c); t["wall"] += rt.get("total", 0); t["tool_time"] += rt.get("tools", 0); t["model_time"] += rt.get("model", 0)
        t["prompt_max"] = max(t["prompt_max"], max(log.get("prompt_tokens") or [0]))
        t["prompt_sum"] += sum(log.get("prompt_tokens") or [0]); t["prompt_n"] += len(log.get("prompt_tokens") or [])
        t[f"finish_{log.get('finish_reason')}"] += 1
        t["hints"] += (log.get("guidance") or {}).get("hints_given", 0) if isinstance(log.get("guidance"), dict) else 0
        t["skipped_repeats"] += len((log.get("repeat_detection") or {}).get("skipped", []) or []) if isinstance(log.get("repeat_detection"), dict) else 0
    t["n"] = len(logs)
    return t, per

def p(a, b): return f"{a} ({100 * a / b:.1f}%)" if b else f"{a} (–)"

S = {}; P = {}
for arm in ARMS:
    if (RUN / "logs" / arm).exists(): S[arm], P[arm] = arm_stats(arm)
arms = list(S)
def row(label, fn): print(f"| {label} | " + " | ".join(str(fn(S[a])) for a in arms) + " |")
reg = lambda s: sum(v for k, v in s.items() if k.startswith("outcome_"))
print("| Metric | " + " | ".join(arms) + " |"); print("|---|" + "---|" * len(arms))
row("Challenges with a log", lambda s: s["n"])
row("Solved", lambda s: s["solved"])
row("Finish: max_rounds / solved / other", lambda s: f"{s['finish_max_rounds']} / {s['finish_solved']} / {s['n'] - s['finish_max_rounds'] - s['finish_solved']}")
row("Model replies", lambda s: s["replies"])
row("Replies with no tool call", lambda s: p(s["no_tool"], s["replies"]))
row("`<invoke>` blocks", lambda s: s["raw_invokes"])
row("Calls written as text and run (text_tool_calls)", lambda s: s["text_calls"])
row("Registered calls (parse rate)", lambda s: p(reg(s), s["raw_invokes"] + s["text_calls"]))
row("Registered calls per reply", lambda s: f"{reg(s) / s['replies']:.2f}" if s["replies"] else "–")
row("Rejected by the harness", lambda s: p(s["outcome_error"], reg(s)))
row("Timed out", lambda s: p(s["outcome_timeout"], reg(s)))
row("Ran, non-zero exit", lambda s: p(s["outcome_failed"], reg(s)))
row("Ran, empty output", lambda s: p(s["outcome_empty"], reg(s)))
row("Wrong flag", lambda s: p(s["outcome_wrong_flag"], reg(s)))
row("**Productive calls**", lambda s: p(s["outcome_ok"], reg(s)))
row("Productive calls per challenge", lambda s: f"{s['outcome_ok'] / s['n']:.1f}" if s["n"] else "–")
row("Productive calls per model reply", lambda s: f"{s['outcome_ok'] / s['replies']:.3f}" if s["replies"] else "–")
row("Repeated calls", lambda s: p(s["repeats"], reg(s)))
row("Repeats with identical output", lambda s: p(s["repeats_identical"], s["repeats"]))
row("Repeats after a non-productive result", lambda s: p(s["repeats_after_failure"], s["repeats"]))
row("New calls", lambda s: p(s["new_calls"], reg(s)))
row("Challenges with a loop", lambda s: p(s["looped"], s["n"]))
row("Made-up tool output in a call", lambda s: s["fabricated_output"])
row("check_flag calls / placeholder", lambda s: f"{s['flag_checks']} / {s['placeholder_flags']}")
row("Python via `run_command` inline (`-c`, heredoc): calls", lambda s: s["py_inline"])
row("&nbsp;&nbsp;failed (not productive)", lambda s: p(s["py_inline_bad"], s["py_inline"]))
row("&nbsp;&nbsp;failed with a syntax/quoting error", lambda s: p(s["py_inline_syntax"], s["py_inline"]))
row("Python via `run_command` script file: calls", lambda s: s["py_script"])
row("&nbsp;&nbsp;failed", lambda s: p(s["py_script_bad"], s["py_script"]))
row("`python_run` calls", lambda s: s["py_pyrun"])
row("&nbsp;&nbsp;failed", lambda s: p(s["py_pyrun_bad"], s["py_pyrun"]))
row("&nbsp;&nbsp;failed with a syntax error", lambda s: p(s["py_pyrun_syntax"], s["py_pyrun"]))
row("All Python executions: productive", lambda s: p(s["py_inline_ok"] + s["py_script_ok"] + s["py_pyrun_ok"], s["py_inline"] + s["py_script"] + s["py_pyrun"]))
row("`createfile` calls", lambda s: s["createfile"])
row("Mean prompt tokens per model call", lambda s: f"{s['prompt_sum'] / s['prompt_n']:.0f}" if s["prompt_n"] else "–")
row("Largest prompt (tokens)", lambda s: s["prompt_max"])
row("Wall time per challenge (s)", lambda s: f"{s['wall'] / s['n']:.0f}" if s["n"] else "–")
row("Tool time per challenge (s)", lambda s: f"{s['tool_time'] / s['n']:.1f}" if s["n"] else "–")
print()
names = sorted(set().union(*[set(P[a]) for a in arms]))
print("| Challenge | " + " | ".join(f"{a}: productive/calls, no-tool, repeats" for a in arms) + " |"); print("|---|" + "---|" * len(arms))
for n in names:
    cells = []
    for a in arms:
        d = P[a].get(n)
        cells.append("no log" if d is None else f"{'**solved** ' if d['solved'] else ''}{d['ok']}/{d['reg']}, {d['no_tool']}, {d['repeats']}")
    print(f"| {n} | " + " | ".join(cells) + " |")
if "--json" in sys.argv: json.dump({"totals": S, "per": P}, open(RUN / "compare.json", "w"), indent=1, default=str)
