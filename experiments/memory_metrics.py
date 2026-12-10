"""How memory carried across restarted attempts is used: mechanism-level measures.

Usage:
  python -m experiments.memory_metrics --out <dir> --dataset <dataset.json> [--dest <dir>] [--arms a,b,...]

Writes <dest>/memory_units.csv (one row per unit), memory_transfers.csv (one row per
restart: a segment with a log that follows at least one earlier segment with a log in
the same unit) and memory_summary.md (per-arm table, what each row measures, delivery
checks). <dest> defaults to <out>/report.

Everything is computed from the logs. What an arm carries is read from its carry texts
and the carry stats in unit.json, never from its name. Units without unit.json are
skipped; crashed segments (no log) are skipped and do not count as earlier segments.
The true flag is never printed: only yes/no answers about it are reported.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from experiments import facts
from experiments.metrics import fmt, mean, wilson, write_csv
from experiments.score import (flag_matcher, iter_unit_dirs, load_dataset, load_json, score_unit, true_flag)

CHARS_PER_TOKEN = 3.6
FIRST_K = 5
RECORD_MARK = "## Records from your earlier attempts"
NOTE_MARKS = ("## Your own note from before the reset", "## Your note from the earlier attempt")
BOTH_SPLIT = "## Your own note from before the reset"
NOTE_PREAMBLES = ("You already worked on this challenge", "You wrote the note below yourself")
HEADINGS = ("ESTABLISHED", "RULED OUT", "OPEN IDEAS", "NEXT")
# a heading: at a line start (markdown # or ** allowed), optionally one more word ("NEXT STEPS"),
# then a colon or the end of the line; "Next, try ..." in prose is not a heading
HEADING_RE = re.compile(r"^[ \t]*(?:#+[ \t]*)?(?:(?:[-•]|\d+[.)])[ \t]+)?[*_]*"
                        r"(ESTABLISHED|RULED OUT|OPEN IDEAS|NEXT)(?:[ \t]+[A-Za-z]+)?[*_]*"
                        r"[ \t]*(?::|$)[*_]*[ \t]*", re.I | re.M)
ITEM_LINE_RE = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")
INLINE_NUM_RE = re.compile(r"(?:^|\s)\d+[.)]\s+")
BACKTICK_RE = re.compile(r"(?<!`)`([^`\n]{2,})`(?!`)")
PLACEHOLDER_RE = re.compile(r"[.…*_?xX]+")
# same pattern as experiments.digest.CARRY_CMD_RE (a numbered command line of the record)
CARRY_CMD_RE = re.compile(r"^\d+\. `(.+?)` -> (?:exit -?\d+|ok|error|timed out)")
LIST_ITEM_RE = re.compile(r"^- `(.*)`$")
STOP = set("""a an the and or of to in on at for with from by into via using use used try trying run running
execute examine examining analyze analyse analyzing look looking check checking inspect inspecting
investigate investigating find finding search searching extract extracting see view read reading attempt
attempting then first next also more further again it its this that these those any all some each
continue continuing focus focusing identify identifying determine verify review understand test testing
write writing create creating get getting make making perform performing apply applying explore exploring
file files data tool tools if whether what which how why can could should would will may might
step steps do does done new other another different possible possibly potential potentially
binary structure function functions code program routine routines entry point points flow string references
reference input output validation logic call graph proper correct settings main challenge flag""".split())
# tool names a NEXT item may name, and the text that shows the tool in a first action
TOOLS = {"radare2": ("radare2", "r2 ", "r2pipe"), "r2": ("r2 ", "radare2", "r2pipe"), "gdb": ("gdb",),
         "objdump": ("objdump",), "strings": ("strings",), "binwalk": ("binwalk",), "python": ("python",),
         "python3": ("python",), "xxd": ("xxd",), "hexdump": ("hexdump",), "readelf": ("readelf",),
         "ghidra": ("decompile_function", "ghidra"), "decompiler": ("decompile_function",),
         "decompile": ("decompile_function",), "disassembler": ("disassemble_function", "objdump", "r2 ", "radare2"),
         "disassemble": ("disassemble_function", "objdump", "r2 ", "radare2"), "tshark": ("tshark",),
         "wireshark": ("tshark",), "steghide": ("steghide",), "zsteg": ("zsteg",), "exiftool": ("exiftool",),
         "foremost": ("foremost",), "sage": ("sage",), "sagemath": ("sage",), "z3": ("z3",), "angr": ("angr",),
         "pwntools": ("pwn",), "ltrace": ("ltrace",), "strace": ("strace",), "openssl": ("openssl",),
         "base64": ("base64",), "unzip": ("unzip",), "zlib": ("zlib",), "netcat": ("nc ",), "checksec": ("checksec",),
         "stegsolve": ("stegsolve",), "avr-objdump": ("avr-objdump",), "uncompyle6": ("uncompyle6",)}


# ---------------------------------------------------------------- helpers

def norm_command(command) -> str:
    """The normalisation experiments.metrics uses for a new distinct action: whitespace collapsed."""
    return " ".join(str(command).split())


def share(k, n):
    return k / n if n else None


def pct(k, n, nd=1):
    return f"{100 * k / n:.{nd}f}% ({k}/{n})" if n else "- (0)"


def mean_n(v, nd=1):
    v = [x for x in v if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return f"{fmt(mean(v), nd)} (n={len(v)})" if v else "- (n=0)"


def segment_events(log):
    """Tool events as facts.tool_events pairs them, each with the number of the model call
    (assistant message, 1-based) that issued it."""
    pending, out, n_assist = {}, [], 0
    for message in facts._messages(log):
        role = message.get("role")
        if role == "assistant":
            n_assist += 1
            for call in message.get("tool_calls") or []:
                if not isinstance(call, dict):
                    continue
                fn = call.get("function") or {}
                args = fn.get("arguments")
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except (ValueError, TypeError):
                        args = {}
                if not isinstance(args, dict):
                    args = {}
                pending[call.get("id")] = (fn.get("name") or "?", args, n_assist)
        elif role == "tool":
            name, args, call_no = pending.pop(message.get("tool_call_id"), (message.get("name") or "?", {}, n_assist))
            out.append({"name": name, "args": args, "result": facts._parse_result(message.get("content")),
                        "call": call_no})
    return out


def model_calls_of(log) -> int:
    r = log.get("rounds")
    if isinstance(r, int) and not isinstance(r, bool):
        return r
    return len(log.get("model_calls") or [])


def context_size(log):
    """(tokens, source) of the conversation a restart discards: the last prompt_tokens of the
    segment, or its message characters / CHARS_PER_TOKEN when no call reports tokens."""
    pts = [c.get("prompt_tokens") for c in log.get("model_calls") or [] if isinstance(c, dict)]
    pts = [p for p in pts if isinstance(p, (int, float)) and not isinstance(p, bool)]
    if pts:
        return pts[-1], "prompt_tokens"
    chars = 0
    for m in facts._messages(log):
        c = m.get("content")
        chars += len(c) if isinstance(c, str) else len(str(c or ""))
        for call in m.get("tool_calls") or []:
            chars += len(str((call.get("function") or {}).get("arguments") or ""))
    return chars / CHARS_PER_TOKEN, "message_chars"


def split_carry(text):
    """(record part, note part, note body). The note part starts at its '## ...' header line."""
    text = text or ""
    rec_at = text.find(RECORD_MARK)
    note_at = min([i for i in (text.find(m) for m in NOTE_MARKS) if i >= 0], default=-1)
    if note_at >= 0:
        record = text[:note_at].rstrip("\n") if rec_at >= 0 and rec_at < note_at else ""
        note_part = text[note_at:]
        paras = note_part.split("\n\n")[1:]          # drop the header line
        while paras and paras[0].lstrip().startswith(NOTE_PREAMBLES):
            paras.pop(0)
        body = "\n\n".join(paras).strip()
    else:
        record = text if rec_at >= 0 else ""
        note_part, body = "", ""
    return record, note_part, body


def note_sections(body):
    """{heading: section text} for the four headings (first occurrence of each)."""
    marks = [(m.start(), m.end(), m.group(1).upper()) for m in HEADING_RE.finditer(body or "")]
    out = {}
    for i, (s, e, h) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(body)
        if h not in out:
            out[h] = body[e:end].strip()
    return out


def count_items(section):
    """Items under a heading: bullet or numbered lines if any; else inline numbered markers
    ('1. ... 2. ...'); else sentences (text split at . ! ? followed by space or end); 0 if empty."""
    if not section or not section.strip():
        return 0
    lines = [l for l in section.splitlines() if l.strip()]
    bullets = sum(bool(ITEM_LINE_RE.match(l)) for l in lines)
    inline = len(INLINE_NUM_RE.findall(section))
    n = max(bullets, inline if inline >= 2 else 0)
    if n:
        return n
    no_code = BACKTICK_RE.sub("CODE", section)
    return len([s for s in re.split(r"(?<=[.!?])\s+", no_code.strip()) if s.strip()])


def first_item(section):
    """The first item of a section: its first non-empty line without the bullet or number,
    cut before a second inline number ('1. a 2. b' gives 'a')."""
    lines = [l for l in (section or "").splitlines() if l.strip()]
    if not lines:
        return ""
    first = ITEM_LINE_RE.sub("", lines[0], count=1)
    return re.split(r"\s\d+[.)]\s+", first)[0].strip()


def named_tool(text):
    """The first token of the text that is a tool name in TOOLS."""
    for tok in re.findall(r"[A-Za-z0-9_-]+", text or ""):
        if tok.lower() in TOOLS:
            return tok.lower()
    return None


def distinctive_token(text):
    """The first token of the text that is not a stopword, a number, or shorter than 3 characters."""
    for tok in re.findall(r"[A-Za-z0-9_./~-]+", text or ""):
        t = tok.strip(".-/").lower()
        if len(t) >= 3 and t not in STOP and not t.isdigit():
            return t
    return None


def carry_lists(carry):
    """(listed commands, rejected flags, listed unsubmitted strings) of a record."""
    cmds, rejected, unsub, section = [], [], [], None
    for line in (carry or "").splitlines():
        m = CARRY_CMD_RE.match(line)
        if m:
            cmds.append(m.group(1))
        if "REJECTED" in line:
            section = rejected
            continue
        if "never submitted" in line:
            section = unsub
            continue
        if section is not None:
            mm = LIST_ITEM_RE.match(line)
            if mm:
                section.append(mm.group(1))
            elif not line.strip():
                section = None
    return cmds, rejected, unsub


def carry_match(cmd, listed):
    """A normalised command against the record's list (which cuts long commands with ' ...')."""
    for c in listed:
        if cmd == c or (c.endswith(" ...") and cmd.startswith(c[:-4])):
            return True
    return False


def flag_strings(pattern, text):
    return [m for m in pattern.findall(text or "") if not PLACEHOLDER_RE.fullmatch(m[m.index("{") + 1:-1])]


# ---------------------------------------------------------------- one unit

def unit_measures(udir: Path, ds: dict, dataset_path, flags_cache: dict):
    u = load_json(udir / "unit.json")
    if not isinstance(u, dict):
        return None, []
    chal = u.get("challenge")
    if chal not in flags_cache:
        try:
            flags_cache[chal] = true_flag(dataset_path, chal, ds)
        except (KeyError, FileNotFoundError, ValueError, OSError):
            flags_cache[chal] = None
    flag = flags_cache[chal]
    sc = score_unit(udir, flag, keep_logs=True) if flag else {"_logs": {}, "segments": [], "solved": None,
                                                               "solved_segment": None}
    logs_by_index = sc["_logs"] if flag else {}
    if not flag:   # still read the logs to measure everything but solves
        for rec in u.get("segments") or []:
            log = load_json(udir / f"seg{rec.get('index')}.json")
            if isinstance(log, dict) and not rec.get("crashed"):
                logs_by_index[rec.get("index")] = log
    seen_true = flag_matcher(flag) if flag else (lambda t: False)
    order = sorted(logs_by_index)
    logs = [logs_by_index[k] for k in order]
    pattern = facts.flag_pattern(ds.get(chal) or {}, logs)
    carries_by_seg = {c.get("before_segment"): c for c in u.get("carries") or [] if isinstance(c, dict)}

    segs = []
    for k, log in zip(order, logs):
        ev = segment_events(log)
        cp = udir / f"seg{k}.carry.txt"
        carry = cp.read_text(encoding="utf-8", errors="replace") if cp.is_file() else None
        out_text = []
        for e in ev:
            if e["name"] == "check_flag":
                continue
            out_text.extend(v for v in e["result"].values() if isinstance(v, str))
        segs.append({
            "index": k, "log": log, "events": ev, "carry": carry,
            "cmds": [(e["call"], norm_command(e["args"]["command"])) for e in ev
                     if e["name"] == "run_command" and isinstance(e["args"].get("command"), str)
                     and e["args"]["command"].strip()],
            "subs": [(e["args"]["flag"], e["result"].get("correct")) for e in ev
                     if e["name"] == "check_flag" and isinstance(e["args"].get("flag"), str) and e["args"]["flag"]],
            "flagish": flag_strings(pattern, "\n".join(out_text)),
            "output": "\n".join(out_text),
            "calls": model_calls_of(log),
        })

    solved_index = sc.get("solved_segment")
    solved_pos = next((p for p, s in enumerate(segs) if s["index"] == solved_index), None)
    arm = u.get("arm")
    transfers = []
    prev_body = ""
    for p in range(1, len(segs)):
        s, earlier = segs[p], segs[:p]
        prior_cmds = {c for e in earlier for _, c in e["cmds"]}
        rejected_before = {f for e in earlier for f, ok in e["subs"] if ok is False}
        submitted_before = {f for e in earlier for f, _ in e["subs"]}
        cand_before = list(dict.fromkeys(x for e in earlier for x in e["flagish"]))
        unsub_before = [x for x in cand_before if x not in submitted_before]
        subs_here = [f for f, _ in s["subs"]]
        carry = s["carry"] or ""
        record, note_part, body = split_carry(carry)
        cmds = [c for _, c in s["cmds"]]
        redone = [c in prior_cmds for c in cmds]
        first_new = next((call for call, c in s["cmds"] if c not in prior_cmds), None)
        ctx = [context_size(e["log"]) for e in earlier]
        replaced = sum(t for t, _ in ctx)
        cstats = (carries_by_seg.get(s["index"]) or {}).get("stats") or {}
        row = {
            "arm": arm, "challenge": chal, "attempt": u.get("attempt"), "unit_dir": str(udir),
            "segment_index": s["index"], "position": p, "segment_calls": s["calls"],
            "carry_file": s["carry"] is not None, "carry_chars": len(carry),
            "carry_tokens_est": round(len(carry) / CHARS_PER_TOKEN, 1),
            "has_record": bool(record), "has_note": bool(body),
            "record_chars": len(record), "note_chars": len(note_part), "note_body_chars": len(body),
            "stats_mode": cstats.get("mode"), "stats_note_chars": cstats.get("note_chars"),
            "carry_model_calls": (carries_by_seg.get(s["index"]) or {}).get("model_calls"),
            "replaced_tokens": round(replaced, 1),
            "replaced_source": "+".join(sorted({src for _, src in ctx})),
            "compression": round(len(carry) / CHARS_PER_TOKEN / replaced, 4) if carry and replaced else None,
            # delivery
            "delivered_in_first_user": None, "log_carry_sha_ok": None,
            # 1 redone work
            "commands": len(cmds), "commands_redone": sum(redone),
            "first5_commands": len(redone[:FIRST_K]), "first5_redone": sum(redone[:FIRST_K]),
            "calls_before_first_new_command": (first_new - 1) if first_new is not None else None,
            "no_new_command": first_new is None,
            # 2 rejected flags
            "submissions": len(subs_here),
            "resubmitted_rejected": sum(f in rejected_before for f in subs_here),
            # 3 flag-shaped strings
            "unsubmitted_flaglike_before": len(unsub_before),
            "unsubmitted_flaglike_submitted_here": sum(x in subs_here for x in unsub_before),
            "unsubmitted_flaglike_in_carry": sum(x in carry for x in unsub_before),
            "unsubmitted_flaglike_is_true_flag": (sum(x == flag for x in unsub_before) if flag else None),
            # 4 solves
            "solved_here": solved_pos == p,
            "true_flag_in_carry": (seen_true(carry) if (flag and solved_pos == p) else None),
            "true_flag_in_earlier_output": (any(seen_true(e["output"]) for e in earlier)
                                            if (flag and solved_pos == p) else None),
        }
        user = next((m for m in facts._messages(s["log"]) if m.get("role") == "user"), None)
        if carry.strip():
            row["delivered_in_first_user"] = bool(user and carry.strip() in str(user.get("content") or ""))
            lc = s["log"].get("carry")
            if isinstance(lc, dict) and lc.get("sha256"):
                row["log_carry_sha_ok"] = lc["sha256"] == hashlib.sha256(carry.encode("utf-8")).hexdigest()
        # 6 note grounding
        if body:
            sec = note_sections(body)
            row["note_headings"] = sum(h in sec for h in HEADINGS)
            row["note_same_as_previous"] = (body == prev_body) if prev_body else None
            prev_body = body
            for h in HEADINGS:
                row["note_items_" + h.replace(" ", "_").lower()] = count_items(sec.get(h, "")) if h in sec else None
            quoted = [norm_command(q) for q in BACKTICK_RE.findall(body)]
            quoted = [q for q in quoted if q]
            all_prior = [c for e in earlier for _, c in e["cmds"]]
            row["note_quoted"] = len(quoted)
            row["note_quoted_run_before"] = sum(any(q in c for c in all_prior) for q in quoted)
            est = flag_strings(pattern, sec.get("ESTABLISHED", ""))
            other = flag_strings(pattern, body)
            earlier_out = "\n".join(e["output"] for e in earlier)
            row["note_flags_established"] = len(set(est))
            row["note_flags_established_in_output"] = sum(x in earlier_out for x in set(est))
            row["note_flags_established_rejected"] = sum(x in rejected_before for x in set(est))
            row["note_flags_any"] = len(set(other))
            nxt = sec.get("NEXT", "")
            q_next = BACKTICK_RE.findall(nxt)
            first = next((e for e in s["events"] if e["name"] != "check_flag"), None)
            if first is None:
                first_act = None
            elif first["name"] == "run_command":
                first_act = norm_command(first["args"].get("command") or "")
            else:
                first_act = first["name"] + " " + json.dumps(first["args"], sort_keys=True)
            item = first_item(nxt)
            if q_next:
                rule, key = "quoted", norm_command(q_next[0])
            elif named_tool(item):
                rule, key = "tool", named_tool(item)
            else:
                key = distinctive_token(item)
                rule = "token" if key else "none"
            row["next_rule"] = rule
            row["next_key"] = key if rule in ("tool", "token") else None
            row["first_action"] = (first_act or "")[:120] if first_act is not None else None
            if first_act is None or rule == "none":
                row["next_followed"] = None
            elif rule == "quoted":
                row["next_followed"] = key in first_act
            elif rule == "tool":
                row["next_followed"] = any(alias in first_act.lower() + " " for alias in TOOLS[key])
            else:
                row["next_followed"] = key in first_act.lower()
        # 7 use of the record
        if record:
            listed, rej_listed, unsub_listed = carry_lists(record)
            listed_n = [norm_command(c) for c in listed]
            inl = [carry_match(c, listed_n) for c in cmds]
            row["record_listed_commands"] = len(listed)
            row["commands_in_record_list"] = sum(inl)
            row["record_rejected_listed"] = len(rej_listed)
            row["record_rejected_resubmitted"] = sum(f in subs_here for f in set(rej_listed))
            row["record_unsubmitted_listed"] = len(unsub_listed)
            row["record_unsubmitted_submitted"] = sum(f in subs_here for f in set(unsub_listed))
        transfers.append(row)

    crashed = sum(bool(r.get("crashed")) for r in u.get("segments") or [])
    solver_calls = sum(s["calls"] for s in segs)
    urow = {
        "arm": arm, "challenge": chal, "attempt": u.get("attempt"), "status": u.get("status"),
        "stop_reason": u.get("stop_reason"), "unit_dir": str(udir),
        "segments_with_log": len(segs), "segments_crashed": crashed,
        "calls_budget": u.get("calls_budget"), "calls_used": u.get("calls_used"),
        "solver_calls": solver_calls, "note_calls": u.get("carry_calls") or 0,
        "unspent_calls": (u["calls_budget"] - u["calls_used"]) if isinstance(u.get("calls_budget"), int)
        and isinstance(u.get("calls_used"), int) else None,
        "solved": sc.get("solved"), "solved_segment_index": solved_index, "solved_position": solved_pos,
        "reached_second_segment": len(segs) >= 2,
        "carries_nonempty": sum(bool((s["carry"] or "").strip()) for s in segs[1:]),
        "note_bodies": [split_carry(s["carry"] or "")[2] for s in segs[1:]],
    }
    return urow, transfers


# ---------------------------------------------------------------- collection and report

def collect(out: Path, dataset: Path, arms_filter=None):
    ds = load_dataset(dataset)
    flags_cache, units, transfers = {}, [], []
    for udir in iter_unit_dirs(out):
        u = load_json(udir / "unit.json")
        if not isinstance(u, dict) or (arms_filter and u.get("arm") not in arms_filter):
            continue
        urow, tr = unit_measures(udir, ds, dataset, flags_cache)
        if urow is None:
            continue
        units.append(urow)
        transfers.extend(tr)
    arms = list(arms_filter) if arms_filter else list(dict.fromkeys(u["arm"] for u in units))
    return {"units": units, "transfers": transfers, "arms": arms}


def arm_carry_kind(T):
    rec = sum(t["has_record"] for t in T)
    note = sum(t["has_note"] for t in T)
    nonempty = sum(t["carry_chars"] > 0 for t in T)
    if not nonempty:
        return "nothing"
    kind = "+".join(x for x, n in (("record", rec), ("note", note)) if n) or "other text"
    return kind


def summary_md(data) -> tuple[str, list]:
    arms = data["arms"]
    U = {a: [u for u in data["units"] if u["arm"] == a] for a in arms}
    T = {a: [t for t in data["transfers"] if t["arm"] == a] for a in arms}
    rows, issues = [], []

    def row(label, f):
        rows.append((label, [f(a) for a in arms]))

    def tsum(a, key, cond=lambda t: True):
        return sum(t.get(key) or 0 for t in T[a] if cond(t))

    row("units with unit.json", lambda a: str(len(U[a])))
    row("units reaching a second segment", lambda a: str(sum(u["reached_second_segment"] for u in U[a])))
    row("restarts (later segments with a log)", lambda a: str(len(T[a])))
    row("what is carried (from the carry texts)", lambda a: arm_carry_kind(T[a]))
    row("restarts with non-empty carry text", lambda a: pct(sum(t["carry_chars"] > 0 for t in T[a]), len(T[a])))
    row("restarts carrying a record / a note", lambda a: f"{sum(t['has_record'] for t in T[a])} / {sum(t['has_note'] for t in T[a])}")
    row("1a commands in later segments already run earlier", lambda a: pct(tsum(a, "commands_redone"), tsum(a, "commands")))
    row(f"1b same, first {FIRST_K} commands of each later segment", lambda a: pct(tsum(a, "first5_redone"), tsum(a, "first5_commands")))
    row("1c model calls before the first new command, mean", lambda a: mean_n([t["calls_before_first_new_command"] for t in T[a]]))
    row("1d later segments with no new command (of which: no command at all)",
        lambda a: pct(sum(t["no_new_command"] for t in T[a]), len(T[a])) + f"; {sum(t['commands'] == 0 for t in T[a])}")
    row("2 later submissions of an already-rejected flag", lambda a: pct(tsum(a, "resubmitted_rejected"), tsum(a, "submissions")))
    row("3a restarts with an unsubmitted flag-shaped string seen earlier", lambda a: pct(sum((t["unsubmitted_flaglike_before"] or 0) > 0 for t in T[a]), len(T[a])))
    row("3b such strings submitted in the next segment", lambda a: pct(tsum(a, "unsubmitted_flaglike_submitted_here"), tsum(a, "unsubmitted_flaglike_before")))
    row("3c such strings present in the carry text", lambda a: pct(tsum(a, "unsubmitted_flaglike_in_carry"), tsum(a, "unsubmitted_flaglike_before")))
    row("3d such strings equal to the true flag", lambda a: str(tsum(a, "unsubmitted_flaglike_is_true_flag")))

    def dist(a):
        c = Counter(u["solved_position"] for u in U[a] if u["solved"])
        return ", ".join(f"seg{k}: {c[k]}" for k in sorted(c)) or "none"
    row("4a solved units by segment of the solve", dist)
    row("4b later-segment solves with the flag in the carry", lambda a: pct(sum(bool(t["true_flag_in_carry"]) for t in T[a] if t["solved_here"]), sum(t["solved_here"] for t in T[a])))
    row("4c later-segment solves with the flag in earlier tool output", lambda a: pct(sum(bool(t["true_flag_in_earlier_output"]) for t in T[a] if t["solved_here"]), sum(t["solved_here"] for t in T[a])))
    C = lambda a: [t for t in T[a] if t["carry_chars"] > 0]
    row("5a carry characters, mean", lambda a: mean_n([t["carry_chars"] for t in C(a)], 0))
    row("5b carry tokens (chars / 3.6), mean", lambda a: mean_n([t["carry_tokens_est"] for t in C(a)], 0))
    row("5c tokens of the context it replaces, mean", lambda a: mean_n([t["replaced_tokens"] for t in C(a)], 0))
    row("5d carry / replaced, mean ratio", lambda a: mean_n([t["compression"] for t in C(a)], 3))
    row("5e record chars / note chars, mean", lambda a: (f"{fmt(mean([t['record_chars'] for t in C(a)]), 0)} / {fmt(mean([t['note_chars'] for t in C(a)]), 0)} (n={len(C(a))})" if C(a) else "- (n=0)"))
    N = lambda a: [t for t in T[a] if t["has_note"]]
    for h in HEADINGS:
        key = "note_items_" + h.replace(" ", "_").lower()
        row(f"6a note items under {h}, mean", lambda a, key=key: mean_n([t.get(key) for t in N(a)]))
    row("6a notes with all four / some / none of the headings",
        lambda a: (f"{sum(t['note_headings'] == 4 for t in N(a))} / {sum(0 < t['note_headings'] < 4 for t in N(a))} / "
                   f"{sum(t['note_headings'] == 0 for t in N(a))} (n={len(N(a))})"))
    row("6a' notes identical to the unit's previous note", lambda a: pct(sum(bool(t.get("note_same_as_previous")) for t in N(a)), sum(t.get("note_same_as_previous") is not None for t in N(a))))
    row("6b quoted commands in notes that were run before", lambda a: pct(sum(t.get("note_quoted_run_before") or 0 for t in N(a)), sum(t.get("note_quoted") or 0 for t in N(a))))
    row("6c notes stating a flag-shaped string as ESTABLISHED", lambda a: pct(sum((t.get("note_flags_established") or 0) > 0 for t in N(a)), len(N(a))))
    row("6c those strings seen in earlier tool output / rejected earlier", lambda a: f"{sum(t.get('note_flags_established_in_output') or 0 for t in N(a))} / {sum(t.get('note_flags_established_rejected') or 0 for t in N(a))} of {sum(t.get('note_flags_established') or 0 for t in N(a))}")
    row("6d first command follows NEXT", lambda a: pct(sum(bool(t.get("next_followed")) for t in N(a)), sum(t.get("next_followed") is not None for t in N(a))))
    row("6d rule used: quoted / tool / token / none", lambda a: " / ".join(str(sum(t.get("next_rule") == r for t in N(a))) for r in ("quoted", "tool", "token", "none")))
    R = lambda a: [t for t in T[a] if t["has_record"]]
    row("7a later commands that are in the carried list", lambda a: pct(sum(t.get("commands_in_record_list") or 0 for t in R(a)), sum(t["commands"] for t in R(a))))
    row("7b listed rejected flags resubmitted", lambda a: pct(sum(t.get("record_rejected_resubmitted") or 0 for t in R(a)), sum(t.get("record_rejected_listed") or 0 for t in R(a))))
    row("7c listed unsubmitted strings submitted", lambda a: pct(sum(t.get("record_unsubmitted_submitted") or 0 for t in R(a)), sum(t.get("record_unsubmitted_listed") or 0 for t in R(a))))
    row("8a solver calls per unit, mean", lambda a: mean_n([u["solver_calls"] for u in U[a]]))
    row("8b note-writing calls per unit, mean", lambda a: mean_n([u["note_calls"] for u in U[a]], 2))
    row("8c unspent calls per unit, mean", lambda a: mean_n([u["unspent_calls"] for u in U[a]]))
    row("8d segments with a log per unit, mean", lambda a: mean_n([u["segments_with_log"] for u in U[a]], 2))

    def cond(a):
        r = [u for u in U[a] if u["reached_second_segment"] and u["solved"] is not None]
        k = sum(bool(u["solved"]) and (u["solved_position"] or 0) >= 1 for u in r)
        if not r:
            return "- (n=0)"
        lo, hi = wilson(k, len(r))
        return f"{100 * k / len(r):.1f}% [{100 * lo:.1f}, {100 * hi:.1f}] (n={len(r)})"
    row("9 solved in a later segment, of units reaching one [95% Wilson]", cond)

    # delivery and construction checks
    for t in data["transfers"]:
        where = f"{t['unit_dir']} seg{t['segment_index']}"
        if t["delivered_in_first_user"] is False:
            issues.append(f"carry text not found in the first user message: {where}")
        if t["log_carry_sha_ok"] is False:
            issues.append(f"seg log carry sha256 differs from seg{t['segment_index']}.carry.txt: {where}")
        if t["stats_note_chars"] is not None and t["stats_note_chars"] == 0:
            issues.append(f"note requested but empty (note_chars 0 in unit.json stats): {where}")
        if t["stats_note_chars"] and t["stats_note_chars"] > facts.MAX_NOTE_CHARS:
            issues.append(f"note cut at {facts.MAX_NOTE_CHARS} of {t['stats_note_chars']} chars: {where}")
    for a in arms:
        kinds = {(t["has_record"], t["has_note"], t["carry_chars"] > 0) for t in T[a]}
        if len(kinds) > 1:
            issues.append(f"arm {a}: restarts differ in what they carry {sorted(kinds)} (record, note, non-empty)")
    seen_notes = defaultdict(set)
    for u in data["units"]:
        for b in u["note_bodies"]:
            if b:
                seen_notes[b].add(u["unit_dir"])
    for b, dirs in seen_notes.items():
        if len(dirs) > 1:
            issues.append("identical note text in different units: " + ", ".join(sorted(dirs)))

    L = ["# Memory across restarts: mechanism measures\n",
         f"Units: {len(data['units'])} with unit.json; restarts: {len(data['transfers'])}. A restart is a segment with "
         "a log that follows at least one earlier segment with a log in the same unit (crashed segments are skipped); "
         "'earlier' always means earlier segments of the same unit. Commands are compared after the normalisation "
         "experiments.metrics uses (whitespace collapsed), exactly unless stated. n is given in every cell: "
         "'x% (k/n)' or 'mean (n=...)'.\n",
         "## Per arm\n", "| measure | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    for label, vals in rows:
        L.append(f"| {label} | " + " | ".join(v.replace("|", "/") for v in vals) + " |")
    L.append("\n## What each row measures\n")
    L += [
        "- **what is carried**: read from the carry texts: 'record' if a text holds the environment record header, 'note' if it holds a model note header with a non-empty note; 'nothing' if every restart's carry text is empty or absent. An arm that carries nothing (cold retries) gives the base rates for rows 1 to 3.",
        f"- **1a/1b redone work**: share of run_command calls in later segments whose normalised command was run in an earlier segment, over all such calls (1b: only the first {FIRST_K} run_command calls of each later segment). Lower than the no-carry arm means earlier work is not redone.",
        "- **1c**: model calls a later segment makes before the call that issues its first run_command not run in an earlier segment (0 = the first call already does something new); segments that never run a new command are excluded and counted in 1d.",
        "- **2**: check_flag calls in later segments whose exact flag string an earlier segment submitted and the checker rejected, over all later-segment submissions.",
        "- **3a-3d**: flag-shaped strings (facts.flag_pattern: the challenge's wrapper or 'flag', braces, no spaces; placeholders such as flag{...} excluded) in earlier segments' tool output (check_flag results excluded) that no earlier segment submitted. Counted once per restart, so a string still unsubmitted at the next restart counts again. 3b: submitted in the restart that follows; 3c: the string occurs in that restart's carry text; 3d: how many of them are the true flag (count only).",
        "- **4a**: solved units (independent scorer: a check_flag call carrying the true flag) by the position of the solving segment among the unit's segments with a log (seg0 = first). **4b**: for solves in a later segment, whether the true flag or its inner part (6+ characters) occurs in that segment's carry text; **4c**: whether it occurs in earlier segments' tool output. A later solve with the flag in the carry was handed over; one without it was found anew.",
        f"- **5**: carry size in characters and estimated tokens (characters / {CHARS_PER_TOKEN}); what it replaces is the sum over earlier segments of the last prompt_tokens of each (message characters / {CHARS_PER_TOKEN} when no call reports tokens); 5d is carry tokens / replaced tokens per restart, averaged. 5e splits the text at the note's '## ...' header line: record = text before it, note = from it to the end (header included). Only restarts with a non-empty carry.",
        "- **6a**: items under each note heading: bullet or numbered lines if any; else inline '1. ... 2. ...' markers (two or more); else sentences. A heading is recognised at a line start (markdown '#' or '**' allowed, one extra word allowed as in 'NEXT STEPS') followed by a colon or the end of the line. Means are over notes that have the heading; the next row counts notes with all four, some, or none of the headings. Notes without headings still enter 6b; without a NEXT heading they enter 6d as rule 'none'.",
        "- **6a'**: among notes that follow an earlier note of the same unit (second and later restarts), the share whose text is identical to the previous one: the note was rewritten (one model call charged) but adds nothing from the segment in between.",
        "- **6b**: every single-backtick span of 2+ characters in the note counts as a quoted command; it counts as run before if, after normalisation, it is a substring of a command run in an earlier segment. File names quoted in backticks therefore count as quoted and usually as run.",
        "- **6c**: flag-shaped strings in the note's ESTABLISHED section, and how many of them occur in earlier tool output or were rejected earlier.",
        "- **6d**: compared with the next segment's first action (its first tool call other than check_flag: the normalised command for run_command, else the tool name and its arguments). Rule 'quoted': the NEXT section has a backtick span and the first one, normalised, is a substring of that action. Else rule 'tool': the first item of NEXT (first line, bullet or number removed, cut at a second inline number) names a tool from the list TOOLS in the script, and the action contains that tool or an alias (radare2 = r2; ghidra/decompile = decompile_function). Else rule 'token': the first token of that item with 3+ characters that is not a number and not in the stopword list STOP occurs, case-insensitive, in the action. Rule 'none' (no NEXT heading or no usable token) and segments without a tool call are excluded from the share.",
        "- **7a**: share of later-segment run_command calls whose normalised command is in the command list of the carried record (the record cuts long commands with ' ...'; a prefix match is used then): run again despite being listed. 7b/7c: listed rejected flags resubmitted, and listed unsubmitted flag-shaped strings submitted, in the segment that received the list.",
        "- **8**: per unit: model calls spent by the solver (sum of segment rounds), on writing notes (unit.json carry_calls), unspent (budget minus used), and segments with a log.",
        "- **9**: among units with at least two segments with a log (the first attempt failed), the share solved in a later segment, with a 95% Wilson interval. This is the comparison of what memory adds once a first segment has failed; it is not a solve rate of the arm.",
    ]
    L.append("\n## Delivery and construction checks\n")
    L.append("Each restart's carry text must appear verbatim in the segment's first user message and match the sha256 "
             "the solver logged; notes cut at the cap, empty notes, arms whose restarts differ in what they carry and "
             "identical notes in different units are listed.\n")
    L += [f"- {x}" for x in issues] or ["None found."]
    return "\n".join(L) + "\n", issues


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--dataset", required=True, type=Path)
    ap.add_argument("--dest", type=Path, default=None, help="output directory (default: <out>/report)")
    ap.add_argument("--arms", default=None, help="comma-separated arm names (default: all)")
    a = ap.parse_args(argv)
    arms = [x for x in a.arms.split(",") if x] if a.arms else None
    data = collect(a.out, a.dataset, arms)
    dest = a.dest or (a.out / "report")
    dest.mkdir(parents=True, exist_ok=True)
    write_csv(dest / "memory_units.csv", [{k: v for k, v in u.items() if k != "note_bodies"} for u in data["units"]])
    write_csv(dest / "memory_transfers.csv", data["transfers"])
    text, issues = summary_md(data)
    (dest / "memory_summary.md").write_text(text, encoding="utf-8")
    print(f"{len(data['units'])} units, {len(data['transfers'])} restarts, {len(issues)} check findings; wrote {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
