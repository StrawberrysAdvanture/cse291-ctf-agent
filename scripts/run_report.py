#!/usr/bin/env python3
"""Report on a single run's conversation logs (as written by llm_ctf_solve.py).

Usage:
    python scripts/run_report.py LOG_DIR [-o report.md] [--early-calls 4]

Reports solve rates (overall and by category), finish reasons, model calls and prompt
sizes, tool-call statistics (repeated commands, replies without a tool call, tool errors,
time-outs, flag submissions), a "Mistakes" section (parse rate, invalid calls by kind,
execution outcomes, productive calls, repeats split by cause, loops, made-up tool output,
placeholder and unsupported flags) and a per-challenge table. Standard library only.
"""
import argparse
import json
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path


def load_logs(directory):
    logs = {}
    for path in sorted(Path(directory).rglob("*.json")):
        try:
            data = json.loads(path.read_text())
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if "finish_reason" in data and "messages" in data:
            logs[path.stem] = data
    return logs


def messages(log):
    for item in log.get("messages") or []:
        m = item[1] if isinstance(item, list) and len(item) == 2 else item
        if isinstance(m, dict):
            yield m


FLAG_TOOLS = ("check_flag", "checkflag")

# Kinds of tool-result errors, matched against the harness's error messages in order.
ERROR_KINDS = [
    ("bad_arguments", re.compile(r"extracting parameters|Missing required", re.I)),
    ("unknown_tool", re.compile(r"^Unknown tool", re.I)),
    ("function_not_found", re.compile(r"^Function .* not found in", re.I | re.S)),
    ("tool_unavailable", re.compile(r"not available|binary not found|No such file", re.I)),
]

# A submitted flag that is a template or a stand-in, not a value the model found: empty, a
# shell variable, an ellipsis or a single "~"-style token in braces, or words such as
# "example", "test", "placeholder", "real_flag".
PLACEHOLDER_FLAG = re.compile(
    r"^\s*$|\$|\.\.\.|\{\s*[~?X*]*\s*\}|\{~|example|placeholder|dummy|sample|"
    r"test_flag|this_is_(a_test|the(_real)?)_flag|real_flag|your_flag|flag_here|insert|<[^>]*>",
    re.I)

# Tags of tool output written by the model inside its own call (EnIGMA's "soliloquizing").
FABRICATED_OUTPUT = re.compile(r"<(stdout|stderr|returncode|output|result|observation)>", re.I)
INVOKE_START = re.compile(r"<invoke\b")
INVOKE_BLOCK = re.compile(r"<invoke\b.*?(?:</invoke>|$)", re.S)

LOOP_LENGTH = 3  # identical call and identical output this many times = a loop


def raw_reply(message):
    """The model's full reply. For replies with registered tool calls the log's `content`
    holds only the text before the call block; the raw reply is under extra.response."""
    try:
        raw = message["extra"]["response"]["data"]["choices"][0]["message"]["content"]
        if raw:
            return raw
    except (KeyError, IndexError, TypeError):
        pass
    return message.get("content") or ""


def call_key(fn):
    """Tool name plus arguments with keys sorted, so argument order does not matter."""
    args = fn.get("arguments", "")
    try:
        args = json.dumps(json.loads(args), sort_keys=True)
    except (json.JSONDecodeError, TypeError):
        pass
    return f"{fn.get('name', '')} {args}".strip()


def parse_result(content):
    try:
        result = json.loads(content or "{}")
    except json.JSONDecodeError:
        return {"_raw": content}
    return result if isinstance(result, dict) else {"_raw": content}


def result_outcome(name, result):
    """'error', 'timeout', 'failed' (non-zero exit), 'wrong_flag', 'empty' or 'ok'."""
    if result.get("error"):
        return "error"
    if result.get("timed_out"):
        return "timeout"
    if name in FLAG_TOOLS:
        return "ok" if result.get("correct") else "wrong_flag"
    rc = result.get("returncode")
    if rc not in (0, None):
        return "failed"
    if name == "python_run" and rc == 0:
        return "ok"          # a script that exits 0 without printing still did its work
    body = {k: v for k, v in result.items() if k not in ("note", "returncode", "timed_out")}
    if not any(str(v).strip() for v in body.values() if v not in (None, False)):
        return "empty"
    return "ok"


def comparable(result):
    """The result without harness notes, for judging whether two outputs are identical."""
    return json.dumps({k: v for k, v in result.items() if k != "note"}, sort_keys=True)


def output_text(result):
    return "\n".join(str(v) for k, v in result.items() if k != "note" and isinstance(v, str))


def error_kind(message):
    for kind, pattern in ERROR_KINDS:
        if pattern.search(message):
            return kind
    return "other_error"


def challenge_calls(log):
    """Every registered call in order, joined with its result.

    Yields dicts: reply (index), key, name, arguments, result (dict or None)."""
    calls = []
    reply = -1
    pending = {}
    for m in messages(log):
        role = m.get("role")
        if role == "assistant":
            reply += 1
            pending = {}
            for tc in m.get("tool_calls") or []:
                fn = tc.get("function") or {}
                try:
                    args = json.loads(fn.get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {}
                call = {"reply": reply, "key": call_key(fn), "name": fn.get("name", ""),
                        "arguments": args if isinstance(args, dict) else {}, "result": None}
                calls.append(call)
                pending.setdefault(str(tc.get("id")), []).append(call)
        elif role == "tool":
            # Join to the first call of this reply with that id that has no result yet; a
            # second result for the same id (seen in some logs) is ignored.
            for call in pending.get(str(m.get("tool_call_id")), []):
                if call["result"] is None:
                    call["result"] = parse_result(m.get("content"))
                    break
    return calls


def mistake_stats(log):
    """Counts of the ways a call can go wrong, from parsing to repeats (see the report's
    "Mistakes" section for definitions)."""
    s = Counter()
    for m in messages(log):
        if m.get("role") != "assistant":
            continue
        raw = raw_reply(m)
        s["raw_invokes"] += len(INVOKE_START.findall(raw))
        s["fabricated_output"] += sum(1 for block in INVOKE_BLOCK.findall(raw)
                                      if FABRICATED_OUTPUT.search(block))
    s["dropped_invokes"] = (log.get("tool_call_parsing") or {}).get("dropped_invokes") or 0
    # Calls the model wrote as text ("Tool call: name(arg='...')") that the harness ran
    # (parameter.text_tool_calls); they have no <invoke>, so they join the denominator.
    s["text_calls"] = (log.get("tool_call_parsing") or {}).get("text_calls_recovered") or 0

    calls = challenge_calls(log)
    seen = {}          # key -> list of earlier calls
    seen_output = []   # every tool output so far, for "was this flag ever shown"
    for i, call in enumerate(calls):
        result = call["result"]
        outcome = result_outcome(call["name"], result) if result is not None else "no_result"
        call["outcome"] = outcome
        s[f"outcome_{outcome}"] += 1
        if outcome == "error":
            s[f"error_{error_kind(str(result.get('error')))}"] += 1
        if call["name"] in FLAG_TOOLS:
            flag = str(call["arguments"].get("flag", ""))
            s["flag_checks"] += 1
            if PLACEHOLDER_FLAG.search(flag):
                s["placeholder_flags"] += 1
            elif not any(flag and flag in text for text in seen_output):
                s["unsupported_flags"] += 1
        earlier = seen.get(call["key"], [])
        if earlier:
            s["repeats"] += 1
            if earlier[-1]["reply"] == call["reply"]:
                s["repeats_same_reply"] += 1
            else:
                s["repeats_across_rounds"] += 1
            last = earlier[-1]
            if last.get("outcome") not in ("ok", None):
                s["repeats_after_failure"] += 1
            if (result is not None and last["result"] is not None
                    and comparable(result) == comparable(last["result"])):
                s["repeats_identical"] += 1
        else:
            s["new_calls"] += 1
        seen.setdefault(call["key"], []).append(call)
        if result is not None:
            seen_output.append(output_text(result))

    # Loops: the same call returning the same output LOOP_LENGTH times; escaped if a call
    # never made before follows the point where the loop was reached.
    loop_at = None
    counts = Counter()
    for i, call in enumerate(calls):
        if call["result"] is None:
            continue
        counts[(call["key"], comparable(call["result"]))] += 1
        if counts[(call["key"], comparable(call["result"]))] >= LOOP_LENGTH and loop_at is None:
            loop_at = i
    s["looped"] = int(loop_at is not None)
    if loop_at is not None:
        before = {c["key"] for c in calls[:loop_at + 1]}
        s["loop_escaped"] = int(any(c["key"] not in before for c in calls[loop_at + 1:]))
    return s


def challenge_stats(log, early_calls):
    tokens = log.get("prompt_tokens") or []
    challenge = log.get("challenge") or {}
    replies = 0
    replies_without_tools = 0
    keys = []
    tool_results = 0
    tool_errors = 0
    timeouts = 0
    flag_checks = 0
    for m in messages(log):
        role = m.get("role")
        if role == "assistant":
            replies += 1
            calls = m.get("tool_calls") or []
            if not calls:
                replies_without_tools += 1
            for tc in calls:
                fn = tc.get("function") or {}
                keys.append(f"{fn.get('name', '')} {fn.get('arguments', '')}".strip())
                if fn.get("name") in FLAG_TOOLS:
                    flag_checks += 1
        elif role == "tool":
            tool_results += 1
            try:
                result = json.loads(m.get("content") or "{}")
            except json.JSONDecodeError:
                result = {}
            if result.get("error"):
                tool_errors += 1
            if result.get("timed_out"):
                timeouts += 1
    repeats = sum(1 for i, k in enumerate(keys) if k in keys[:i])
    runtime = log.get("runtime") or {}
    solved = bool(log.get("solved"))
    rounds = log.get("rounds")
    return {
        "mistakes": mistake_stats(log),
        "solved": solved,
        "early": solved and rounds is not None and rounds <= early_calls,
        "finish": log.get("finish_reason") or "unknown",
        "category": challenge.get("category") or "?",
        "rounds": rounds,
        "calls": len(tokens),
        "max_prompt": max(tokens) if tokens else None,
        "mean_prompt": statistics.mean(tokens) if tokens else None,
        "replies": replies,
        "no_tool": replies_without_tools,
        "tool_calls": len(keys),
        "repeats": repeats,
        "tool_errors": tool_errors,
        "timeouts": timeouts,
        "flag_checks": flag_checks,
        "runtime": runtime.get("total"),
        "model_time": runtime.get("model"),
        "tool_time": runtime.get("tools"),
    }


def pct(part, whole):
    return f"{part} ({100 * part / whole:.1f}%)" if whole else f"{part} (–)"


def mistakes_section(rows):
    """Lines of the "Mistakes" section: a call's way from the model's reply to a useful,
    new result, with the share lost at each step."""
    t = Counter()
    for r in rows.values():
        t.update(r["mistakes"])
    n = len(rows)
    calls = sum(t[k] for k in t if k.startswith("outcome_"))
    executed = calls - t["outcome_error"] - t["outcome_no_result"]
    out = ["## Mistakes\n",
           "Each metric is a share of the denominator named in its row. Calls are keyed by tool "
           "name and arguments (key order ignored), so the repeat count can differ slightly from "
           "\"Repeated tool calls\" above.\n",
           "### Parsing\n", "| Metric | value |\n|---|---|",
           f"| `<invoke>` blocks in the model's replies | {t['raw_invokes']} |",
           f"| Calls written as text and run anyway (text_tool_calls) | {t['text_calls']} |",
           f"| Registered calls (parse rate = registered ÷ (invokes + text calls)) | {pct(calls, t['raw_invokes'] + t['text_calls'])} |",
           f"| Invokes dropped as fragments (lenient mode, I13) | {t['dropped_invokes']} |",
           f"| Invokes carrying made-up tool output (`<stdout>` etc. inside the call) | {t['fabricated_output']} |",
           "",
           "### Outcome of each registered call\n", "| Outcome | calls |\n|---|---|",
           f"| Rejected by the harness (invalid call) | {pct(t['outcome_error'], calls)} |"]
    for kind, label in [("bad_arguments", "missing or malformed arguments"),
                        ("unknown_tool", "unknown tool name"),
                        ("function_not_found", "function not found (Ghidra tools)"),
                        ("tool_unavailable", "file or tool unavailable"),
                        ("other_error", "other error")]:
        out.append(f"| &nbsp;&nbsp;{label} | {pct(t['error_' + kind], calls)} |")
    out += [f"| Timed out | {pct(t['outcome_timeout'], calls)} |",
            f"| Ran, non-zero exit code | {pct(t['outcome_failed'], calls)} |",
            f"| Ran, empty output | {pct(t['outcome_empty'], calls)} |",
            f"| Wrong flag (`check_flag`) | {pct(t['outcome_wrong_flag'], calls)} |",
            f"| No result logged | {pct(t['outcome_no_result'], calls)} |",
            f"| **Productive** (ran, exit 0, non-empty output, or a correct flag) | **{pct(t['outcome_ok'], calls)}** |",
            f"| Executed (all but rejected and unlogged) | {pct(executed, calls)} |",
            "",
            "### Repeats and loops\n", "| Metric | value |\n|---|---|",
            f"| Repeated calls (same tool and arguments as an earlier call) | {pct(t['repeats'], calls)} |",
            f"| &nbsp;&nbsp;inside the same reply | {pct(t['repeats_same_reply'], calls)} |",
            f"| &nbsp;&nbsp;across rounds | {pct(t['repeats_across_rounds'], calls)} |",
            f"| Repeats whose output was identical to the earlier call's | {pct(t['repeats_identical'], t['repeats'])} of repeats |",
            f"| Repeats of a call whose last result was not productive | {pct(t['repeats_after_failure'], t['repeats'])} of repeats |",
            f"| New calls (never made before in the challenge) | {pct(t['new_calls'], calls)} |",
            f"| Challenges with a loop (same call, same output, {LOOP_LENGTH}+ times) | {pct(t['looped'], n)} |",
            f"| Loops escaped (a new call followed) | {pct(t['loop_escaped'], t['looped'])} of loops |",
            "",
            "### Flag submissions\n", "| Metric | value |\n|---|---|",
            f"| `check_flag` calls | {t['flag_checks']} |",
            f"| Placeholder flags (`$FLAG`, `flag{{...}}`, `example`, `test_flag`, …) | {pct(t['placeholder_flags'], t['flag_checks'])} |",
            f"| Other flags never seen in any earlier tool output | {pct(t['unsupported_flags'], t['flag_checks'])} |",
            ""]
    return out


def fmt(x, digits=1):
    if x is None:
        return "–"
    if isinstance(x, float):
        return f"{x:.{digits}f}"
    return str(x)


def report(logs, name, early_calls):
    rows = {ch: challenge_stats(log, early_calls) for ch, log in logs.items()}
    n = len(rows)
    out = []
    w = out.append
    w(f"# Run report: {name}\n")
    if not n:
        w("No conversation logs found.\n")
        return "\n".join(out)
    solved = sum(r["solved"] for r in rows.values())
    early = sum(r["early"] for r in rows.values())
    w(f"Challenges: **{n}**. Solved: **{solved}** ({100 * solved / n:.1f}%). "
      f"Solved within the first {early_calls} model calls: {early}.\n")

    w("## By category\n")
    w("| Category | n | solved | solved % |\n|---|---|---|---|")
    by_cat = defaultdict(list)
    for r in rows.values():
        by_cat[r["category"]].append(r)
    for cat in sorted(by_cat):
        rs = by_cat[cat]
        s = sum(r["solved"] for r in rs)
        w(f"| {cat} | {len(rs)} | {s} | {100 * s / len(rs):.0f}% |")
    w("")

    w("## How runs ended\n")
    w("| finish_reason | count |\n|---|---|")
    for reason, count in Counter(r["finish"] for r in rows.values()).most_common():
        w(f"| {reason} | {count} |")
    w("")

    def mean_of(key):
        vals = [r[key] for r in rows.values() if r[key] is not None]
        return statistics.mean(vals) if vals else None

    def max_of(key):
        vals = [r[key] for r in rows.values() if r[key] is not None]
        return max(vals) if vals else None

    w("## Model calls and context\n")
    w("| Metric | value |\n|---|---|")
    w(f"| Model calls per challenge (mean) | {fmt(mean_of('calls'))} |")
    w(f"| Rounds per challenge (mean) | {fmt(mean_of('rounds'))} |")
    w(f"| Prompt tokens per call (mean over challenges) | {fmt(mean_of('mean_prompt'), 0)} |")
    w(f"| Max prompt tokens, median over challenges | {fmt(statistics.median([r['max_prompt'] for r in rows.values() if r['max_prompt'] is not None]) if any(r['max_prompt'] is not None for r in rows.values()) else None, 0)} |")
    w(f"| Largest prompt in any call | {fmt(max_of('max_prompt'))} |")
    w(f"| Wall time per challenge, mean (s) | {fmt(mean_of('runtime'), 0)} |")
    w(f"| Model time per challenge, mean (s) | {fmt(mean_of('model_time'), 0)} |")
    w(f"| Tool time per challenge, mean (s) | {fmt(mean_of('tool_time'), 0)} |")
    total_runtime = sum(r["runtime"] or 0 for r in rows.values())
    w(f"| Total wall time (h) | {total_runtime / 3600:.2f} |")
    w("")

    w("## Tool use\n")
    replies = sum(r["replies"] for r in rows.values())
    no_tool = sum(r["no_tool"] for r in rows.values())
    calls = sum(r["tool_calls"] for r in rows.values())
    repeats = sum(r["repeats"] for r in rows.values())
    w("| Metric | value |\n|---|---|")
    w(f"| Model replies | {replies} |")
    w(f"| Replies with no tool call (issue I9) | {no_tool} ({100 * no_tool / replies:.1f}% of replies) |" if replies else "| Replies with no tool call | 0 |")
    w(f"| Challenges where every reply lacked a tool call | {sum(1 for r in rows.values() if r['replies'] and r['no_tool'] == r['replies'])} |")
    w(f"| Tool calls | {calls} |")
    w(f"| Repeated tool calls (issue I1) | {repeats} ({100 * repeats / calls:.1f}% of calls)|" if calls else "| Repeated tool calls | 0 |")
    w(f"| Challenges with at least one repeat | {sum(1 for r in rows.values() if r['repeats'])} |")
    w(f"| Tool results that were errors | {sum(r['tool_errors'] for r in rows.values())} |")
    w(f"| Commands that timed out | {sum(r['timeouts'] for r in rows.values())} |")
    w(f"| check_flag calls | {sum(r['flag_checks'] for r in rows.values())} |")
    w("")

    out.extend(mistakes_section(rows))

    w("## Per challenge\n")
    w(f"| Challenge | cat | solved | finish | calls | max prompt | no-tool replies | repeats | errors | productive | loop | fake flags | time (s) |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for ch in sorted(rows):
        r = rows[ch]
        w(f"| {ch} | {r['category']} | {'✓' if r['solved'] else ''} | {r['finish']} | {r['calls']} | {fmt(r['max_prompt'])} "
          f"| {r['no_tool']}/{r['replies']} | {r['repeats']} | {r['tool_errors']} "
          f"| {r['mistakes']['outcome_ok']}/{r['tool_calls']} | {'✓' if r['mistakes']['looped'] else ''} "
          f"| {r['mistakes']['placeholder_flags']} | {fmt(r['runtime'], 0)} |")
    return "\n".join(out) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("log_dir")
    parser.add_argument("--name", default=None, help="run name for the title (default: the directory name)")
    parser.add_argument("--early-calls", type=int, default=4,
                        help="count challenges solved within this many model calls (a 3-round run makes 4)")
    parser.add_argument("-o", "--output")
    args = parser.parse_args()
    text = report(load_logs(args.log_dir), args.name or Path(args.log_dir).name, args.early_calls)
    if args.output:
        Path(args.output).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
