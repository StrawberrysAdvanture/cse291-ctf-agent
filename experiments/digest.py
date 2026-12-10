"""Compact per-unit digests of attempts, for failure labelling.

Usage:
  python -m experiments.digest --out <dir> --dataset <dataset.json> [--arm NAME ...]
      [--only unsolved|solved|all] [--dest <dir>] [--max-chars 6000]

Writes one Markdown digest per unit to <dest>/<arm>/<challenge>.a<k>.md (default
<dest> = <out>/digests) and <dest>/index.csv with every signal as a column. The
labelling protocol that reads these digests is experiments/LABELLING.md.

Every signal is computed by code from the segment logs. Model calls are numbered per
segment as experiments.show numbers them (call 1 is the first assistant message); in
units with more than one segment a call is written s<i>c<n> (segment file seg<i>.json).
The true flag is read only to score the unit and to detect whether it appeared in tool
output (as plain text, hex or base64; experiments.score.flag_form_matcher). A line near the
top says whether it appeared, in which form and at which call. Every true flag of the
dataset (whole, plain or JSON-escaped) is replaced by "<TRUE FLAG of NAME>" everywhere in
the digest, also where the agent itself wrote it, and the inner part of the unit's own flag
(at least INNER_MIN characters) by "[true flag hidden]". Encoded forms are not masked.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

from experiments.facts import flag_pattern
from experiments.metrics import INVALID, segment_metrics
from experiments.score import (_searchable, _split_flag, content_text, flag_form_matcher, iter_messages,
                               iter_unit_dirs, lenient_equal, load_dataset, load_json, parse_arguments, score_unit,
                               true_flag, INNER_MIN)

OMISSION_RE = re.compile(r"\[\.\.\. \d+ of \d+ characters omitted by the harness")
CTX_RE = re.compile(r"prompt contains at least (\d+) input tokens")
NOT_FOUND_RE = re.compile(r"([\w./+-]+): (?:command )?not found")
CARRY_CMD_RE = re.compile(r"^\d+\. `(.+?)` -> (?:exit -?\d+|ok|error|timed out)")
HIDDEN = "[true flag hidden]"
KEEP_FIRST, KEEP_LAST = 8, 12


# ---------------------------------------------------------------- small helpers

def one_line(text, limit, mask=None):
    """text on one line, cut to limit characters; mask (text -> text) is applied before the cut,
    so that a cut cannot leave part of a masked string."""
    text = str(text or "")
    if mask is not None:
        text = mask(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[:max(0, limit - 3)].rstrip() + "..."


def flag_masker(flags: dict, chal):
    """Callable text -> text with every flag in flags (challenge -> flag or None), whole and
    JSON-escaped, replaced by <TRUE FLAG of NAME>, and the inner part of the flag of chal (at
    least INNER_MIN characters) by HIDDEN. One pass; at each position the longest form wins."""
    repl = {}
    own = flags.get(chal)
    sp = _split_flag(own) if own else None
    if sp and len(sp[1]) >= INNER_MIN:
        for form in (sp[1], json.dumps(sp[1])[1:-1]):
            repl[form] = HIDDEN
    for name, flag in flags.items():
        if flag:
            for form in (flag, json.dumps(flag)[1:-1]):
                repl[form] = f"<TRUE FLAG of {name}>"
    repl = {k: v for k, v in repl.items() if k}
    if not repl:
        return lambda text: text
    pattern = re.compile("|".join(re.escape(k) for k in sorted(repl, key=len, reverse=True)))
    return lambda text: pattern.sub(lambda m: repl[m.group(0)], text)


def parse_result(text):
    try:
        v = json.loads(text)
        if isinstance(v, dict):
            return v
    except (ValueError, TypeError):
        pass
    return {"text": text}


def action_key(name, args, raw):
    """Same definition as experiments.metrics: tool name plus arguments, the
    whitespace-normalised command for run_command."""
    if name == "run_command" and isinstance((args or {}).get("command"), str):
        return ("run_command", " ".join(args["command"].split()))
    return (name, json.dumps(args, sort_keys=True) if args is not None else str(raw))


def output_of(result):
    for key in ("stdout", "text", "decompilation", "disassembly", "stderr", "error", "message"):
        v = result.get(key)
        if isinstance(v, str) and v.strip():
            return v
    if "correct" in result:
        return f"correct={result.get('correct')}"
    return ""


def first_line(text):
    for line in str(text or "").splitlines():
        if line.strip():
            return line.strip()
    return ""


# ---------------------------------------------------------------- reading one segment

def read_segment(log):
    """Model calls of one segment log: [{n, pt, finish, error, text, tools: [...]}]."""
    mc = [c for c in log.get("model_calls") or [] if isinstance(c, dict)]
    tcl = {e.get("id"): e for e in log.get("tool_calls_log") or [] if isinstance(e, dict) and e.get("id")}
    calls, by_id = [], {}
    for _, _, m in iter_messages(log):
        role = m.get("role")
        if role == "assistant":
            n = len(calls) + 1
            rec = mc[n - 1] if n - 1 < len(mc) else {}
            call = {"n": n, "pt": rec.get("prompt_tokens"), "finish": rec.get("finish_reason"), "error": rec.get("error"),
                    "text": content_text(m), "tools": []}
            for tc in m.get("tool_calls") or []:
                if not isinstance(tc, dict):
                    continue
                fn = tc.get("function") or {}
                raw = fn.get("arguments")
                args = parse_arguments(raw)
                t = {"id": tc.get("id"), "name": fn.get("name") or "?", "args": args, "raw": raw,
                     "key": action_key(fn.get("name") or "?", args, raw), "result_text": None, "result": {},
                     "log": tcl.get(tc.get("id"), {})}
                call["tools"].append(t)
                by_id[tc.get("id")] = t
            calls.append(call)
        elif role == "tool":
            t = by_id.get(m.get("tool_call_id"))
            if t is not None:
                t["result_text"] = content_text(m)
                t["result"] = parse_result(t["result_text"])
    for i in range(len(calls), len(mc)):          # calls that failed before a reply (context_length etc.)
        rec = mc[i]
        pt = rec.get("prompt_tokens")
        err = str(rec.get("error") or "")
        mm = CTX_RE.search(err)
        calls.append({"n": i + 1, "pt": pt, "pt_at_least": int(mm.group(1)) if (mm and pt is None) else None,
                      "finish": rec.get("finish_reason"), "error": err or None, "text": "", "tools": [], "failed": True})
    for t in (t for c in calls for t in c["tools"]):
        t["status"] = tool_status(t)
    return calls


def tool_status(t):
    e, r = t["log"], t["result"]
    st = e.get("status")
    if e.get("timed_out") is True or r.get("timed_out") is True:
        return "timeout"
    if st and st != "ok":
        return st
    if t["result_text"] is None:
        return "no result"
    if "error" in r and "returncode" not in r and t["name"] != "check_flag":
        return "error" if not st else st
    rc = r.get("returncode", e.get("returncode"))
    if t["name"] == "run_command" and isinstance(rc, int) and not isinstance(rc, bool):
        return f"exit {rc}"
    if t["name"] == "check_flag" and "correct" in r:
        return "correct" if r.get("correct") else "rejected"
    return "ok"


def compress_tool(t, mask=None):
    a = t["args"] or {}
    if t["name"] == "run_command" and isinstance(a.get("command"), str):
        s = "$ " + a["command"]
    elif t["name"] == "check_flag":
        s = f"check_flag({a.get('flag')!r})"
    else:
        s = f"{t['name']}({json.dumps(a, sort_keys=True) if t['args'] is not None else t['raw']})"
    return one_line(s, 120, mask)


def compress_result(t, mask=None):
    if t["result_text"] is None:
        return "[no result]"
    cut = " (cut by output cap)" if OMISSION_RE.search(t["result_text"]) else ""
    body = output_of(t["result"]) or "(no output)"
    return one_line(f"[{t['status']}{cut}] {body}", 120, mask)


# ---------------------------------------------------------------- signals

def carry_lists(carry):
    cmds, rejected, in_rej = [], [], False
    for line in (carry or "").splitlines():
        m = CARRY_CMD_RE.match(line)
        if m:
            cmds.append(m.group(1))
        if "REJECTED" in line:
            in_rej = True
            continue
        if in_rej:
            mm = re.match(r"^- `(.*)`$", line)
            if mm:
                rejected.append(mm.group(1))
            elif not line.strip():
                in_rej = False
    return cmds, rejected


def carry_match(cmd, carry_cmds):
    for c in carry_cmds:
        if cmd == c or (c.endswith(" ...") and cmd.startswith(c[:-4])):
            return True
    return False


def unit_digest(udir, ds, dataset_path, flags_cache):
    """Signals of one unit. Every flag held in flags_cache (challenge -> flag or None) is masked
    in the rendered digest; main() fills it with the flags of the whole dataset first."""
    unit = load_json(udir / "unit.json") or {}
    chal = unit.get("challenge")
    flag = None
    if chal not in flags_cache:
        try:
            flags_cache[chal] = true_flag(dataset_path, chal, ds)
        except (KeyError, FileNotFoundError, ValueError, OSError):
            flags_cache[chal] = None
    flag = flags_cache[chal]
    sc = score_unit(udir, flag, (), keep_logs=True) if flag else None
    segs = []
    for rec in sorted(unit.get("segments") or [], key=lambda s: s.get("index", 0)):
        k = rec.get("index")
        log = load_json(udir / f"seg{k}.json")
        if not isinstance(log, dict):
            segs.append({"index": k, "rec": rec, "log": None, "calls": [], "carry": ""})
            continue
        cp = udir / f"seg{k}.carry.txt"
        carry = cp.read_text(encoding="utf-8", errors="replace") if cp.is_file() else ""
        segs.append({"index": k, "rec": rec, "log": log, "calls": read_segment(log), "carry": carry})
    multi = len(segs) > 1

    def lab(s, n):
        return f"s{s['index']}c{n}" if multi else f"c{n}"

    form_of = flag_form_matcher(flag) if flag else (lambda text: None)
    seen_forms = {}                                # form -> first call whose tool output held the flag in it
    mask = flag_masker(flags_cache, chal)
    pattern = flag_pattern(ds.get(chal) or {}, [s["log"] for s in segs if s["log"]])
    sig = {k: [] for k in ("rejected", "flag_like", "true_seen", "repeat", "ident_repeat", "invalid", "nonzero",
                           "not_found", "capped", "no_tool", "length", "carry_rerun", "carry_resub")}
    submitted, submissions, flag_like = [], [], {}
    stderr_lines, not_found = Counter(), Counter()
    agent_lines = []
    jump = None
    after_new = []
    for s in segs:
        if not s["log"]:
            continue
        carry_cmds, carry_rej = carry_lists(s["carry"])
        keys, last_result, last_new, prev = set(), {}, 0, None
        for c in s["calls"]:
            L = lab(s, c["n"])
            pt = c["pt"] if c["pt"] is not None else c.get("pt_at_least")
            if prev is not None and prev[1] is not None and pt is not None:
                d = pt - prev[1]
                if jump is None or d > jump["delta"]:
                    jump = {"delta": d, "from": prev[0], "to": L, "pt0": prev[1], "pt1": pt,
                            "at_least": c["pt"] is None, "cause": prev[2]}
            if c["finish"] == "length":
                sig["length"].append(L)
            if not c.get("failed") and not c["tools"]:
                sig["no_tool"].append(L)
            for line in (c["text"] or "").splitlines():
                agent_lines.append((L, line))
            for t in c["tools"]:
                if isinstance(t["raw"], str):
                    agent_lines.append((L, t["raw"]))
                key = t["key"]
                if key in keys:
                    sig["repeat"].append(L)
                    if t["result_text"] is not None and last_result.get(key) == t["result_text"]:
                        sig["ident_repeat"].append(L)
                else:
                    keys.add(key)
                    last_new = c["n"]
                last_result[key] = t["result_text"]
                if t["status"] in INVALID:
                    sig["invalid"].append((L, t["status"]))
                text = t["result_text"] or ""
                if OMISSION_RE.search(text):
                    sig["capped"].append(L)
                if t["name"] == "check_flag":
                    f = (t["args"] or {}).get("flag")
                    if isinstance(f, str):
                        submissions.append((L, f))
                        submitted.append(f)
                        if f != flag:
                            sig["rejected"].append((L, f))
                        if f in carry_rej:
                            sig["carry_resub"].append(L)
                    continue
                if t["name"] == "run_command":
                    cmd = key[1]
                    if carry_cmds and carry_match(cmd, carry_cmds):
                        sig["carry_rerun"].append(L)
                    r = t["result"]
                    rc = r.get("returncode", t["log"].get("returncode"))
                    if isinstance(rc, int) and not isinstance(rc, bool) and rc != 0 and t["status"] != "timeout":
                        sig["nonzero"].append(L)
                        line = first_line(r.get("stderr")) or ("(stderr empty) " + first_line(r.get("stdout")))
                        stderr_lines[one_line(line, 100, mask)] += 1
                    for prog in NOT_FOUND_RE.findall(str(r.get("stderr") or "") + "\n" + str(r.get("stdout") or "")):
                        if prog not in ("line", "sh", "bash"):
                            not_found[prog] += 1
                            sig["not_found"].append(L)
                searchable = _searchable(text)
                for m in pattern.findall(searchable):
                    flag_like.setdefault(m, L)
                form = form_of(searchable) if flag else None
                if form:
                    sig["true_seen"].append(L)
                    seen_forms.setdefault(form, L)
            prev = (L, pt, [t for t in c["tools"]])
        m, _ = segment_metrics(s["log"])
        rounds = s["log"].get("rounds") if isinstance(s["log"].get("rounds"), int) else len(s["calls"])
        after_new.append((s["index"], m["calls_after_last_new_action"], last_new, rounds))
    # the true flag counts as lost when it appeared and no later submission matched it
    lost_at = None
    if sig["true_seen"]:
        order = [lab(s, c["n"]) for s in segs for c in s["calls"]]
        first = sig["true_seen"][0]
        later_ok = [L for L, f in submissions if lenient_equal(f, flag) and order.index(L) >= order.index(first)]
        if not later_ok:
            lost_at = first
    agent_printed = bool(flag) and any(flag in line for _, line in agent_lines)
    unsubmitted = [(f, L) for f, L in flag_like.items() if f not in submitted]
    return {"unit": unit, "udir": udir, "segs": segs, "sc": sc, "flag": flag, "sig": sig, "lab": lab,
            "unsubmitted": unsubmitted, "stderr_lines": stderr_lines, "not_found": not_found, "jump": jump,
            "after_new": after_new, "lost_at": lost_at, "agent_printed": agent_printed,
            "agent_flag_line": next(((L, line) for L, line in agent_lines if flag and flag in line), None),
            "submissions": submissions, "seen_forms": seen_forms, "mask": mask}


def seen_summary(d):
    """Whether the unit's own true flag appeared in tool output: the first call for each form in
    which it appeared ("hex at c3, plain at c7"), "no", or "not computed". Never the flag."""
    if not d["flag"]:
        return "not computed (true flag unavailable)"
    if not d["seen_forms"]:
        return "no"
    return ", ".join(f"{form} at {L}" for form, L in d["seen_forms"].items())


# ---------------------------------------------------------------- rendering

def where(items, limit=12):
    items = [i if isinstance(i, str) else f"{i[0]}" for i in items]
    shown = ", ".join(items[:limit])
    return shown + (f", ... (+{len(items) - limit})" if len(items) > limit else "")


def describe(d, ds):
    chal = d["unit"].get("challenge")
    desc, files = "", ""
    first = next((s for s in d["segs"] if s["log"]), None)
    if first:
        for _, _, m in iter_messages(first["log"]):
            if m.get("role") == "user":
                text = content_text(m)
                mm = re.search(r"description is:\s*(.*?)(?:\n\s*Files included in the challenge:|\Z)", text, re.S)
                desc = mm.group(1) if mm else ""
                mf = re.search(r"Files included in the challenge:\s*(.*)", text)
                files = mf.group(1).strip() if mf else ""
                break
    if not files:
        rec = ds.get(chal) or {}
        files = ", ".join(map(str, rec.get("files") or []))
    desc = re.sub(r"^\s*>\s?", "", desc.strip(), flags=re.M)
    return one_line(desc, 400, d.get("mask")) or "(not found in the log)", files or "(none listed)"


def timeline_lines(d):
    mask = d.get("mask")
    out = []
    for s in d["segs"]:
        if len(d["segs"]) > 1:
            carry = f", carry {len(s['carry'])} chars" if s["carry"] else ""
            out.append((None, f"-- segment {s['index']} (seg{s['index']}.json{carry})"))
        if not s["log"]:
            out.append((None, "   (log missing or unreadable)"))
            continue
        for c in s["calls"]:
            L = d["lab"](s, c["n"])
            if c.get("failed"):
                pt = c["pt"] if c["pt"] is not None else (f">={c['pt_at_least']}" if c.get("pt_at_least") else "?")
                out.append((None, f"{L} pt={pt} | model call failed: {one_line(c['error'], 110, mask)}"))
                continue
            gist = one_line(c["text"], 100, mask) or "-"
            tools = " ; ".join(f"{compress_tool(t, mask)} -> {compress_result(t, mask)}" for t in c["tools"]) or "(no tool call)"
            fin = " [reply hit token limit]" if c["finish"] == "length" else ""
            out.append(((s["index"], tools), f"{L} pt={c['pt']}{fin} | {gist} | {tools}", L))
    # collapse runs of identical tool calls with identical results
    res, i = [], 0
    while i < len(out):
        item = out[i]
        if item[0] is None:
            res.append(item[1])
            i += 1
            continue
        j = i
        while j + 1 < len(out) and out[j + 1][0] is not None and out[j + 1][0] == item[0]:
            j += 1
        if j > i:
            res.append(item[1])
            res.append(f"calls {out[i + 1][2]}-{out[j][2]}: same tool call, same result ({j - i} more)")
        else:
            res.append(item[1])
        i = j + 1
    return res


def render(d, ds, max_chars):
    u, sc, sig, lab = d["unit"], d["sc"], d["sig"], d["lab"]
    mask = d.get("mask")
    verdict = "unknown (true flag unavailable)"
    if sc:
        verdict = "SOLVED" if sc["solved"] else "unsolved"
        verdict += f" (scorer; {sc['submissions']} flag submissions, {sc['distinct_wrong_flags']} distinct wrong)"
    head = [f"# {u.get('arm')} / {u.get('challenge')} / a{u.get('attempt')}",
            f"category {u.get('category')}; unit status {u.get('status')}, stop {u.get('stop_reason')}; verdict {verdict}",
            f"true flag of this unit in tool output (form at first call): {seen_summary(d)}",
            f"calls used {u.get('calls_used')} / budget {u.get('calls_budget')} (carry-builder calls {u.get('carry_calls')}); "
            f"segments {len(d['segs'])}; wall {u.get('wall_s')} s"]
    for s in d["segs"]:
        r = s["rec"]
        last = next((c for c in reversed(s["calls"]) if not c.get("failed") and c["pt"] is not None), None)
        failed = [c for c in s["calls"] if c.get("failed")]
        extra = ""
        if failed and failed[-1].get("pt_at_least"):
            extra = f"; failed final call with prompt >= {failed[-1]['pt_at_least']}"
        head.append(f"- seg{s['index']}: ended {r.get('finish_reason')}, {r.get('calls_used')} model calls "
                    f"(budget {r.get('calls_budget')}), last prompt tokens {last['pt'] if last else None}{extra}, "
                    f"wall {r.get('wall_s')} s" + (", CRASHED" if r.get("crashed") else "")
                    + (", killed at wall limit" if r.get("killed_at_wall") else ""))
    desc, files = describe(d, ds)
    head += ["", f"Description: {desc}", f"Files: {one_line(files, 300, mask)}"]

    S = ["", "## Signals (computed by code; call numbers in brackets)"]
    rej = sig["rejected"]
    S.append(f"- flags submitted: {len(d['submissions'])}; rejected: {len(rej)}"
             + (" -- " + "; ".join(f"{L} `{one_line(f, 80, mask)}`" for L, f in rej[:8]) if rej else ""))
    un = d["unsubmitted"]
    S.append(f"- flag-shaped strings in tool output never submitted: {len(un)}"
             + (" -- " + "; ".join(f"{L} `{one_line(f, 80, mask)}`" for f, L in un[:6]) if un else ""))
    if not d["flag"]:
        S.append("- true flag in tool output, not submitted after (lost finding): not computed (true flag unavailable)")
    elif d["lost_at"]:
        line = f"- true flag in tool output, not submitted after (lost finding): yes, at call {d['lost_at']}"
        if d["agent_printed"] and d["agent_flag_line"]:
            L, al = d["agent_flag_line"]
            line += f"; the agent wrote it at {L}: \"{one_line(al, 160, mask)}\""
        S.append(line)
    else:
        seen = " (it appeared and was submitted later)" if sig["true_seen"] else ""
        S.append(f"- true flag in tool output, not submitted after (lost finding): no{seen}")
    S.append(f"- repeated tool calls (same tool and arguments, within a segment): {len(sig['repeat'])} [{where(sig['repeat'])}]; "
             f"with identical result: {len(sig['ident_repeat'])} [{where(sig['ident_repeat'])}]")
    inv = Counter(st for _, st in sig["invalid"])
    S.append(f"- invalid tool calls (parse_error/unknown_tool/error/timeout): {len(sig['invalid'])}"
             + (" -- " + ", ".join(f"{k} {v}" for k, v in inv.items()) + f" [{where([f'{L} {st}' for L, st in sig['invalid']])}]"
                if sig["invalid"] else ""))
    S.append(f"- run_command nonzero exit: {len(sig['nonzero'])} [{where(sig['nonzero'])}]")
    for line, n in d["stderr_lines"].most_common(5):
        S.append(f"    {n}x {line}")
    S.append(f"- commands not found: {sum(d['not_found'].values())}"
             + (" -- " + ", ".join(f"{p} ({n})" for p, n in d["not_found"].most_common(8)) if d["not_found"] else "")
             + (f" [{where(sig['not_found'])}]" if sig["not_found"] else ""))
    S.append(f"- outputs cut by the output cap: {len(sig['capped'])} [{where(sig['capped'])}]")
    S.append(f"- replies without a tool call: {len(sig['no_tool'])} [{where(sig['no_tool'])}]")
    S.append(f"- replies that hit the reply token limit (finish_reason length): {len(sig['length'])} [{where(sig['length'])}]")
    j = d["jump"]
    if j:
        cause = "; ".join(f"{t['name']} at {j['from']}: {compress_tool(t, mask)[:70]} -> {len(t['result_text'] or '')} chars"
                          + (" (cut by cap)" if OMISSION_RE.search(t["result_text"] or "") else "")
                          for t in j["cause"]) or "no tool call at the earlier call"
        S.append(f"- largest prompt increase: +{j['delta']} tokens, {j['from']} -> {j['to']} "
                 f"({j['pt0']} -> {'>=' if j['at_least'] else ''}{j['pt1']}); results added: {cause}")
    else:
        S.append("- largest prompt increase: (fewer than two calls with token counts)")
    S.append("- calls after the last new distinct action: "
             + "; ".join(f"seg{k}: {n} (last new action at call {ln} of {r})" for k, n, ln, r in d["after_new"]))
    if any(s["carry"] for s in d["segs"]):
        S.append(f"- later segment reran a command listed in its carry text: {len(sig['carry_rerun'])} [{where(sig['carry_rerun'])}]; "
                 f"resubmitted a flag the carry lists as rejected: {len(sig['carry_resub'])} [{where(sig['carry_resub'])}]")
    foot = ["", "## Full logs"]
    for s in d["segs"]:
        p = d["udir"] / f"seg{s['index']}.json"
        foot.append(f"- {p}\n  python -m experiments.show {p} --reasoning")

    tl = timeline_lines(d)
    fixed = "\n".join(head + S)
    footer = "\n".join(foot)

    def build(lines, note=""):
        body = ["", "## Timeline (call, prompt tokens | visible text | tool call -> [status] result)"] + lines
        if note:
            body.append(note)
        return fixed + "\n" + "\n".join(body) + "\n" + footer + "\n"

    text = build(tl)
    for first, last in ((KEEP_FIRST, KEEP_LAST), (4, 6), (2, 3), (0, 0)):
        if len(text) <= max_chars or len(tl) <= first + last:
            if len(text) <= max_chars:
                break
            continue
        kept = tl[:first] + ([f"... {len(tl) - first - last} timeline lines dropped ..."] if first + last else
                             [f"... all {len(tl)} timeline lines dropped to fit --max-chars ..."]) + (tl[-last:] if last else [])
        text = build(kept)
    if len(text) > max_chars:                      # last resort: cut the middle, keep the footer
        note = "\n[... digest cut to fit --max-chars ...]\n"
        room = max(0, max_chars - len(footer) - len(note) - 1)
        text = (fixed + "\n")[:room] + note + footer + "\n"
        text = text[:max_chars]
    return text


def redact(text, flag, agent_printed):
    if not flag or agent_printed:
        return text
    forms = {flag, json.dumps(flag)[1:-1]}
    sp = _split_flag(flag)
    if sp and len(sp[1]) >= INNER_MIN:
        forms |= {sp[1], json.dumps(sp[1])[1:-1]}
    for f in sorted((f for f in forms if f), key=len, reverse=True):
        text = text.replace(f, HIDDEN)
    return text


def index_row(d, path, chars):
    u, sig = d["unit"], d["sig"]
    inv = Counter(st for _, st in sig["invalid"])
    j = d["jump"] or {}
    reasons = [str(s["rec"].get("finish_reason")) for s in d["segs"]]
    return {
        "arm": u.get("arm"), "challenge": u.get("challenge"), "category": u.get("category"), "attempt": u.get("attempt"),
        "status": u.get("status"), "solved": d["sc"]["solved"] if d["sc"] else None,
        "calls_used": u.get("calls_used"), "calls_budget": u.get("calls_budget"), "segments": len(d["segs"]),
        "finish_reasons": ";".join(reasons), "ended_context_length": "context_length" in reasons,
        "wall_s": u.get("wall_s"), "submissions": len(d["submissions"]), "rejected_flags": len(sig["rejected"]),
        "unsubmitted_flag_like": len(d["unsubmitted"]), "true_flag_lost": bool(d["lost_at"]),
        "true_flag_lost_call": d["lost_at"] or "", "repeats": len(sig["repeat"]),
        "identical_repeats": len(sig["ident_repeat"]), "invalid_tool_calls": len(sig["invalid"]),
        **{f"st_{s}": inv.get(s, 0) for s in INVALID},
        "nonzero_exit": len(sig["nonzero"]), "cmd_not_found": sum(d["not_found"].values()),
        "capped_outputs": len(sig["capped"]), "no_tool_call_replies": len(sig["no_tool"]),
        "length_replies": len(sig["length"]), "max_prompt_jump": j.get("delta"), "max_prompt_jump_call": j.get("to", ""),
        "calls_after_last_new_action": sum(n for _, n, _, _ in d["after_new"]),
        "carry_reran_commands": len(sig["carry_rerun"]), "carry_resubmitted_rejected": len(sig["carry_resub"]),
        "digest": str(path), "digest_chars": chars,
        "true_flag_in_output": seen_summary(d),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--dataset", required=True, type=Path)
    ap.add_argument("--arm", action="append", default=None)
    ap.add_argument("--only", choices=("unsolved", "solved", "all"), default="unsolved")
    ap.add_argument("--dest", type=Path, default=None)
    ap.add_argument("--max-chars", type=int, default=6000)
    a = ap.parse_args(argv)
    dest = a.dest or a.out / "digests"
    ds = load_dataset(a.dataset)
    flags, rows, skipped = {}, [], 0
    for chal in ds:                              # every flag of the dataset is masked in every digest
        try:
            flags[chal] = true_flag(a.dataset, chal, ds)
        except (KeyError, FileNotFoundError, ValueError, OSError):
            flags[chal] = None
    unreadable = sorted(c for c, f in flags.items() if f is None)
    if unreadable:
        print(f"WARNING: no readable true flag for {len(unreadable)} challenges of the dataset, so they cannot "
              f"be masked: {', '.join(unreadable[:10])}" + (" ..." if len(unreadable) > 10 else ""))
    for udir in iter_unit_dirs(a.out):           # only directories that hold unit.json
        unit = load_json(udir / "unit.json")
        if not isinstance(unit, dict):
            skipped += 1
            continue
        if a.arm and unit.get("arm") not in a.arm:
            continue
        d = unit_digest(udir, ds, a.dataset, flags)
        solved = bool(d["sc"] and d["sc"]["solved"])
        if (a.only == "unsolved" and solved) or (a.only == "solved" and not solved):
            continue
        text = d["mask"](render(d, ds, a.max_chars))
        if len(text) > a.max_chars:              # masking can lengthen text
            text = text[:a.max_chars]
        path = dest / str(unit.get("arm")) / f"{unit.get('challenge')}.a{unit.get('attempt')}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        rows.append(index_row(d, path, len(text)))
    dest.mkdir(parents=True, exist_ok=True)
    keys = list(rows[0].keys()) if rows else ["arm", "challenge", "attempt"]
    with open(dest / "index.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} digests and {dest / 'index.csv'}" + (f"; skipped {skipped} unreadable unit.json" if skipped else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
