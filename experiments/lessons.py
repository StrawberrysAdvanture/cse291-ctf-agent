"""Memory across challenges: short, general lessons from the records of earlier attempts.

Usage:
  python -m experiments.lessons --out <dir> [--out <dir2> ...] --dataset <dataset.json> --dest <dir>
      [--per-category 6] [--batch-units 6] [--max-chars 1200] [--arms a,b,...] [--seed 291]

In the manner of ExpeL (Zhao et al., 2023): the records of many attempts on the development
challenges, solved and unsolved, are compressed into a few lessons per category that a new
attempt on a held-out challenge reads in its first message.

  1. Records: every finished unit (status done) becomes a record of at most about 2,500
     characters, built by code from the digest of its segment logs (experiments.digest):
     category, the kind of files (extensions and `file` output, never names), the actions in
     order with status and the start of their result, file names replaced by FILE1, FILE2, ...,
     and the outcome with the digest's signals. At most 4 units per challenge (seeded, a mix
     of solved and unsolved).
  2. Map: per category, batches of --batch-units records go to the model, which writes at most
     5 lessons per batch ("When <situation>, <do / avoid>, because <what the records show>").
  3. Reduce: per category, the batch lessons are merged into --per-category lessons; one more
     call over all categories writes at most 5 general lessons.
  4. Filter by code: lessons with a flag-shaped string, a development challenge's name or file
     name, a specific path under /home/ctfplayer/ctf_files/, a record placeholder (FILE1) or
     more than 45 words are dropped, with the reason kept in provenance.json.

The same self-hosted model writes the lessons (endpoint and model from CTF_CARRY_ENDPOINT,
CTF_CARRY_MODEL, key from CTF_KEY_FILE, as in experiments.facts); every call and its tokens
are counted. The true flags are read only to redact records and to check, before every
request, that none of them is in the prompt; a prompt that holds one raises.

Writes <dest>/<category>.md per category with lessons, <dest>/general.md and
<dest>/provenance.json.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from experiments.digest import (HIDDEN, compress_result, compress_tool, one_line, output_of, redact, unit_digest)
from experiments.facts import flag_pattern
from experiments.score import (INNER_MIN, _split_flag, content_text, iter_messages, iter_unit_dirs, load_dataset,
                               load_json, true_flag)

HEADING = "## Lessons from earlier challenges of this kind"
INTRO = {"category": "These lessons were written from the records of earlier attempts on other {category} "
                     "challenges, not this one.",
         "general": "These lessons were written from the records of earlier attempts on other challenges, "
                    "across categories, not this one."}
RECORD_CHARS = 2500
UNITS_PER_CHALLENGE = 4
MAP_LESSONS = 5
GENERAL_LESSONS = 5
MAX_WORDS = 45
REQUEST_WORDS = 35
CHARS_PER_TOKEN = 3.6
MAX_REQUEST_TOKENS = 10000      # the 7B model follows instructions better in short prompts
REPLY_TOKENS = 700
TEMPERATURE = {"map": 0.3, "reduce": 0.2, "general": 0.2}
FLAG_TOKEN = "[flag-shaped string]"
NAME_MIN = 5
CTF_PATH_RE = re.compile(r"(?:/home/ctfplayer|~)/ctf_files/(?!FILE\d)([A-Za-z0-9_][A-Za-z0-9_.\-]*)")
PLACEHOLDER_RE = re.compile(r"\bFILE\d+\b")
GENERIC_FLAG_RE = re.compile(r"\b[A-Za-z][\w\-]{0,19}\{[^{}\s]{1,200}\}")
ENDINGS = {"max_rounds": "the call budget ran out", "context_length": "the context limit was hit",
           "give_up": "the agent gave up", "solved": "solved", "error": "the segment crashed"}

SYSTEM = ("You read records of an AI agent's attempts at CTF (capture the flag) challenges and write short "
          "lessons for the same agent to use on new challenges.")
# Short, concrete instructions placed after the material: the 7B model follows them better there.
FORMAT = ('Reply with only a JSON list of strings, like ["When ..., ..., because ...", "When ..., ..., because ..."]. '
          "Do not write file names, FILE1-style placeholders, challenge names, flags or answers.")
MAP_PROMPT = """Records of {n} attempts by an agent at {category} CTF challenges (no network). Each record: the kind of files, the actions in order (call number, command -> [status] start of output), and the outcome. File names are replaced by FILE1, FILE2; flags are hidden.

{records}

TASK: Write at most {k} lessons for a NEW {category} challenge. Each lesson is one sentence: "When <situation>, <do this / avoid this>, because <what these records show>". Base each lesson on what the records show: what led to a solve, or what wasted calls or ended an attempt. A lesson must apply to other challenges, not just one.
""" + FORMAT
REDUCE_PROMPT = """Lessons about {category} CTF challenges, written from batches of records of earlier attempts. Each line gives the batch and how many records it came from.

{lessons}

TASK: Merge these into at most {k} lessons for a NEW {category} challenge. Keep the lessons the most records support, merge duplicates into one, drop lessons that fit only one challenge, most useful first. Each lesson is one sentence of at most {words} words: "When <situation>, <do this / avoid this>, because <reason>".
""" + FORMAT
GENERAL_PROMPT = """Lessons about CTF challenges, one list per category ({categories}), each written from records of earlier attempts.

{lessons}

TASK: Write at most {k} general lessons that hold in every category. Keep what several categories agree on, merge duplicates, most useful first. Each lesson is one sentence of at most {words} words: "When <situation>, <do this / avoid this>, because <reason>".
""" + FORMAT


# ---------------------------------------------------------------- secrets and names

class Secrets:
    """True flags of the dataset (only for redaction and the pre-request check), the public flag
    wrappers, and the challenge and file names that must not reach a lesson."""

    def __init__(self, dataset_path, ds):
        self.flags, wrappers, self.names = {}, set(), set()
        root = Path(dataset_path).expanduser().resolve().parent
        for name in sorted(ds):
            rec = ds[name] if isinstance(ds[name], dict) else {}
            self.add_name(name)
            self.add_name(rec.get("challenge"))
            cj = load_json(root / str(rec.get("path", "")) / "challenge.json") if rec.get("path") else None
            if isinstance(cj, dict):
                self.add_name(cj.get("name"))
                for f in cj.get("files") or []:
                    self.add_name(Path(str(f)).name)
                if isinstance(cj.get("flag_format"), str):
                    wrappers.add(cj["flag_format"])
            try:
                flag = true_flag(dataset_path, name, ds)
            except (KeyError, FileNotFoundError, ValueError, OSError):
                continue
            self.flags[name] = flag
            sp = _split_flag(flag)
            if sp and sp[0].strip():
                wrappers.add(sp[0].strip() + "{x}")          # the public wrapper only
        self.pattern = flag_pattern({}, [{"challenge": {"flag_format": w}} for w in sorted(wrappers)])
        # a flag cut short by a length limit ("flag{abc...") is still a flag
        self.open_pattern = re.compile(self.pattern.pattern.split(r"\{")[0] + r"\{[^{}\s]{3,}", re.IGNORECASE)
        self.flag_forms = {}
        for name, flag in self.flags.items():
            forms = {flag, json.dumps(flag)[1:-1]}
            sp = _split_flag(flag)
            if sp and len(sp[1]) >= INNER_MIN:
                forms |= {sp[1], json.dumps(sp[1])[1:-1]}
            if sp and len(sp[1]) >= 8:                   # the start of a flag, as a cut excerpt shows it
                forms.add(sp[0] + "{" + sp[1][:6])
            self.flag_forms[name] = sorted(f for f in forms if f)
        self.forms = sorted({f for fs in self.flag_forms.values() for f in fs}, key=len, reverse=True)

    def add_name(self, name):
        if isinstance(name, str) and len(name.strip()) >= NAME_MIN:
            self.names.add(name.strip())

    def scrub(self, text):
        """Every true-flag form and every flag-shaped string replaced."""
        for f in self.forms:
            text = text.replace(f, HIDDEN)
        text = self.pattern.sub(FLAG_TOKEN, text)
        text = GENERIC_FLAG_RE.sub(lambda m: FLAG_TOKEN if "flag" in m.group(0).lower() else m.group(0), text)
        return self.open_pattern.sub(FLAG_TOKEN, text)

    def scrub_obj(self, v):
        if isinstance(v, str):
            return self.scrub(v)
        if isinstance(v, dict):
            return {k: self.scrub_obj(x) for k, x in v.items()}
        if isinstance(v, list):
            return [self.scrub_obj(x) for x in v]
        return v

    def true_flag_in(self, text):
        """Name of a challenge whose true flag (or its inner part) is in text, else None."""
        return next((name for name, forms in sorted(self.flag_forms.items()) if any(f in text for f in forms)), None)

    def guard(self, text):
        hit = self.true_flag_in(text)
        if hit:
            raise ValueError(f"a true flag (challenge {hit}) is in a prompt; refusing to send it")

    def name_in(self, text):
        low = text.lower()
        for n in sorted(self.names, key=len, reverse=True):
            if re.search(r"(?<![a-z0-9])" + re.escape(n.lower()) + r"(?![a-z0-9])", low):
                return n
        return None


# ---------------------------------------------------------------- records

def unit_files(d, ds):
    """The challenge's file names: the first user message's list, else the dataset record."""
    chal = d["unit"].get("challenge")
    names = []
    first = next((s for s in d["segs"] if s["log"]), None)
    if first:
        for _, _, m in iter_messages(first["log"]):
            if m.get("role") == "user":
                mf = re.search(r"Files included in the challenge:\s*(.*)", content_text(m))
                if mf:
                    names = [x.strip() for x in mf.group(1).split(",") if x.strip()]
                break
    if not names:
        names = [str(x) for x in (ds.get(chal) or {}).get("files") or []]
    out = []
    for n in names:
        for v in (n, Path(n).name):
            if v and v not in out and v.lower() not in ("(none)", "none"):
                out.append(v)
    return out


def anonymizer(files, chal_names):
    """Replace file names (longest first) with FILE1.. and the challenge's own names with CHALLENGE."""
    tokens, subs = {}, []
    for n in files:
        base = Path(n).name
        if base not in tokens:
            tokens[base] = f"FILE{len(tokens) + 1}"
        subs.append((n, tokens[base]))
    for n in chal_names:
        if isinstance(n, str) and len(n) >= 4:
            subs.append((n, "CHALLENGE"))
    subs.sort(key=lambda s: len(s[0]), reverse=True)

    def apply(text):
        for old, new in subs:
            text = re.sub(r"(?<![A-Za-z0-9])" + re.escape(old) + r"(?![A-Za-z0-9])", new, text, flags=re.I)
        return text
    return apply


def file_kinds(d, files, anon, clean):
    files = sorted({Path(f).name for f in files})
    exts = sorted({(Path(f).suffix.lower() or "(no extension)") for f in files})
    outs = []
    for s in d["segs"]:
        for c in s["calls"]:
            for t in c["tools"]:
                cmd = (t["args"] or {}).get("command") if t["name"] == "run_command" else None
                if isinstance(cmd, str) and re.match(r"\s*file\s", cmd):
                    for line in str(t["result"].get("stdout") or "").splitlines():
                        if ":" in line:
                            desc = one_line(clean(line.split(":", 1)[1]), 80)
                            if desc and desc not in outs:
                                outs.append(desc)
    kinds = f"{len(files)} file(s); extensions {', '.join(exts) or '(none)'}"
    if outs:
        kinds += "; `file` says: " + "; ".join(anon(o) for o in outs[:4])
    return kinds


def redact_obj(v, flag):
    if isinstance(v, str):
        return redact(v, flag, False)
    if isinstance(v, dict):
        return {k: redact_obj(x, flag) for k, x in v.items()}
    if isinstance(v, list):
        return [redact_obj(x, flag) for x in v]
    return v


def clean_tool(t, d, secrets):
    """A tool call with every flag hidden BEFORE excerpts are cut, so that no cut-off flag start survives."""
    return dict(t, args=secrets.scrub_obj(redact_obj(t["args"], d["flag"])),
                raw=secrets.scrub_obj(redact_obj(t["raw"], d["flag"])),
                result=secrets.scrub_obj(redact_obj(t["result"], d["flag"])),
                result_text=secrets.scrub_obj(redact_obj(t["result_text"], d["flag"])))


def unit_solved(d):
    if d["sc"] is not None:
        return bool(d["sc"]["solved"])
    return bool(d["unit"].get("solved"))


def build_record(d, ds, secrets, max_chars=RECORD_CHARS):
    """(record text, solved). Built only from the digest's parsed logs, then anonymized and scrubbed."""
    u = d["unit"]
    files = unit_files(d, ds)
    chal = u.get("challenge")
    rec = ds.get(chal) or {}
    anon = anonymizer(files, [chal, rec.get("challenge")])
    clean = lambda text: secrets.scrub(redact(str(text or ""), d["flag"], False))
    solved = unit_solved(d)
    actions, offset, solved_at, final_steps = [], 0, None, []
    for s in d["segs"]:
        if len(d["segs"]) > 1:
            actions.append(f"-- segment {s['index']} (fresh container{', earlier records carried' if s['carry'] else ''})")
        if not s["log"]:
            actions.append("   (segment log missing: crashed)")
            continue
        for c in s["calls"]:
            n = offset + c["n"]
            if c.get("failed"):
                actions.append(f"c{n} model call failed: {one_line(clean(c['error']), 80)}")
                continue
            if not c["tools"]:
                actions.append(f"c{n} (no tool call) {one_line(clean(c['text']), 80)}")
                continue
            for t in c["tools"]:
                ts = clean_tool(t, d, secrets)
                line = f"c{n} {one_line(compress_tool(ts), 100)} -> {one_line(compress_result(ts), 90)}"
                actions.append(line)
                if t["name"] == "check_flag" and t["status"] == "correct" and solved_at is None and solved:
                    solved_at = n
                    final_steps = [a for a in actions[-4:-1] if not a.startswith("--")]
        offset += len(s["calls"])
    # collapse runs of identical lines (same action, same result), ignoring the call label
    coll, i = [], 0
    while i < len(actions):
        j = i
        key = actions[i].split(" ", 1)[-1]
        while j + 1 < len(actions) and actions[j + 1].split(" ", 1)[-1] == key:
            j += 1
        coll.append(actions[i] + (f"  [repeated {j - i} more time(s), same result]" if j > i else ""))
        i = j + 1
    sig = d["sig"]
    reasons = [str(s["rec"].get("finish_reason")) for s in d["segs"]]
    if solved:
        where = f"at model call c{solved_at}" if solved_at else "(call not located)"
        outcome = [f"OUTCOME: SOLVED {where} of {u.get('calls_used')} used (budget {u.get('calls_budget')}).",
                   "Final steps before the correct submission: " + (" | ".join(final_steps) or "(none)")]
    else:
        ends = "; ".join(f"seg{s['index']} {ENDINGS.get(r, r)}" for s, r in zip(d["segs"], reasons))
        outcome = [f"OUTCOME: UNSOLVED after {u.get('calls_used')} of {u.get('calls_budget')} model calls; "
                   f"stop {u.get('stop_reason')}; segments: {ends}."]
    nf = d["not_found"]
    outcome.append(
        f"Signals: flags submitted {len(d['submissions'])}, rejected {len(sig['rejected'])}; "
        f"flag-shaped strings in output never submitted {len(d['unsubmitted'])}; "
        f"true flag appeared in output and was not submitted: {'yes' if d['lost_at'] else 'no'}; "
        f"repeated tool calls {len(sig['repeat'])} (identical result {len(sig['ident_repeat'])}); "
        f"nonzero exits {len(sig['nonzero'])}; commands not found {sum(nf.values())}"
        + (f" ({', '.join(p for p, _ in nf.most_common(5))})" if nf else "")
        + f"; outputs cut by the cap {len(sig['capped'])}; replies without a tool call {len(sig['no_tool'])}; "
        f"calls after the last new action {sum(n for _, n, _, _ in d['after_new'])}.")
    head = [f"category {u.get('category')}; " + ("SOLVED" if solved else "UNSOLVED"),
            "files: " + file_kinds(d, files, anon, clean), "actions (call, tool call -> [status] start of result):"]

    def assemble(lines):
        text = "\n".join(head + lines + outcome)
        text = secrets.scrub(anon(redact(text, d["flag"], False)))
        return text

    text = assemble(coll)
    for first, last in ((10, 14), (6, 10), (4, 6), (2, 3), (0, 0)):
        if len(text) <= max_chars:
            break
        if len(coll) <= first + last:
            continue
        mid = [f"... {len(coll) - first - last} actions omitted ..."]
        text = assemble(coll[:first] + mid + (coll[-last:] if last else []))
    if len(text) > max_chars:
        text = text[:max_chars - 20].rstrip() + "\n[record cut]"
    return text, solved


# ---------------------------------------------------------------- worked examples (--cases)

CASE_HEADING = "## A worked example from another challenge of this kind"
CASE_INTRO = ("This is the record of an earlier solved attempt on a different {kind}, with file names replaced; "
              "it is shown as an example of a way of working, not as the answer to the present challenge.")
CASE_CHARS = 1800
CASE_CATEGORIES = ("crypto", "forensics", "misc", "rev")
CASE_FLAG, CASE_FLAG_LIKE = "<flag>", "FLAG_LIKE_STRING"
CASE_CLOSING = ("In the example, <flag> stands for the flag that appeared in the output; it is not a value "
                "to submit.")


def solve_call(d):
    """Agent model calls up to and including the one whose check_flag carried the true flag, counted
    across segments (failed calls included); None when the scorer does not count the unit solved."""
    if not (d["sc"] and d["sc"]["solved"]):
        return None
    offset = 0
    for s in d["segs"]:
        for c in s["calls"]:
            for t in c["tools"]:
                if t["name"] == "check_flag" and (t["args"] or {}).get("flag") == d["flag"]:
                    return offset + c["n"]
        offset += len(s["calls"])
    return None


def build_case(d, ds, secrets, intro, max_chars=CASE_CHARS):
    """The solved unit's steps in order, complete up to and including the correct check_flag, as
    "N. <tool/command> -> <status>: <short result>", within max_chars: result excerpts shrink first,
    then command excerpts, then middle steps go; the final steps are never dropped."""
    u = d["unit"]
    files = unit_files(d, ds)
    rec = ds.get(u.get("challenge")) or {}
    anon = anonymizer(files, [u.get("challenge"), rec.get("challenge")])
    clean = lambda text: secrets.scrub(redact(str(text or ""), d["flag"], False))
    steps, done = [], False
    for s in d["segs"]:
        if done:
            break
        if len(d["segs"]) > 1:
            steps.append(("sep", f"-- fresh start (attempt segment {s['index']}, container reset)"))
        for c in s["calls"] if s["log"] else []:
            for t in c["tools"]:
                ts = clean_tool(t, d, secrets)
                a = ts["args"] or {}
                if ts["name"] == "run_command" and isinstance(a.get("command"), str):
                    cmd = "$ " + a["command"]
                elif ts["name"] == "check_flag":
                    cmd = f"check_flag({a.get('flag')!r})"
                else:
                    cmd = f"{ts['name']}({json.dumps(a, sort_keys=True)})"
                result = "" if ts["name"] == "check_flag" else (output_of(ts["result"]) or "")   # status says it
                steps.append(("step", cmd, ts["status"], result))
                if t["name"] == "check_flag" and (t["args"] or {}).get("flag") == d["flag"]:
                    done = True
                    break
            if done:
                break
    head = [CASE_HEADING, intro, f"Category: {u.get('category')}. Files: {file_kinds(d, files, anon, clean)}.",
            "Steps (tool call -> status: start of the result):"]

    def assemble(cmd_lim, res_lim):
        lines, n = [], 0
        for x in steps:
            if x[0] == "sep":
                lines.append(x[1])
                continue
            n += 1
            body = f"{n}. {one_line(x[1], cmd_lim)} -> {x[2]}"
            if res_lim and x[3].strip():
                body += ": " + one_line(x[3], res_lim)
            lines.append(body)
        return lines

    def render_lines(lines):
        text = "\n".join(head + lines) + "\n"
        text = secrets.scrub(anon(redact(text, d["flag"], False)))
        return text.replace(HIDDEN, CASE_FLAG).replace(FLAG_TOKEN, CASE_FLAG_LIKE) + CASE_CLOSING + "\n"

    for cmd_lim, res_lim in ((120, 100), (100, 70), (90, 50), (80, 35), (70, 20), (60, 0), (45, 0)):
        lines = assemble(cmd_lim, res_lim)
        text = render_lines(lines)
        if len(text) <= max_chars:
            return text
    # still too long: drop the steps after the first two, oldest first; the final steps stay
    keep, k = 2, 0
    while len(text) > max_chars and keep + k + 1 < len(lines):
        k += 1
        text = render_lines(lines[:keep] + [f"... {k} steps omitted ..."] + lines[keep + k:])
    return text[:max_chars]


def case_problem(text, secrets):
    """Why a case text may not be shown, by the lessons' code filter, or None."""
    if secrets.true_flag_in(text):
        return "contains a true flag"
    if secrets.pattern.search(text) or secrets.open_pattern.search(text):
        return "flag-shaped string"
    name = secrets.name_in(text)
    if name:
        return f"names a development challenge or file ({name})"
    m = CTF_PATH_RE.search(text)
    if m:
        return f"specific path under /home/ctfplayer/ctf_files/ ({m.group(0)})"
    return None


def write_cases(by_chal, ds, secrets, dest, categories, prov):
    """One worked example per category from the solved unit with the fewest calls to the solve."""
    cands = []
    for us in by_chal.values():
        for u in us:
            n = solve_call(u["_d"])
            if n is not None:
                cands.append((n, u["run"], str(u["arm"]), str(u["challenge"]), int(u["attempt"] or 0), u))
    cands.sort(key=lambda c: c[:5])
    prov["candidates"] = [{"run": c[1], "arm": c[2], "challenge": c[3], "attempt": c[4],
                           "category": c[5]["category"], "solve_call": c[0]} for c in cands]
    prov["rejected"] = []

    def first_ok(pool, cat, fallback):
        for n, run, arm, chal, att, u in pool:
            kind = (f"challenge of another kind ({u['category']})" if fallback else f"{cat} challenge")
            text = build_case(u["_d"], ds, secrets, CASE_INTRO.format(kind=kind))
            why = case_problem(text, secrets)
            if why is None:
                return text, {"run": run, "arm": arm, "challenge": chal, "attempt": att,
                              "category": u["category"], "solve_call": n, "chars": len(text)}
            prov["rejected"].append({"run": run, "arm": arm, "challenge": chal, "attempt": att, "reason": why,
                                     "for": cat})
        return None, None

    for cat in categories:
        text, src = first_ok([c for c in cands if c[5]["category"] == cat], cat, False)
        fallback = text is None
        if fallback:            # no usable solve in this category: the fewest-calls solve of any other kind
            text, src = first_ok([c for c in cands if c[5]["category"] != cat], cat, True)
        if text is None:
            prov["cases"][cat] = None
            print(f"{cat}: no solved unit to show")
            continue
        secrets.guard(text)
        (dest / f"{cat}.md").write_text(text, encoding="utf-8")
        prov["cases"][cat] = dict(src, fallback=fallback)


def collect_units(outs, ds, dataset_path, arms, secrets, stats):
    """Records of finished units: {category: [record dict]}."""
    flags_cache, by_chal = {}, defaultdict(list)
    for out in outs:
        root = Path(out) / "units"
        if root.is_dir():
            for chal_dir in (p for a in sorted(root.iterdir()) if a.is_dir() for p in sorted(a.iterdir()) if p.is_dir()):
                for udir in sorted(p for p in chal_dir.iterdir() if p.is_dir() and re.match(r"^a\d+$", p.name)):
                    if not (udir / "unit.json").is_file():
                        stats["skipped_no_unit_json"] += 1
        for udir in iter_unit_dirs(out):
            unit = load_json(udir / "unit.json")
            if not isinstance(unit, dict):
                stats["skipped_unreadable"] += 1
                continue
            if unit.get("status") != "done":
                stats["skipped_not_done"] += 1
                continue
            if arms and unit.get("arm") not in arms:
                stats["skipped_arm"] += 1
                continue
            d = unit_digest(udir, ds, dataset_path, flags_cache)
            solved = unit_solved(d)
            by_chal[(str(unit.get("category")), str(unit.get("challenge")))].append(
                {"run": str(out), "arm": unit.get("arm"), "challenge": unit.get("challenge"),
                 "category": unit.get("category"), "attempt": unit.get("attempt"), "solved": solved, "_d": d,
                 "_unit": unit})
    return by_chal


def sample(units, seed, key, k=UNITS_PER_CHALLENGE):
    """At most k units, seeded, alternating solved and unsolved so both kinds are kept."""
    order = lambda u: (u["run"], str(u["arm"]), int(u["attempt"] or 0))
    if len(units) <= k:
        return sorted(units, key=order)
    rng = random.Random(f"{seed}:{key}")
    sol = sorted((u for u in units if u["solved"]), key=order)
    uns = sorted((u for u in units if not u["solved"]), key=order)
    rng.shuffle(sol)
    rng.shuffle(uns)
    picked = []
    while len(picked) < k and (sol or uns):
        for pool in (sol, uns):
            if pool and len(picked) < k:
                picked.append(pool.pop(0))
    return sorted(picked, key=order)


# ---------------------------------------------------------------- model calls

def parse_lessons(text):
    """A list of lesson strings from a reply, leniently: JSON, a bracketed JSON part, quoted
    strings, or list lines."""
    text = (text or "").strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    cands = [text] + ([fence.group(1)] if fence else [])
    for t in list(cands):
        a, b = t.find("["), t.rfind("]")
        if 0 <= a < b:
            cands.append(t[a:b + 1])
    for t in cands:
        try:
            v = json.loads(t)
        except (ValueError, TypeError):
            continue
        if isinstance(v, list):
            items = [x if isinstance(x, str) else (x.get("lesson") or x.get("text") if isinstance(x, dict) else None)
                     for x in v]
            items = [one_line(x, 2000) for x in items if isinstance(x, str) and x.strip()]
            if items:
                return dedupe(items)
    lines = []                                   # numbered or bulleted lines
    for line in text.splitlines():
        m = re.match(r"^\s*(?:[-*•]|\d+[.):]|\(\d+\))\s+(.*\S)", line)
        if m:
            item = re.sub(r"^\*\*[^*]{0,60}\*\*:?\s*", "", m.group(1)).strip().rstrip(",").strip().strip('"').strip()
            if item:
                lines.append(one_line(item, 2000))
    if lines:
        return dedupe(lines)
    quoted = re.findall(r'"((?:[^"\\]|\\.){20,})"', text)        # a broken JSON list
    if quoted:
        out = []
        for q in quoted:
            try:
                out.append(json.loads('"' + q + '"'))
            except ValueError:
                out.append(q)
        return dedupe([one_line(x, 2000) for x in out])
    sentences = [s for s in re.split(r"\n\s*\n|\n", text) if re.match(r"\s*When\b", s)]
    return dedupe([one_line(s, 2000) for s in sentences])


def dedupe(items):
    seen, out = set(), []
    for x in items:
        k = re.sub(r"\W+", " ", x.lower()).strip()
        if k and k not in seen:
            seen.add(k)
            out.append(x.strip())
    return out


def est_tokens(*texts):
    return int(sum(len(t) for t in texts) / CHARS_PER_TOKEN) + 1


class Caller:
    def __init__(self, client, model, secrets, prov):
        self.client, self.model, self.secrets, self.prov = client, model, secrets, prov

    def __call__(self, step, category, batch, prompt):
        self.secrets.guard(SYSTEM + "\n" + prompt)
        st = self.prov["calls"].setdefault(step, {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "errors": 0})
        st["calls"] += 1
        self.prov["prompts"].append({"step": step, "category": category, "batch": batch,
                                     "sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                                     "chars": len(prompt), "est_tokens": est_tokens(SYSTEM, prompt)})
        reply, err = "", None
        try:
            r = self.client.chat.completions.create(
                model=self.model, messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
                temperature=TEMPERATURE[step], max_tokens=REPLY_TOKENS,
                extra_body={"chat_template_kwargs": {"enable_thinking": False}})
            reply = (r.choices[0].message.content or "").strip()
            usage = getattr(r, "usage", None)
            st["prompt_tokens"] += int(getattr(usage, "prompt_tokens", 0) or 0)
            st["completion_tokens"] += int(getattr(usage, "completion_tokens", 0) or 0)
        except Exception as e:          # a server error loses this batch's lessons, recorded
            err = f"{type(e).__name__}: {one_line(str(e), 300)}"
            st["errors"] += 1
        self.prov["replies"].append({"step": step, "category": category, "batch": batch,
                                     "text": self.secrets.scrub(reply), "error": err})
        return parse_lessons(reply)


# ---------------------------------------------------------------- filter and output

def filter_lessons(lessons, secrets, step, category, prov):
    kept = []
    for x in lessons:
        reason = None
        words = len(x.split())
        if secrets.true_flag_in(x):
            reason = "contains a true flag"
        elif secrets.pattern.search(x) or GENERIC_FLAG_RE.search(x) and "flag" in GENERIC_FLAG_RE.search(x).group(0).lower():
            reason = "flag-shaped string"
        elif secrets.name_in(x):
            reason = f"names a development challenge or file ({secrets.name_in(x)})"
        elif CTF_PATH_RE.search(x):
            reason = f"specific path under /home/ctfplayer/ctf_files/ ({CTF_PATH_RE.search(x).group(0)})"
        elif PLACEHOLDER_RE.search(x):
            reason = "record placeholder (FILEn)"
        elif words > MAX_WORDS:
            reason = f"too long ({words} words > {MAX_WORDS})"
        if reason:
            prov["dropped"].append({"step": step, "category": category, "reason": reason,
                                    "lesson": secrets.scrub(x)})
        else:
            kept.append(x)
    return kept


def render(kind, category, lessons, max_chars):
    head = HEADING + "\n" + INTRO[kind].format(category=category) + "\n"
    text, used = head, []
    for x in lessons:
        line = f"{len(used) + 1}. {x}\n"
        if len(text) + len(line) > max_chars:
            break
        text += line
        used.append(x)
    return (text, used) if used else ("", [])


def map_batches(records, category, batch_units, max_tokens):
    """Batches of at most batch_units records whose prompt stays under max_tokens; a record that
    alone does not fit is cut."""
    batches, cur = [], []

    def prompt(rs):
        body = "\n\n".join(f"=== record {i} ({'solved' if r['solved'] else 'unsolved'}) ===\n{r['text']}"
                           for i, r in enumerate(rs, 1))
        return MAP_PROMPT.format(n=len(rs), category=category, k=MAP_LESSONS, records=body)

    for r in records:
        if cur and (len(cur) >= batch_units or est_tokens(SYSTEM, prompt(cur + [r])) > max_tokens):
            batches.append(cur)
            cur = []
        if not cur and est_tokens(SYSTEM, prompt([r])) > max_tokens:
            room = int(max_tokens * CHARS_PER_TOKEN) - len(SYSTEM) - len(prompt([dict(r, text="")])) - 20
            r = dict(r, text=r["text"][:max(0, room)] + "\n[record cut to fit the request]")
        cur.append(r)
    if cur:
        batches.append(cur)
    return [(b, prompt(b)) for b in batches]


def spread_solved(records, batch_units):
    """Order records so that the solved ones are dealt across the batches (they carry what worked)."""
    nb = max(1, -(-len(records) // max(1, batch_units)))
    sol = [r for r in records if r["solved"]]
    uns = [r for r in records if not r["solved"]]
    return [r for i in range(nb) for r in sol[i::nb] + uns[i::nb]]


def run_model(out, units):
    """(model, source) of the agent that produced a run: plan.yaml env.CTF_MODEL, else the arm configs."""
    plan = Path(out) / "plan.yaml"
    if plan.is_file():
        try:
            import yaml
            doc = yaml.safe_load(plan.read_text(encoding="utf-8")) or {}
            m = (doc.get("env") or {}).get("CTF_MODEL")
            if isinstance(m, str) and m.strip() and "$" not in m:
                return m.strip(), "plan.yaml env.CTF_MODEL"
        except Exception:          # an unreadable plan falls through to the unit records, said so below
            pass
    configs = sorted({str((u.get("arm_def") or {}).get("config")) for u in units if (u.get("arm_def") or {}).get("config")})
    if configs:
        return "unknown (arm config " + ", ".join(configs) + ")", "unit.json arm_def.config"
    return "unknown", "none"


def reduce_prompts(groups, category, k, max_tokens):
    """One reduce prompt, or several over parts of the lesson list when one would be too long."""
    def prompt(gs):
        body = "\n".join(f"batch {i} ({n} records): {x}" for i, (n, xs) in enumerate(gs, 1) for x in xs)
        return REDUCE_PROMPT.format(category=category, k=k, words=REQUEST_WORDS, lessons=body)
    parts, cur = [], []
    for g in groups:
        if cur and est_tokens(SYSTEM, prompt(cur + [g])) > max_tokens:
            parts.append(cur)
            cur = []
        cur.append(g)
    if cur:
        parts.append(cur)
    return [prompt(p) for p in parts]


def main(argv=None, client=None, model=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, action="append", type=Path)
    ap.add_argument("--dataset", required=True, type=Path)
    ap.add_argument("--dest", required=True, type=Path)
    ap.add_argument("--per-category", type=int, default=6)
    ap.add_argument("--batch-units", type=int, default=6)
    ap.add_argument("--max-chars", type=int, default=1200)
    ap.add_argument("--arms", default="")
    ap.add_argument("--seed", type=int, default=291)
    ap.add_argument("--max-request-tokens", type=int, default=MAX_REQUEST_TOKENS)
    ap.add_argument("--hide-prefix", action="append", default=[],
                    help="a directory prefix written as <project dir> in provenance.json (repeatable)")
    ap.add_argument("--cases", action="store_true",
                    help="worked examples instead of lessons: per category the record of the solved unit with "
                         "the fewest calls to the solve; no model calls, no general.md")
    ap.add_argument("--categories", default=",".join(CASE_CATEGORIES), help="categories written in --cases mode")
    a = ap.parse_args(argv)
    for o in a.out:
        if not (o / "units").is_dir():
            ap.error(f"--out {o} has no units/ directory")
    ds = load_dataset(a.dataset)
    secrets = Secrets(a.dataset, ds)
    arms = {x.strip() for x in a.arms.split(",") if x.strip()}
    stats = Counter()
    by_chal = collect_units(a.out, ds, a.dataset, arms, secrets, stats)

    prov = {"runs": [str(o) for o in a.out], "dataset": str(a.dataset), "seed": a.seed, "model": None,
            "args": {k: (str(v) if isinstance(v, Path) else ([str(x) for x in v] if isinstance(v, list) else v))
                     for k, v in vars(a).items()},
            "skipped": dict(stats), "units": {}, "calls": {}, "prompts": [], "replies": [], "dropped": [],
            "lessons": {}, "records": {}, "run_models": {}}
    run_units = defaultdict(list)
    for us in by_chal.values():
        for u in us:
            run_units[u["run"]].append(u["_unit"])
    for o in a.out:
        m, src = run_model(o, run_units.get(str(o), []))
        prov["run_models"][str(o)] = {"model": m, "source": src, "finished_units_used_or_sampled_from":
                                      len(run_units.get(str(o), []))}
    a.dest.mkdir(parents=True, exist_ok=True)
    for old in sorted(a.dest.glob("*.md")):         # this script's own earlier outputs only
        if old.read_text(encoding="utf-8", errors="replace").startswith((HEADING, CASE_HEADING)):
            old.unlink()
            print(f"removed earlier output {old}")
    if a.cases:
        prov.update(mode="cases", cases={})
        for k in ("lessons", "records", "prompts", "replies", "dropped"):
            prov.pop(k)
        cats = [c.strip() for c in a.categories.split(",") if c.strip()]
        write_cases(by_chal, ds, secrets, a.dest, cats, prov)
        return finish(a, prov, secrets, f"cases: {sum(1 for v in prov['cases'].values() if v)} of {len(cats)} "
                                       f"categories from {len(prov['candidates'])} solved units; no model calls")
    prov["mode"] = "lessons"
    by_cat = defaultdict(list)
    for (cat, chal) in sorted(by_chal):
        all_units = by_chal[(cat, chal)]
        for u in sample(all_units, a.seed, chal):
            # every unit's own names also count as names a lesson must not carry
            for f in unit_files(u["_d"], ds):
                secrets.add_name(Path(f).name)
            text, _ = build_record(u["_d"], ds, secrets)
            secrets.guard(text)
            u = {k: v for k, v in u.items() if k not in ("_d", "_unit")}
            u["source_model"] = prov["run_models"][u["run"]]["model"]
            u["text"] = text
            u["units_of_challenge"] = len(all_units)
            by_cat[cat].append(u)
    for r, info in prov["run_models"].items():          # finished (status done) units seen, and units used
        info["units_used"] = sum(1 for us in by_cat.values() for u in us if u["run"] == r)
    if not by_cat:
        print("no finished units found; nothing to distil")
    if by_cat:
        if client is None:
            from experiments.facts import _summary_client
            client, model = _summary_client()
            if hasattr(client, "with_options"):
                client = client.with_options(max_retries=0)      # every request is one counted call
        model = model or "unknown"
    prov["model"] = model
    call = Caller(client, model, secrets, prov)
    finals = {}
    for cat in sorted(by_cat):
        recs = sorted(by_cat[cat], key=lambda u: (u["challenge"], u["run"], str(u["arm"]), int(u["attempt"] or 0)))
        random.Random(f"{a.seed}:{cat}").shuffle(recs)        # batches mix challenges
        recs = spread_solved(recs, a.batch_units)              # and every batch gets its share of solves
        prov["units"][cat] = [{k: u[k] for k in ("run", "arm", "challenge", "attempt", "solved", "source_model")}
                              for u in recs]
        prov["records"][cat] = [{"challenge": u["challenge"], "arm": u["arm"], "attempt": u["attempt"],
                                 "text": u["text"]} for u in recs]
        groups = []
        for bi, (batch, prompt) in enumerate(map_batches(recs, cat, a.batch_units, a.max_request_tokens), 1):
            got = filter_lessons(call("map", cat, bi, prompt), secrets, "map", cat, prov)
            if got:
                groups.append((len(batch), got))
        if not groups:
            print(f"{cat}: no lessons survived the map step")
            continue
        prompts = reduce_prompts(groups, cat, a.per_category, a.max_request_tokens)
        lessons = []
        for pi, p in enumerate(prompts, 1):
            lessons += filter_lessons(call("reduce", cat, pi, p), secrets, "reduce", cat, prov)
        if len(prompts) > 1 and lessons:            # merge the partial reductions once more
            p = REDUCE_PROMPT.format(category=cat, k=a.per_category, words=REQUEST_WORDS,
                                     lessons="\n".join(f"part {i}: {x}" for i, x in enumerate(lessons, 1)))
            lessons = filter_lessons(call("reduce", cat, len(prompts) + 1, p), secrets, "reduce", cat, prov)
        lessons = lessons[:a.per_category]
        text, used = render("category", cat, lessons, a.max_chars)
        if used:
            (a.dest / f"{cat}.md").write_text(text, encoding="utf-8")
            finals[cat] = used
        prov["lessons"][cat] = used
    if finals:
        body = "\n".join(f"[{cat}] {x}" for cat in sorted(finals) for x in finals[cat])
        p = GENERAL_PROMPT.format(categories=", ".join(sorted(finals)), k=GENERAL_LESSONS, words=REQUEST_WORDS,
                                  lessons=body)
        gen = filter_lessons(call("general", "all", 1, p), secrets, "general", "all", prov)[:GENERAL_LESSONS]
        text, used = render("general", "", gen, a.max_chars)
        if used:
            (a.dest / "general.md").write_text(text, encoding="utf-8")
        prov["lessons"]["general"] = used
    t = finish(a, prov, secrets, "")
    print(f"records: {sum(len(v) for v in by_cat.values())} units in {len(by_cat)} categories; "
          f"model calls {prov['totals']['calls']} (errors {prov['totals']['errors']}), prompt tokens "
          f"{prov['totals']['prompt_tokens']}, completion tokens {prov['totals']['completion_tokens']}; "
          f"dropped {len(prov['dropped'])} lessons")
    return t


def finish(a, prov, secrets, note):
    """Check the outputs for true flags, write provenance.json with hidden path prefixes."""
    for path in sorted(a.dest.glob("*.md")):            # outputs never hold a true flag
        secrets.guard(path.read_text(encoding="utf-8"))
    prov["totals"] = {k: sum(v[k] for v in prov["calls"].values()) for k in ("calls", "prompt_tokens",
                                                                             "completion_tokens", "errors")}
    out_text = json.dumps(prov, indent=1, default=str)
    for prefix in sorted((p.rstrip("/") for p in a.hide_prefix if p.strip("/")), key=len, reverse=True):
        out_text = out_text.replace(prefix, "<project dir>")
    secrets.guard(out_text)
    (a.dest / "provenance.json").write_text(out_text, encoding="utf-8")
    if note:
        print(note)
    print(f"wrote {', '.join(p.name for p in sorted(a.dest.glob('*.md'))) or 'no .md files'} and provenance.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
