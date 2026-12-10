"""Memory pooled over many earlier attempts, built by code from what the environment returned.

The carried record of experiments/facts.py holds what ONE attempt's earlier segments did. This
module builds the same kind of memory from MANY finished attempts, in two scopes:

  challenge   One text per challenge, from the finished attempts on that same challenge (any
              arm): what the commands most attempts ran returned, the forms that failed there,
              the flags the checker rejected, and, when an attempt found the flag, the steps of
              the shortest such attempt. It states what is known about this challenge. A new
              attempt gets it in the first message of every segment (carry mode "pool" of
              experiments/run_matrix.py).
  general     One text per category plus general.md, from finished attempts on OTHER challenges
              (the development list): for each kind of error that came up often, how often it
              came up and the form that worked right after it; and, per program, the command
              form that returned output on the most challenges. File names are replaced by
              FILE. It states how to operate in this environment. A new attempt gets it through
              parameter.lessons_dir, like the lessons of experiments/lessons.py.

Nothing here is written by a model. Every line is a count or a copy of a command and of what
the environment returned for it. The error kinds are a fixed list recognised from the
environment's own messages (KINDS); which form "worked next" is read from the records.

The true flag of a challenge is read only to remove it: it and its inner part are replaced by
<flag> in every text written, before any text is shortened.

Usage:
  python -m experiments.pool --scope challenge --out <out> [--out <out2> ...] --dataset <dataset.json>
      --dest <dir> [--max-attempt N] [--max-chars 3200] [--hide-prefix <path> ...]
  python -m experiments.pool --scope general --out <out> [--out <out2> ...] --dataset <dataset.json>
      --dest <dir> [--forbid-list <challenge list>] [--max-chars 1800] [--hide-prefix <path> ...]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from experiments import facts, sanitize, score

HOME = "/home/ctfplayer"
LOOKAHEAD = 4               # tool calls after a failure in which a working form is looked for
MIN_KIND_UNITS = 3          # an error kind is listed when at least this many attempts met it
MAX_KINDS = 7
MAX_PROGRAMS = 10
CATEGORIES = ("crypto", "forensics", "misc", "rev", "pwn", "web")
# Programs left out of the lists of forms that returned output: they install software, and the
# sandbox has no network and no root, so their output is never about the challenge.
INSTALLERS = ("apt-get", "apt", "pip", "pip3", "sudo", "dpkg", "conda")

# kind -> the sentence that names it. classify() assigns them from the environment's messages.
KINDS = {
    "timeout": "A command ran until its time limit",
    "not_installed": "A program was not installed",
    "no_such_file": "A file was not found where the command looked",
    "permission": "Permission was denied",
    "syntax": "Code or quoting on the command line had a syntax error",
    "prompt": "A program printed its prompt and stopped, because a command cannot type into it",
    "unknown_tool": "A program was called as if it were a tool",
    "tool_error": "The decompiler or disassembler returned an error",
    "failed": "A command ended with an error status",
}
# How a form that worked differs from the form that failed just before it (relation()).
RELATIONS = {
    "full_path": "the same command with the file written as ~/ctf_files/FILE then worked",
    "cd_first": "the same command after `cd ~/ctf_files` then worked",
    "chmod": "`chmod +x` on the file first then worked",
    "script_file": "the code written to a file with createfile and run as a script then worked",
    "as_command": "the program run as a shell command with run_command then worked",
    "other": "another form of the same program then worked",
}
_RX = {
    "not_installed": re.compile(r"command not found|: not found\b"),
    "no_such_file": re.compile(r"No such file|cannot open|can't open file|cannot access|cannot stat"),
    "permission": re.compile(r"Permission denied"),
    "syntax": re.compile(r"SyntaxError|IndentationError|unexpected EOF while looking for matching|"
                         r"syntax error near unexpected token|unterminated string literal|"
                         r"syntax error: unexpected end of file"),
}
# The last line of the output is nothing but an interactive prompt (gdb, radare2, Python, sage, pdb).
_PROMPT = re.compile(r"(?:\(gdb\)(?: quit)?|(?:\[0x[0-9a-fA-F]+\]>\s*)+|>>>|sage:|\(Pdb\))")
_NOT_INSTALLED_NAME = re.compile(r"(?:bash: line \d+: |bash: |sh: \d+: |sh: )?([\w.+\-]+): (?:command )?not found")
_CTF_PATH = re.compile(r"(?:~|\$HOME|%s)/ctf_files/([^\s'\"|;&<>()`]+)" % re.escape(HOME))
_LONG = re.compile(r"[A-Fa-f0-9]{16,}|[A-Za-z0-9+=_\-]{28,}|\d{9,}")
_SKIP_WORDS = ("sudo", "nice", "time", "timeout", "env", "exec", "command")
_ALIASES = {"r2": "radare2", "python": "python3", "python2": "python3"}
# Written in place of a line that showed a flag in hex or base64 form (drop_encoded).
ENCODED_MARK = "(a line was removed here: it showed a flag in an encoded form)"
# The second pass of drop_encoded removes every line holding such a run: 16 or more characters of
# hex digits with the separators of score.HEX_SEP, or of base64 characters.
_ENCODED_RUN = re.compile(r"[0-9A-Fa-f](?:[0-9A-Fa-f:,]|\s|\\x|0x){14,}[0-9A-Fa-f]|[A-Za-z0-9+/=_-]{16,}")
_LIST_ITEM = re.compile(r"[ \t]*(?:[-*+]|\d{1,3}[.)])[ \t]+")    # kept in front of ENCODED_MARK
_HEX_SEP_ONE = re.compile(r"\s|[:,]|\\x|0x", re.I)                 # one separator of score.HEX_SEP
# The sanitizer's generic /home/<name> rule (this replacement and this check label) is not applied
# to pooled texts: such paths come from the challenges' files or from commands run with a wrong
# home directory, not from this machine, and the history variant shows failed commands as they were.
_HOME_SUB, _HOME_CHECK = "<HOME>", "/home path"


class PoolError(Exception):
    pass


# ----------------------------------------------------------------------------- small helpers
def one_line(text, limit):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= limit else text[:limit].rstrip() + " ..."


def masker(flags):
    """A function that removes true flags and their inner parts from a text.

    flags: one flag or several. Every flag of the dataset is given, not only the flag of the
    challenge a text is about: two challenges can share a file, and an attempt at one then
    prints or submits the other's flag. Call the function before a text is shortened. A flag
    that the harness's output cap already cut is caught by its first half followed by whatever
    is left of it."""
    if isinstance(flags, str) or flags is None:
        flags = [flags]
    parts = set()
    for flag in flags:
        if isinstance(flag, str) and flag.strip():
            parts.add(flag)
            m = re.fullmatch(r"([^{}]*)\{(.*)\}", flag.strip(), re.S)
            if m and len(m.group(2)) >= score.INNER_MIN:
                parts.add(m.group(2))
    if not parts:
        return lambda text: text
    longest_first = sorted(parts, key=len, reverse=True)
    whole = re.compile("|".join(re.escape(p) for p in longest_first))
    halves = [re.escape(p[:max(12, len(p) // 2)]) for p in longest_first if len(p) >= 16]
    cut = re.compile("(?:" + "|".join(halves) + r")[^\s`'\"]*") if halves else None

    def mask(text):
        if not isinstance(text, str):
            return text
        text = whole.sub("<flag>", text)
        return cut.sub("<flag>", text) if cut else text
    return mask


def canon(command):
    """One spelling per command: whitespace collapsed, the home directory written as ~."""
    return re.sub(r"\s+", " ", (command or "").replace(HOME + "/", "~/")).strip()


def _ext(name):
    base = name.rstrip("/").rsplit("/", 1)[-1]
    m = re.search(r"\.([A-Za-z0-9]{1,6})$", base)
    return "." + m.group(1).lower() if m and not base.startswith(".") else ""


def template(command, file_names=(), stems=False, limit=220):
    """The command with this challenge's file names replaced by FILE and long literals by <DATA>.

    stems: also replace a file name written without its extension (a shell command that names
    `weissman` for the file `weissman.csawlz`)."""
    t = canon(command)
    t = _CTF_PATH.sub(lambda m: "~/ctf_files/FILE" + _ext(m.group(1)), t)
    bases = {str(n).rstrip("/").rsplit("/", 1)[-1] for n in file_names}
    words = {(b, _ext(b)) for b in bases if len(b) >= 3}
    if stems:
        words |= {(b[:-len(_ext(b))], "") for b in bases if _ext(b) and len(b) - len(_ext(b)) >= 4}
    for name, ext in sorted(words, key=lambda w: len(w[0]), reverse=True):
        t = re.sub(r"(?<![\w./~\-])((?:\./)?)%s(?![\w\-])" % re.escape(name),
                   lambda m, e=ext: m.group(1) + "FILE" + e, t)
    t = _LONG.sub("<DATA>", t)
    return t if len(t) <= limit else t[:limit].rstrip() + " ..."


def program_of(command):
    """The program a command line runs first ("python3 -c" is kept apart from "python3")."""
    words = canon(command).replace("&&", " ; ").replace("||", " ; ").split()
    i = 0
    while i < len(words):
        w = words[i]
        if w == "cd" and i + 1 < len(words):            # "cd dir ;" or "cd dir &&" in front
            i += 2
            if i < len(words) and words[i] == ";":
                i += 1
            continue
        if w in _SKIP_WORDS or w == ";" or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=\S*", w) or \
                (i and words[i - 1] == "timeout" and re.fullmatch(r"[\d.]+[smh]?", w)):
            i += 1
            continue
        break
    if i >= len(words):
        return ""
    w = words[i].strip("'\"")
    if "/" in w:
        return "(a file run directly)"
    if w in ("python", "python3", "python2") and "-c" in words[i + 1:i + 3]:
        return "python3 -c"
    return _ALIASES.get(w, w)


def output_of(result):
    for key in ("stdout", "decompilation", "disassembly", "text", "stderr", "error"):
        value = result.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def error_text(result):
    return "\n".join(str(result.get(k) or "") for k in ("stderr", "error", "stdout")).strip()


_DECLARATION = re.compile(r"\s*[A-Za-z_][\w \t\*]*[ \t\*]\w+(?:\s*\[[^\]]*\])*;\s*")


def without_declarations(text):
    """A decompilation without the block of local variable declarations that opens the function
    body, so that a short excerpt reaches the statements."""
    lines = (text or "").splitlines()
    for i, line in enumerate(lines):
        if "{" in line:
            j = i + 1
            while j < len(lines) and (not lines[j].strip() or _DECLARATION.fullmatch(lines[j])):
                j += 1
            dropped = sum(1 for x in lines[i + 1:j] if x.strip())
            if dropped >= 3:
                return "\n".join(lines[:i + 1] + [f"/* {dropped} variable declarations */"] + lines[j:])
            break
    return text or ""


def ends_with_prompt(output):
    lines = [line.strip() for line in (output or "").splitlines() if line.strip()]
    return bool(lines) and _PROMPT.fullmatch(lines[-1]) is not None


def classify(tool, result):
    """ok, ok_silent, wrong_flag, flag_ok, or one of KINDS."""
    if tool == "check_flag":
        return "flag_ok" if result.get("correct") is True else "wrong_flag"
    if tool == "run_command":
        if result.get("timed_out"):
            return "timeout"
        text = error_text(result)
        rc = result.get("returncode")
        if rc == 0:
            # `file x` and a few others report a missing file with exit status 0
            if len(text) < 300 and re.search(r"\(No such file or directory\)", text):
                return "no_such_file"
            out = output_of(result)
            if ends_with_prompt(out):
                return "prompt"
            return "ok" if out.strip() else "ok_silent"
        if _RX["not_installed"].search(text):
            return "not_installed"
        for kind in ("no_such_file", "permission", "syntax"):
            if _RX[kind].search(text):
                return kind
        return "not_installed" if rc == 127 else "failed"
    error = result.get("error")
    if isinstance(error, str) and error.startswith("Unknown tool"):
        return "unknown_tool"
    if "error" in result:
        return "tool_error"
    return "ok" if output_of(result).strip() else "ok_silent"


def call_text(tool, args, names=(), as_template=True):
    """How a call is written in the memory text: a shell command, or tool(arguments)."""
    if tool == "run_command":
        c = args.get("command") if isinstance(args.get("command"), str) else ""
        return template(c, names, stems=True) if as_template else canon(c)
    shown = {k: v for k, v in args.items() if k not in ("contents", "timeout", "decode_escapes")}
    if tool in ("decompile_function", "disassemble_function") and "path" in shown:
        shown = {"path": shown["path"], "function": shown.get("function") or "main",      # the tools' default
                 **{k: v for k, v in shown.items() if k not in ("path", "function")}}
    bases = {str(n).rstrip("/").rsplit("/", 1)[-1] for n in names}
    for key in ("path",):       # one spelling for a challenge file, however the call named it
        v = shown.get(key)
        if isinstance(v, str) and v.rsplit("/", 1)[-1] in bases and "ctf_files" not in v:
            shown[key] = "~/ctf_files/" + v.rsplit("/", 1)[-1]
    text = ", ".join(f"{k}={json.dumps(v)}" for k, v in shown.items())
    text = template(text, names) if as_template else canon(text)
    return f"{tool}({text})"


# ----------------------------------------------------------------------------- loading
class Event:
    __slots__ = ("tool", "args", "result", "kind", "command", "form", "program", "output")

    def __init__(self, tool, args, result, names):
        self.tool, self.args, self.result = tool, args, result
        self.kind = classify(tool, result)
        self.command = call_text(tool, args, names, as_template=False)
        self.form = call_text(tool, args, names, as_template=True)
        self.program = program_of(args.get("command") or "") if tool == "run_command" else tool
        self.output = output_of(result)


class Unit:
    def __init__(self, source, unit, segments, logs, mask, names, info):
        self.source, self.unit = source, unit
        self.challenge, self.arm = unit["challenge"], unit["arm"]
        self.category = unit.get("category") or "unknown"
        self.id = (source, self.arm, self.challenge, unit.get("attempt"))
        self.mask = mask                    # removes every flag of the dataset
        self.names = names
        self.segments = segments            # [[Event, ...], ...] for the segments that count
        self.logs = logs
        self.info = info                    # the challenge's dataset fields, without the flag


def challenge_files(dataset_path, name, dataset):
    """File names of a challenge, from <dataset dir>/<path>/challenge.json (never the flag)."""
    cj = Path(dataset_path).expanduser().resolve().parent / dataset[name]["path"] / "challenge.json"
    record = score.load_json(cj)
    if not isinstance(record, dict):
        raise PoolError(f"challenge.json missing or unreadable for {name}: {cj}")
    return [str(f) for f in (record.get("files") or [])], \
           {k: v for k, v in record.items() if k in ("flag_format", "category", "name")}


def load_units(outs, dataset_path, max_attempt=None):
    """Finished units of the given output directories, with their tool calls classified."""
    dataset = score.load_dataset(dataset_path)
    units, skipped, known = [], Counter(), {}
    flags = {}
    for name in dataset:                    # every flag of the dataset, for masking only
        try:
            flags[name] = score.true_flag(dataset_path, name, dataset)
        except (OSError, KeyError, ValueError):
            skipped["dataset challenges without a readable flag"] += 1
    mask = masker(flags.values())
    for out in outs:
        out = Path(out)
        if not (out / "units").is_dir():
            raise PoolError(f"no units directory under {out}")
        for udir in score.iter_unit_dirs(out):
            u = score.load_json(udir / "unit.json")
            if not isinstance(u, dict) or u.get("status") != "done":
                skipped["not finished"] += 1
                continue
            if max_attempt is not None and int(u.get("attempt") or 0) >= max_attempt:
                skipped["attempt beyond --max-attempt"] += 1
                continue
            chal = u["challenge"]
            if chal not in dataset:
                raise PoolError(f"{udir}: challenge {chal} is not in the dataset {dataset_path}")
            if chal not in flags:
                raise PoolError(f"{udir}: the flag of {chal} cannot be read, so its texts cannot be checked")
            if chal not in known:
                known[chal] = challenge_files(dataset_path, chal, dataset)
            names, info = known[chal]
            segs, logs = [], []
            for s in u.get("segments") or []:
                if not isinstance(s, dict) or s.get("crashed") or not s.get("logfile"):
                    continue
                log = score.load_json(udir / s["logfile"])
                if not isinstance(log, dict):
                    raise PoolError(f"{udir / s['logfile']}: a counted segment has no readable log")
                logs.append(log)
                segs.append([Event(t, a, r, names) for t, a, r in facts.tool_events(log)])
            units.append(Unit(str(out), u, segs, logs, mask, names, info))
    if not units:
        raise PoolError("no finished unit found in " + ", ".join(str(o) for o in outs))
    return units, dict(skipped), flags


def find_repair(seg, i):
    """The first later call in the segment that worked with the same program, or None."""
    bad = seg[i]
    wanted = _ALIASES.get(bad.tool, bad.tool) if bad.kind == "unknown_tool" else bad.program
    for j in range(i + 1, min(len(seg), i + 1 + LOOKAHEAD)):
        e = seg[j]
        if e.form == bad.form:
            continue
        if bad.kind == "permission" and e.program == "chmod" and e.kind in ("ok", "ok_silent"):
            return e
        if e.kind != "ok":
            continue
        if wanted and e.program == wanted and e.tool == ("run_command" if bad.kind == "unknown_tool" else bad.tool):
            return e
        if bad.kind == "syntax" and bad.program == "python3 -c" and e.program == "python3":
            return e
    return None


def relation(bad, good):
    """How the form that worked differs from the form that failed (a key of RELATIONS)."""
    if bad.kind == "unknown_tool":
        return "as_command"
    if good.program == "chmod" or re.match(r"chmod \+x \S+ (&&|;) ", good.form):
        return "chmod"
    full = re.sub(r"(?<![\w./~\-])(?:\./)?FILE", "~/ctf_files/FILE", bad.form)
    if full != bad.form and good.form == full:
        return "full_path"
    if re.match(r"cd ~/ctf_files/?\s*(&&|;)", good.form) and not bad.form.startswith("cd "):
        return "cd_first"
    if bad.program == "python3 -c" and good.program == "python3":
        return "script_file"
    return "other"


# ----------------------------------------------------------------------------- scope: general
def mine_general(units):
    """Counts per error kind (with the forms that worked next, by relation) and, per category
    and program, the forms that returned output."""
    kinds = {k: {"units": set(), "challenges": set(), "bad": defaultdict(set), "names": Counter(),
                 "relations": defaultdict(lambda: {"challenges": set(), "count": 0, "pairs": defaultdict(set)})}
             for k in KINDS}
    forms = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))  # category -> program -> form -> entry
    for u in units:
        for seg in u.segments:
            for i, e in enumerate(seg):
                if e.kind in kinds:
                    k = kinds[e.kind]
                    k["units"].add(u.id)
                    k["challenges"].add(u.challenge)
                    bad = u.mask(e.form)
                    k["bad"][bad].add(u.challenge)
                    if e.kind == "not_installed":
                        m = _NOT_INSTALLED_NAME.search(error_text(e.result))
                        if m and re.fullmatch(r"[a-z][a-z0-9_+.\-]{1,24}", m.group(1)):
                            k["names"][m.group(1)] += 1
                    if e.kind == "unknown_tool" and re.fullmatch(r"[A-Za-z][\w.+\-]{1,24}", e.tool):
                        k["names"][e.tool] += 1
                    fix = find_repair(seg, i)
                    if fix is not None:
                        r = k["relations"][relation(e, fix)]
                        r["challenges"].add(u.challenge)
                        r["count"] += 1
                        r["pairs"][(bad, u.mask(fix.form))].add(u.challenge)
                elif e.kind == "ok" and e.program and e.program not in INSTALLERS:
                    # one form whatever the file's extension; the commonest spelling is what is shown
                    form = u.mask(e.form)
                    entry = forms[u.category][e.program][re.sub(r"FILE\.[a-z0-9]{1,6}\b", "FILE", form)]
                    entry.setdefault("challenges", set()).add(u.challenge)
                    entry.setdefault("spellings", Counter())[form] += 1
    return kinds, forms


def render_general(units, kinds, max_chars):
    n_units, n_chals = len(units), len({u.challenge for u in units})
    lines = ["## What earlier attempts on other challenges show about this environment",
             f"Compiled by code from the records of {n_units} earlier attempts on {n_chals} other challenges, "
             "not this one: the kinds of error that came up most often and, where the records show one, the "
             "form that worked right after. FILE stands for a challenge file. Shell commands are run with "
             "the run_command tool."]
    listed = [k for k in KINDS if k != "failed" and len(kinds[k]["units"]) >= MIN_KIND_UNITS]
    ranked = sorted(listed, key=lambda k: (-len(kinds[k]["units"]), k))[:MAX_KINDS]
    for n, kind in enumerate(ranked, start=1):
        k = kinds[kind]
        line = f"{n}. {KINDS[kind]} (in {len(k['units'])} attempts on {len(k['challenges'])} challenges)."
        names = [name for name, c in k["names"].most_common(8) if c >= 2]
        if names:
            line += (" Not installed: " if kind == "not_installed" else " Called as tools: ") + ", ".join(names) + "."
        # the relation seen on the most challenges; "another form" only when nothing more specific exists
        rel, r = max(k["relations"].items(), default=(None, None),
                     key=lambda kv: (kv[0] != "other", len(kv[1]["challenges"]), kv[1]["count"], kv[0]))
        if r is not None and r["count"] >= MIN_KIND_UNITS:
            # The example is the pair seen on the most challenges. Only its working form is
            # printed: in the first held-out replicate the model re-ran commands that the
            # carried record listed as failed, so a form that failed is not shown as code.
            (bad, good), _ = max(r["pairs"].items(),
                                 key=lambda kv: (len(kv[1]), "FILE" in kv[0][1], -len(kv[0][1]), kv[0]))
            line += f" In {r['count']} cases {RELATIONS[rel]}, for example `{good}`."
        lines.append(line)
    if len(lines) == 2:
        lines.append("No kind of error was met often enough to list.")
    return _fit(lines, max_chars, keep=2)


def render_category(units, forms, category, max_chars):
    mine = [u for u in units if u.category == category]
    if not mine:
        return ""
    n_chals = len({u.challenge for u in mine})
    lines = [f"## Command forms that returned output on earlier {category} challenges",
             f"Compiled by code from the records of {len(mine)} earlier attempts on {n_chals} other {category} "
             "challenges, not this one. For each program, the form that returned output on the most "
             "challenges, with the number of challenges. FILE stands for a challenge file."]
    best = []
    for program, by_form in forms.get(category, {}).items():
        named = {f: e for f, e in by_form.items() if "FILE" in f}       # forms that act on a challenge file
        if not named:
            continue
        form, entry = max(named.items(), key=lambda kv: (len(kv[1]["challenges"]), -len(kv[0]), kv[0]))
        # the extension is shown only when every run of the form had the same one (tshark on .pcap)
        spelling = next(iter(entry["spellings"])) if len(entry["spellings"]) == 1 else form
        reach = len(set().union(*(e["challenges"] for e in named.values())))
        best.append((len(entry["challenges"]), reach, program, spelling))
    best.sort(key=lambda b: (-b[0], -b[1], b[2]))
    shown = [b for b in best if b[0] >= 2][:MAX_PROGRAMS] or best[:3]
    for n, _, _, form in shown:
        lines.append(f"- `{form}` ({n} challenge{'s' if n != 1 else ''})")
    return _fit(lines, max_chars, keep=2)


def _fit(lines, max_chars, keep):
    """Drop list items from the end until the text fits; the first `keep` lines always stay."""
    lines = list(lines)
    while len("\n".join(lines)) > max_chars and len(lines) > keep + 1:
        lines.pop()
    return "\n".join(lines)


# ----------------------------------------------------------------------------- scope: challenge
def _by_attempts(table, at_most):
    """Entries seen in at least two attempts, most attempts first; all entries when there are none."""
    ranked = sorted(table.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    return ([kv for kv in ranked if len(kv[1]) >= 2] or ranked)[:at_most]


def render_challenge(units, max_chars, history=False):
    """The pooled text for one challenge from its finished units (all on that challenge).

    history=False: only what is known, with the calls that showed it (calls that returned
    output, flag-shaped strings never submitted, the working steps of a solved attempt).
    history=True: the same, plus what was tried without success (the forms that failed most
    often and the flags the checker rejected), as the carried record of facts.py lists them."""
    mask = units[0].mask
    n = len(units)
    calls = sum(int(u.unit.get("calls_used") or 0) for u in units)
    solved = [u for u in units if u.unit.get("solved")]
    ran, failed, shown, shown_bad = defaultdict(set), defaultdict(set), {}, {}
    fixes = defaultdict(Counter)
    rejected, unsubmitted = Counter(), Counter()
    for u in units:
        for s in facts.collect(u.logs, u.info)["unsubmitted"]:
            unsubmitted[s] += 1
        for seg in u.segments:
            for i, e in enumerate(seg):
                if e.kind == "wrong_flag":
                    f = e.args.get("flag")
                    if isinstance(f, str) and f.strip():
                        rejected[f.strip()] += 1
                elif e.kind == "ok" and e.tool != "createfile":
                    ran[e.command].add(u.id)
                    out = without_declarations(e.output) if e.tool == "decompile_function" else e.output
                    shown.setdefault(e.command, Counter())[out] += 1
                elif e.kind in KINDS:
                    failed[e.command].add(u.id)
                    shown_bad.setdefault(e.command, Counter())[error_text(e.result) or e.kind] += 1
                    fix = find_repair(seg, i)
                    if fix is not None:
                        fixes[e.command][fix.command] += 1

    def text_of(command, limit, table=shown):
        return one_line(mask(table[command].most_common(1)[0][0]), limit)

    head = [f"## What {n} earlier attempts at this challenge found",
            f"{n} earlier attempts at this challenge ({calls} model calls in total) were made before this one; "
            + (f"{len(solved)} of them found the flag." if solved else "none of them found the flag.")
            + " The container is new: files they created do not exist. Everything below was recorded by the "
              "environment, not guessed. Shell commands are run with the run_command tool."]

    # A decompilation supersedes the disassembly of the same function of the same file.
    for cmd in [c for c in ran if c.startswith("disassemble_function(")]:
        if cmd.replace("disassemble_function(", "decompile_function(", 1) in ran:
            del ran[cmd]

    def section(limit_top, limit_rest, n_ran, n_failed):
        parts = list(head)
        rows = []
        for rank, (cmd, ids) in enumerate(_by_attempts(ran, n_ran)):
            limit = limit_top if rank < 3 else limit_rest
            if cmd.startswith("decompile_function("):
                limit = int(limit * 2.5)            # source-like text: the most reusable output
            rows.append(f"- `{one_line(mask(cmd), 200)}` ({len(ids)} attempts) -> {text_of(cmd, limit)}")
        if rows:
            parts.append("What the calls most attempts made returned:\n" + "\n".join(rows))
        if history:
            rows = []
            for cmd, ids in _by_attempts(failed, n_failed):
                row = f"- `{one_line(mask(cmd), 160)}` ({len(ids)} attempts) -> {text_of(cmd, 100, shown_bad)}"
                if fixes.get(cmd):
                    row += f"; `{one_line(mask(fixes[cmd].most_common(1)[0][0]), 160)}` then worked"
                rows.append(row)
            if rows:
                parts.append("Forms that failed here:\n" + "\n".join(rows))
            if rejected:
                parts.append("Flags that were submitted and rejected (wrong): "
                             + ", ".join(f"`{one_line(mask(f), 80)}`" for f, _ in rejected.most_common(12)) + ".")
        candidates = [mask(s) for s, _ in unsubmitted.most_common(8) if "<flag>" not in mask(s)]
        if candidates:
            parts.append("Flag-shaped strings that appeared in output and were never submitted: "
                         + ", ".join(f"`{one_line(s, 80)}`" for s in candidates) + ".")
        if solved:
            best = min(solved, key=lambda u: (int(u.unit.get("calls_used") or 0), str(u.id)))
            steps = []
            for seg in best.segments:
                if any(e.kind == "flag_ok" for e in seg):
                    for e in seg:
                        if e.kind == "flag_ok":
                            steps.append("check_flag(<flag>) -> correct")
                            break
                        if e.kind in ("ok", "ok_silent"):       # only the steps that worked
                            steps.append(f"`{one_line(mask(e.command), 200)}` -> "
                                         f"{one_line(mask(e.output), 120) or '(no output)'}")
            if steps:
                parts.append("Steps that worked in the shortest earlier attempt that found the flag (the flag "
                             "is written <flag> here; it has to be read from the output again):\n"
                             + "\n".join(f"{i}. {s}" for i, s in enumerate(steps, start=1)))
        return "\n\n".join(parts)

    text = ""
    for args in ((280, 140, 8, 5), (160, 100, 8, 5), (120, 80, 6, 4), (80, 60, 5, 3), (60, 40, 3, 2)):
        text = section(*args)
        if len(text) <= max_chars:
            break
    if len(text) > max_chars:
        text = text[:max_chars].rsplit("\n", 1)[0]
    stats = {"units": n, "solved_units": len(solved), "model_calls": calls, "calls_with_output": len(ran),
             "calls_failed": len(failed), "rejected_flags": len(rejected), "chars": len(text)}
    return text, stats


# ----------------------------------------------------------------------------- writing
def _commit():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _hide(text, prefixes):
    for p in prefixes:
        text = text.replace(p.rstrip("/"), "<project dir>")
    return text


def without_host_details(text):
    """The text with this machine's user name, paths and host names replaced by the rules of the
    bundle sanitizer (sanitize.SUBS, read at each call, without the /home rule), and the number
    of lines that changed."""
    cleaned = text
    for rx, rep in sanitize.SUBS:
        if rep != _HOME_SUB:
            cleaned = rx.sub(rep, cleaned)
    if cleaned == text:
        return text, 0
    return cleaned, sum(a != b for a, b in zip(text.split("\n"), cleaned.split("\n")))


def encoded_finder(flags):
    """A function (text, among=None) -> {flag: [challenges]} for the flags of the dataset that
    appear in text in hex or base64 form; among: look only for these flags.

    flags: challenge -> flag. The two forms are those of score.flag_form_matcher, made from its
    own parts. That function reports a plain-text match first and looks no further, so a flag
    also present as plain text would hide its encoded forms; here only the encoded forms are
    looked for. Each distinct flag is prepared once.

    The hex test of score is run only where it can match: a hex form of a target, with its
    separators taken out and its digits lowercased, is the target's hex written out, so the
    text with every separator taken out and lowercased then holds that string."""
    tests = {}
    for chal, flag in sorted(flags.items()):
        if isinstance(flag, str) and flag.strip():
            if flag not in tests:
                targets = [p.encode("utf-8") for p in score._flag_parts(flag) if p]
                tests[flag] = ([], targets, [(t.hex(), score._hex_pattern(t)) for t in targets])
            tests[flag][0].append(chal)
    every = [t for _, targets, _ in tests.values() for t in targets]

    def find(text, among=None):
        chosen = tests if among is None else among
        if not text or not chosen:
            return {}
        # one base64 pass for all the flags looked for; almost always False
        b64 = score._base64_holds(text, every if among is None else [t for f in among for t in tests[f][1]])
        digits = _HEX_SEP_ONE.sub("", text).lower()
        hits = {}
        for flag in chosen:
            chals, targets, hexes = tests[flag]
            if any(h in digits and r.search(text) for h, r in hexes) or (b64 and score._base64_holds(text, targets)):
                hits[flag] = chals
        return hits
    return find


def drop_encoded(text, find, where):
    """The text with every line that shows a flag of the dataset in hex or base64 form replaced
    by ENCODED_MARK, and the number of lines replaced. A text without such a form is returned
    as it is.

    find: the function of encoded_finder(). A form can run across a line break, where no single
    line shows it; if the text still holds one after the lines that do are replaced, every line
    with a run of 16 or more hex or base64 characters is replaced too. PoolError, naming the
    file and not the flag, if a form is left after that."""
    hits = find(text)
    if not hits:
        return text, 0
    lines = text.split("\n")
    replaced = set()

    def replace(test):
        for i, line in enumerate(lines):
            if i not in replaced and test(line):
                item = _LIST_ITEM.match(line)           # a list item stays a list item
                lines[i] = (item.group(0) if item else "") + ENCODED_MARK
                replaced.add(i)

    replace(lambda line: find(line, hits))
    if find("\n".join(lines)):
        replace(_ENCODED_RUN.search)
        if find("\n".join(lines)):
            raise PoolError(f"{where}: a flag of the dataset in hex or base64 form runs across lines "
                            "that could not be removed")
    return "\n".join(lines), len(replaced)


def _check_clean(text, flags, where, find=None):
    """PoolError naming the file if the text still holds a flag of the dataset, as plain text or
    in hex or base64 form, or a detail of this machine (sanitize.CHECKS, read at each call,
    without the /home check). The message names the challenge or the kind of detail, never the
    text found nor the configured name, which the sanitizer's labels hold."""
    for chal, flag in flags.items():
        if flag and flag in text:
            raise PoolError(f"{where}: the text still holds the true flag of {chal}")
    hits = (find or encoded_finder(flags))(text)
    if hits:
        chals = ", ".join(sorted(c for cs in hits.values() for c in cs))
        raise PoolError(f"{where}: the text still holds the true flag of {chals} in hex or base64 form")
    for label, rx in sanitize.CHECKS:
        if label != _HOME_CHECK and rx.search(text):
            kind = ("user name" if label == "user name" else "host name" if label.startswith("host ")
                    else "machine path" if label.endswith(" path") else "machine detail")
            raise PoolError(f"{where}: the text still holds a detail of this machine ({kind})")


def build(scope, outs, dataset_path, dest, max_attempt=None, max_chars=None, forbid_list=None, hide_prefix=(),
          history=False):
    units, skipped, flags = load_units(outs, dataset_path, max_attempt)
    if forbid_list:
        from experiments.run_matrix import read_challenges
        forbidden = set(read_challenges(forbid_list))
        hit = sorted({u.challenge for u in units} & forbidden)
        if hit:
            raise PoolError(f"{len(hit)} source challenges are on the forbidden list {forbid_list}: "
                            + ", ".join(hit[:5]))
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    files, detail = {}, {}
    if scope == "general":
        limit = max_chars or 1800
        kinds, forms = mine_general(units)
        files["general.md"] = render_general(units, kinds, limit)
        for category in CATEGORIES:
            text = render_category(units, forms, category, limit)
            if text:
                files[f"{category}.md"] = text
        detail = {"kinds": {k: {"units": len(v["units"]), "challenges": len(v["challenges"]),
                                "worked_next": {rel: r["count"] for rel, r in sorted(v["relations"].items())}}
                            for k, v in kinds.items()}}
    elif scope == "challenge":
        limit = max_chars or 3200
        by_chal = defaultdict(list)
        for u in units:
            by_chal[u.challenge].append(u)
        detail = {"per_challenge": {}}
        for chal, group in sorted(by_chal.items()):
            text, stats = render_challenge(group, limit, history)
            files[f"{chal}.md"] = text
            detail["per_challenge"][chal] = stats
        detail["history"] = history
    else:
        raise PoolError(f"unknown scope {scope!r}")
    find = encoded_finder(flags)
    hosted, encoded = {}, {}
    for name, text in list(files.items()):
        text, n = without_host_details(text)
        if n:
            hosted[name] = n
        text, n = drop_encoded(text, find, name)
        if n:
            encoded[name] = n
        files[name] = text
        _check_clean(text, flags, name, find)
        (dest / name).write_text(text.rstrip() + "\n", encoding="utf-8")
    by_source = Counter((u.source, u.arm) for u in units)
    provenance = {
        "scope": scope, "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "code_commit": _commit(),
        "sources": [{"out": _hide(src, hide_prefix), "arm": arm, "units": n}
                    for (src, arm), n in sorted(by_source.items())],
        "dataset": _hide(str(dataset_path), hide_prefix), "max_attempt": max_attempt, "max_chars": max_chars,
        "units_used": len(units), "challenges": len({u.challenge for u in units}), "skipped": skipped,
        "files": {name: {"chars": len(text), "sha256": hashlib.sha256((text.rstrip() + "\n").encode()).hexdigest()}
                  for name, text in sorted(files.items())},
        "encoded_lines_removed": dict(sorted(encoded.items())), "host_details_replaced": dict(sorted(hosted.items())),
        **detail,
    }
    (dest / "provenance.json").write_text(json.dumps(provenance, indent=1) + "\n", encoding="utf-8")
    return provenance


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scope", required=True, choices=("challenge", "general"))
    ap.add_argument("--out", required=True, action="append", help="output directory of a finished or running job")
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--max-attempt", type=int, default=None, help="use only attempts a0 .. a(N-1)")
    ap.add_argument("--max-chars", type=int, default=None)
    ap.add_argument("--forbid-list", default=None, help="stop if a source challenge is on this list")
    ap.add_argument("--hide-prefix", action="append", default=[], help="path prefix to write as <project dir>")
    ap.add_argument("--history", action="store_true",
                    help="scope challenge: also list the forms that failed and the rejected flags")
    a = ap.parse_args(argv)
    try:
        p = build(a.scope, a.out, a.dataset, a.dest, a.max_attempt, a.max_chars, a.forbid_list, a.hide_prefix,
                  a.history)
    except PoolError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    sizes = [f["chars"] for f in p["files"].values()]
    print(f"wrote {len(p['files'])} files to {a.dest} from {p['units_used']} units on {p['challenges']} challenges; "
          f"sizes {min(sizes)} to {max(sizes)} characters")
    return 0


if __name__ == "__main__":
    sys.exit(main())
