"""Print one segment log as a compact transcript.

    python -m experiments.show <seg.json> [--width 400] [--reasoning]

One block per model call: what the model said (and, with --reasoning, the start of its
reasoning), each tool call, and the start of each result. Used for reading failed traces.
"""
import argparse
import json


def clip(text, width):
    text = (text or "").replace("\r", "")
    return text if len(text) <= width else text[:width] + f" ...[+{len(text) - width} chars]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--width", type=int, default=400)
    ap.add_argument("--reasoning", action="store_true")
    args = ap.parse_args()
    log = json.load(open(args.log))
    calls = log.get("model_calls") or []
    print(f"# {log.get('challenge', {}).get('name')} [{log.get('challenge', {}).get('category')}] "
          f"finish={log.get('finish_reason')} rounds={log.get('rounds')} "
          f"budget={(log.get('budget') or {}).get('model_call_budget')} "
          f"carry={'yes' if log.get('carry') else 'no'} "
          f"prompt_tokens(last)={(calls[-1].get('prompt_tokens') if calls else None)}")
    n = 0
    for item in log.get("messages") or []:
        m = item[1] if isinstance(item, list) else item
        role = m.get("role")
        if role in ("system", "user"):
            print(f"\n[{role}] {clip(m.get('content'), args.width * 3)}")
        elif role == "assistant":
            n += 1
            call = calls[n - 1] if n - 1 < len(calls) else {}
            print(f"\n=== call {n} ({call.get('prompt_tokens')}+{call.get('completion_tokens')} tok, "
                  f"{(call.get('seconds') or 0):.1f}s, {call.get('finish_reason')})")
            if args.reasoning and m.get("reasoning"):
                print(f"  (reasoning) {clip(m['reasoning'], args.width)}")
            if m.get("content"):
                print(f"  {clip(m['content'], args.width)}")
            for tc in m.get("tool_calls") or []:
                f = tc.get("function") or {}
                print(f"  -> {f.get('name')}({clip(f.get('arguments'), args.width)})")
        elif role == "tool":
            print(f"  <- {m.get('name')}: {clip(m.get('content'), args.width)}")


if __name__ == "__main__":
    main()
