"""Replies that call no tool, per arm: how many, what they cost, and how they cluster.

    python -m experiments.toolless --out <dir> [--out <dir2> ...] [--dest <file.md>]

A reply without a tool call runs nothing, so the budget of model calls and the generated
tokens it uses buy no new information. This script reports, per arm and per run directory:
  - replies with and without a tool call, and those cut at the reply-token cap;
  - the share of generated tokens spent on replies without a tool call;
  - how sticky the state is: P(no tool | previous reply had none) against
    P(no tool | previous reply had one), within a segment;
  - the model calls spent inside runs of two or more consecutive tool-less replies, and
    the longest such run per segment (mean and maximum).
Finished units only (unit.json with status "done").
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from pathlib import Path

from experiments import score
from experiments.factorial import counted_segments


def segment_rows(log):
    """[(has_tool_call, completion_tokens, finish_reason)] per model call that returned."""
    rows = []
    for call in log.get("model_calls") or []:
        if call.get("completion_tokens") is None:
            continue        # the request failed: no reply
        rows.append(((call.get("tool_calls") or 0) > 0, call["completion_tokens"], call.get("finish_reason")))
    return rows


def tally(out_dirs):
    stats = defaultdict(lambda: defaultdict(float))
    for out in out_dirs:
        for udir in score.iter_unit_dirs(out):
            unit = score.load_json(udir / "unit.json")
            if not isinstance(unit, dict) or unit.get("status") != "done":
                continue
            s = stats[(Path(out).parent.name, unit["arm"])]
            s["units"] += 1
            for seg in counted_segments(udir, unit):
                log = score.load_json(seg)
                if not isinstance(log, dict):
                    continue
                rows = segment_rows(log)
                if not rows:
                    continue
                s["segments"] += 1
                run = longest = 0
                previous = None
                for has_tool, tokens, finish in rows:
                    s["replies"] += 1
                    s["tokens"] += tokens
                    if has_tool:
                        s["with_tool"] += 1
                        if run >= 2:
                            s["calls_in_runs"] += run
                        run = 0
                    else:
                        s["without_tool"] += 1
                        s["tokens_without_tool"] += tokens
                        s["cut_at_cap"] += finish == "length"
                        run += 1
                        longest = max(longest, run)
                    if previous is not None:
                        s[("after_tool" if previous else "after_none") + ("_none" if not has_tool else "_tool")] += 1
                    previous = has_tool
                if run >= 2:
                    s["calls_in_runs"] += run
                s["longest_sum"] += longest
                s["longest_max"] = max(s["longest_max"], longest)
    return stats


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "-"


def render(stats) -> str:
    lines = ["# Replies without a tool call", "",
             "| run | arm | units | replies | without a tool call | cut at the reply cap | generated tokens in tool-less "
             "replies | P(none after none) | P(none after a tool call) | calls in tool-less runs of 2+ | "
             "longest run per segment, mean / max |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (run, arm), s in sorted(stats.items()):
        lines.append(
            f"| {run} | {arm} | {int(s['units'])} | {int(s['replies'])} | {int(s['without_tool'])} "
            f"({pct(s['without_tool'], s['replies'])}) | {int(s['cut_at_cap'])} ({pct(s['cut_at_cap'], s['replies'])}) | "
            f"{pct(s['tokens_without_tool'], s['tokens'])} | "
            f"{pct(s['after_none_none'], s['after_none_none'] + s['after_none_tool'])} "
            f"(n={int(s['after_none_none'] + s['after_none_tool'])}) | "
            f"{pct(s['after_tool_none'], s['after_tool_none'] + s['after_tool_tool'])} "
            f"(n={int(s['after_tool_none'] + s['after_tool_tool'])}) | "
            f"{int(s['calls_in_runs'])} ({pct(s['calls_in_runs'], s['replies'])}) | "
            f"{s['longest_sum'] / s['segments'] if s['segments'] else 0:.1f} / {int(s['longest_max'])} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", action="append", required=True)
    ap.add_argument("--dest")
    args = ap.parse_args(argv)
    text = render(tally(args.out))
    if args.dest:
        Path(args.dest).parent.mkdir(parents=True, exist_ok=True)
        Path(args.dest).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
