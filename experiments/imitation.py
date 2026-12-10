"""How often an arm runs the calls its pooled record printed (the imitation measure of the
second held-out comparison).

    python -m experiments.imitation --out <job view>/out --dataset <dataset.json>
        --pool <plain record dir> --pool-history <history record dir>
        [--arms base=retry,pool=retry_pool,history=retry_pool_history] --md <out.md> --csv <out.csv>

The three arms differ in a text placed in the first message of every segment: `base` has none,
`pool` has the pooled record of the challenge (experiments/pool.py --scope challenge) and
`history` the record built with --history. The definition was fixed before any unit of the
second held-out comparison ran:

  calls     the tool calls of a unit's counted segments, as pool.load_units reads them, except
            check_flag submissions. Units that are not done are left out and counted.
  match     a call matches a printed call when the call, put through what pool.py does to a call
            before printing it, equals the printed string: the spelling pool.Event.command
            (pool.canon: whitespace collapsed, the home directory written as ~; other tools as
            tool(arguments) with the file argument spelled ~/ctf_files/<name>), the dataset's flags
            masked (pool.masker), cut by pool.one_line to the length of the list (200 characters
            in the returned list, 160 in the failed list, as render_challenge cuts them), then the
            host-detail pass of pool.build. The printed string is the text between the first pair
            of backticks of a bullet; the second backticked form of a failed bullet (the form that
            then worked) is not a form of the list.

  ran_returned_plain    calls matching a call of the returned list ("What the calls most attempts
                        made returned:") of the plain record, per 100 calls
  ran_returned_history  the same against the returned list of the history record
  ran_failed            calls matching a form of the failed list ("Forms that failed here:") of
                        the history record, per 100 calls; a challenge without that list has no value
  opened_with_returned  segments whose first call matches a call of the plain record's returned
                        list, per 100 segments with at least one call

Each outcome is a ratio of sums over an arm's done units on a challenge. A contrast is
experiments/process.contrast itself (mean over challenges of the difference, 95% bootstrap
interval over challenges, 10,000 draws, seed 291, challenges higher and lower, exact two-sided
sign test; a challenge counts only when both arms have a value). The arm shown a list is always
compared with an arm not shown it, measured against the same list, so the share of calls that
match anyway (these are the calls most attempts make) is taken out. The sign is not presupposed.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from experiments import pool, process, sanitize, score

RETURNED = "What the calls most attempts made returned:"
FAILED = "Forms that failed here:"
# The lengths render_challenge cuts a call to: one_line(mask(cmd), 200) in the returned list,
# one_line(mask(cmd), 160) in the failed list. tests/test_imitation.py fails if they change.
RETURNED_CUT, FAILED_CUT = 200, 160
_BULLET = re.compile(r"- `(.*?)` \((\d+) attempts\) ->(?: |$)")
ROLES = ("base", "pool", "history")
DEFAULT_ARMS = "base=retry,pool=retry_pool,history=retry_pool_history"
# outcome -> (numerator, denominator, the list it is measured against)
OUTCOMES = {
    "ran_returned_plain": ("ran_plain", "calls", ("plain", "returned")),
    "ran_returned_history": ("ran_history", "calls", ("history", "returned")),
    "ran_failed": ("ran_failed", "calls", ("history", "failed")),
    "opened_with_returned": ("opened", "segments_with_call", ("plain", "returned")),
}
UNITS_OF = {"calls": "calls", "segments_with_call": "segments with a call"}
CONTRASTS = [("ran_returned_plain", "pool", "base"), ("ran_returned_history", "history", "base"),
             ("ran_failed", "history", "base"), ("ran_failed", "history", "pool"),
             ("opened_with_returned", "pool", "base"), ("opened_with_returned", "history", "base")]
# process.contrast reads an outcome through process.value and process.OUTCOMES. This outcome of
# process.py is 100 times a ratio of sums of one numerator column over one denominator column,
# which is what every outcome here is, so each unit's row carries its numerator and denominator
# in these two columns and process.contrast is used unchanged.
CARRIER = "no_such_file"
CARRIER_NUM, CARRIER_DEN = "no_such_file", "tool_calls"


class ImitationError(Exception):
    pass


def check_carrier():
    if process.OUTCOMES.get(CARRIER) != ((CARRIER_NUM,), (CARRIER_DEN,), 100):
        raise ImitationError(f"experiments/process.py: the outcome {CARRIER} is no longer one numerator column "
                             "over one denominator column times 100; the contrasts here rely on it")


def printed(event, mask, cut):
    """The call of a pool.Event as a list of render_challenge prints it, for a list that cuts
    calls to `cut` characters."""
    return pool.without_host_details(pool.one_line(mask(event.command), cut))[0]


def short(path):
    """A path by its last two components (no machine path in the output)."""
    return "/".join(Path(str(path).rstrip("/")).parts[-2:])


# ----------------------------------------------------------------------------- records
def parse_list(text, heading, where):
    """([(printed call, attempts)], bullets removed for an encoded flag) under the heading, or
    (None, 0) when the text has no such heading."""
    lines = text.split("\n")
    if heading not in lines:
        return None, 0
    items, removed = [], 0
    for line in lines[lines.index(heading) + 1:]:
        if not line.startswith("- "):
            break
        m = _BULLET.match(line)
        if m:
            items.append((m.group(1), int(m.group(2))))
        elif line == "- " + pool.ENCODED_MARK:
            removed += 1
        else:
            raise ImitationError(f"{where}: a line under '{heading}' is not a bullet - `call` (N attempts) -> ...")
    return items, removed


def read_record(directory, chal, kind):
    path = Path(directory) / f"{chal}.md"
    if not path.is_file():
        raise ImitationError(f"the {kind} record directory {short(directory)} has no file for challenge {chal}")
    text = path.read_text(encoding="utf-8")
    where = f"{kind} record of {chal}"
    returned, removed_r = parse_list(text, RETURNED, where)
    if returned is None:
        raise ImitationError(f"the {where} has no heading '{RETURNED}'")
    failed, removed_f = parse_list(text, FAILED, where)
    return {"text": text, "returned": returned, "failed": failed or None,
            "removed": {"returned": removed_r, "failed": removed_f}}


# ----------------------------------------------------------------------------- counting
def unit_counts(u, plain, history):
    lists = {"ran_plain": ({c for c, _ in plain["returned"]}, RETURNED_CUT),
             "ran_history": ({c for c, _ in history["returned"]}, RETURNED_CUT),
             "ran_failed": ({c for c, _ in history["failed"] or ()}, FAILED_CUT)}
    n = Counter()
    for seg in u.segments:
        calls = [e for e in seg if e.tool != "check_flag"]
        n["segments"] += 1
        n["check_flag"] += len(seg) - len(calls)
        if calls:
            n["segments_with_call"] += 1
            n["opened"] += printed(calls[0], u.mask, RETURNED_CUT) in lists["ran_plain"][0]
        for e in calls:
            n["calls"] += 1
            n["createfile"] += e.tool == "createfile"
            keys = {cut: printed(e, u.mask, cut) for cut in (RETURNED_CUT, FAILED_CUT)}
            for name, (wanted, cut) in lists.items():
                n[name] += keys[cut] in wanted
    return n


def parse_arms(text):
    arms = {}
    for part in text.split(","):
        role, _, name = part.partition("=")
        arms[role.strip()] = name.strip()
    if sorted(arms) != sorted(ROLES) or not all(arms.values()) or len(set(arms.values())) != 3:
        raise ImitationError(f"--arms must name three different arms as base=...,pool=...,history=..., not {text!r}")
    return arms


def measure(out, dataset, pool_dir, history_dir, arms):
    """Counts, values and contrasts; ImitationError when an input is missing."""
    check_carrier()
    try:
        units, _, flags = pool.load_units([out], dataset)
    except pool.PoolError as e:
        raise ImitationError(str(e))
    left_out = Counter()
    for udir in score.iter_unit_dirs(out):
        u = score.load_json(udir / "unit.json")
        if not isinstance(u, dict) or u.get("status") != "done":
            left_out[udir.parent.parent.name] += 1
    mine = {role: [u for u in units if u.arm == arms[role]] for role in ROLES}
    for role in ROLES:
        if not mine[role]:
            raise ImitationError(f"the arm {arms[role]} ({role}) has no finished unit in {short(out)}")
    chals = sorted({u.challenge for role in ROLES for u in mine[role]})
    records = {c: {"plain": read_record(pool_dir, c, "plain"), "history": read_record(history_dir, c, "history")}
               for c in chals}

    counts = {role: defaultdict(list) for role in ROLES}     # role -> challenge -> [Counter per unit]
    for role in ROLES:
        for u in mine[role]:
            counts[role][u.challenge].append(unit_counts(u, records[u.challenge]["plain"],
                                                         records[u.challenge]["history"]))
    tables, values = {}, {}
    for outcome, (num, den, (kind, lst)) in OUTCOMES.items():
        with_list = [c for c in chals if records[c][kind][lst]]
        tables[outcome] = {arms[role]: {c: [{CARRIER_NUM: n[num], CARRIER_DEN: n[den]} for n in counts[role][c]]
                                        for c in with_list if c in counts[role]} for role in ROLES}
        values[outcome] = {role: {c: process.value(rows, CARRIER) for c, rows in tables[outcome][arms[role]].items()}
                           for role in ROLES}
    contrasts = []
    for outcome, a, b in CONTRASTS:
        c = process.contrast(tables[outcome], arms[a], arms[b], CARRIER)
        contrasts.append({"outcome": outcome, "contrast": f"{arms[a]} - {arms[b]}", **(c or {"n": 0})})

    carried = {}
    for role, kind in (("pool", "plain"), ("history", "history")):
        same = other = none = 0
        for u in mine[role]:
            want = hashlib.sha256(records[u.challenge][kind]["text"].strip().encode("utf-8")).hexdigest()
            shas = {(c.get("stats") or {}).get("sha256") for c in u.unit.get("carries") or []
                    if (c.get("stats") or {}).get("mode") == "pool"}
            if not shas:
                none += 1
            elif shas == {want}:
                same += 1
            else:
                other += 1
        carried[role] = (same, other, none)
    other_arms = Counter(u.arm for u in units if u.arm not in arms.values())
    return {"arms": arms, "sources": {"units": short(out), "dataset": short(dataset), "plain records": short(pool_dir),
                                      "history records": short(history_dir)},
            "units": mine, "left_out": left_out, "other_arms": other_arms, "challenges": chals, "records": records,
            "counts": counts, "values": values, "contrasts": contrasts, "carried": carried, "flags": flags}


# ----------------------------------------------------------------------------- output
def _f(v):
    return "-" if v is None else f"{v:.1f}"


def render(r):
    arms, chals, records = r["arms"], r["challenges"], r["records"]
    total = {role: sum((n for rows in r["counts"][role].values() for n in rows), Counter()) for role in ROLES}
    lines = ["# Runs of the calls a pooled record printed (imitation measure)", "",
             "Definitions, fixed before the second held-out comparison ran: experiments/imitation.py. "
             "A unit's calls are the tool calls of its counted segments as experiments/pool.py reads them, "
             "check_flag submissions excepted; a call matches a printed call when the call, spelled, masked "
             "and cut to the list's printed length as pool.py does before printing, equals it. "
             "Each value is a ratio of sums over an arm's done units on a challenge, times 100.", ""]
    for outcome, (num, den, (kind, lst)) in OUTCOMES.items():
        what = "a form of the failed list (the first backticked form of a bullet)" if lst == "failed" \
            else f"a call of the {lst} list"
        lines.append(f"- {outcome}: {'segments whose first call matches' if num == 'opened' else 'calls matching'} "
                     f"{what} of the {kind} record, per 100 {UNITS_OF[den]}"
                     + ("; no value on a challenge whose history record has no such list." if lst == "failed" else "."))
    lines += ["", "Sources: units " + r["sources"]["units"] + "; dataset " + r["sources"]["dataset"]
              + "; plain records " + r["sources"]["plain records"] + "; history records "
              + r["sources"]["history records"] + ".", "",
              "## Units and calls", "",
              "| role | arm | done units | units left out (not done) | challenges | segments | segments with a call "
              "| calls | of them createfile | check_flag submissions (not calls) |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for role in ROLES:
        t = total[role]
        lines.append(f"| {role} | {arms[role]} | {len(r['units'][role])} | {r['left_out'][arms[role]]} | "
                     f"{len(r['counts'][role])} | {t['segments']} | {t['segments_with_call']} | {t['calls']} | "
                     f"{t['createfile']} | {t['check_flag']} |")
    others = sum(r["other_arms"].values())
    lines += ["", f"Done units of the job's other arms, not used: {others}"
              + (f" ({len(r['other_arms'])} arms)." if others else "."), "", "## Printed calls", "",
              f"Over the {len(chals)} challenges with units of these arms.", "",
              "| list | challenges with a printed call | printed calls | per challenge min / median / max "
              "| bullets removed for an encoded flag |", "|---|---|---|---|---|"]
    for kind, lst in (("plain", "returned"), ("history", "returned"), ("history", "failed")):
        sizes = [len(records[c][kind][lst] or ()) for c in chals]
        lines.append(f"| {lst} list of the {kind} record | {sum(1 for s in sizes if s)} | {sum(sizes)} | "
                     f"{min(sizes)} / {statistics.median(sizes):g} / {max(sizes)} | "
                     f"{sum(records[c][kind]['removed'][lst] for c in chals)} |")
    no_failed = sum(1 for c in chals if not records[c]["history"]["failed"])
    lines += ["", f"Challenges whose history record has no failed-forms section: {no_failed} "
              "(no value for ran_failed there).", ""]
    for role, kind in (("pool", "plain"), ("history", "history")):
        same, other, none = r["carried"][role]
        lines.append(f"Units of {arms[role]} whose carried texts, by the sha256 the runner logged, are all the {kind} "
                     f"record read here: {same} of {same + other + none}"
                     + (f"; WARNING: {other} carried another text" if other else "")
                     + (f"; {none} logged no carried text" if none else "") + ".")
    lines += ["", "## Challenges with a value", "", "| outcome | " + " | ".join(f"{arms[x]}" for x in ROLES) + " |",
              "|---|" + "---|" * len(ROLES)]
    for outcome in OUTCOMES:
        lines.append(f"| {outcome} | " + " | ".join(
            str(sum(v is not None for v in r["values"][outcome][role].values())) for role in ROLES) + " |")
    lines += ["", "## Per arm", "",
              "Pooled over the challenges where the outcome's list exists: matches / denominator = per 100.", "",
              "| arm | " + " | ".join(OUTCOMES) + " |", "|---|" + "---|" * len(OUTCOMES)]
    for role in ROLES:
        cells = []
        for outcome, (num, den, (kind, lst)) in OUTCOMES.items():
            rows = [n for c, ns in r["counts"][role].items() if records[c][kind][lst] for n in ns]
            a, b = sum(n[num] for n in rows), sum(n[den] for n in rows)
            cells.append(f"{a} / {b} = {_f(100 * a / b if b else None)}")
        lines.append(f"| {arms[role]} | " + " | ".join(cells) + " |")
    lines += ["", "## Contrasts", "",
              "Mean over challenges of the difference between the two arms, 95% bootstrap interval over challenges "
              f"({process.BOOT_DRAWS} draws, seed {process.BOOT_SEED}), challenges higher / lower, exact two-sided "
              "sign test (experiments/process.contrast). Each contrast measures both arms against the same list. "
              "Above zero: the arm shown the list ran its calls more often than an arm not shown it. Below zero: it "
              "ran them less often, which is what using the text as information about what was already done would "
              "look like. These tables decide neither reading."]
    for outcome in OUTCOMES:
        lines += ["", f"### {outcome}", "",
                  "| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |",
                  "|---|---|---|---|---|---|"]
        for c in (c for c in r["contrasts"] if c["outcome"] == outcome):
            if not c["n"]:
                lines.append(f"| {c['contrast']} | 0 | - | - | - | - |")
                continue
            lines.append(f"| {c['contrast']} | {c['n']} | {c['mean']:+.2f} | [{c['lo']:+.2f}, {c['hi']:+.2f}] | "
                         f"{c['pos']} / {c['neg']} | {c['sign_p']:.3f} |")
    return "\n".join(lines) + "\n"


def guard(text, flags):
    """ImitationError if the text holds a flag of the dataset or a detail of this machine."""
    if any(isinstance(f, str) and f and f in text for f in flags.values()):
        raise ImitationError("the output would hold a flag of the dataset; nothing was written")
    for label, rx in sanitize.CHECKS:
        if rx.search(text):
            kind = "user name" if label == "user name" else "host name" if label.startswith("host ") else "machine path"
            raise ImitationError(f"the output would hold a detail of this machine ({kind}); nothing was written")


# ----------------------------------------------------------------------------- check against the builder
def agreement(units, pool_dir, history_dir):
    """For records built by pool.py from exactly these units: per printed call, the number of
    units with a matching call (the matching of this module) against the "(N attempts)" printed,
    and why they differ. render_challenge counts, for one command, the units in which that call
    returned output (returned list) or failed (failed list); a difference is explained when N is
    such a count for one of the commands that print as the bullet's string:
      kind   units whose matching call had another result (no output, or did not fail) are matched here
      cut / mask / host   several commands print alike after the cut, the masking or the host pass
    and is "unexplained" otherwise."""
    by_chal = defaultdict(list)
    for u in units:
        by_chal[u.challenge].append(u)
    rows = []
    for chal, group in sorted(by_chal.items()):
        mask = group[0].mask
        recs = {"plain": read_record(pool_dir, chal, "plain"), "history": read_record(history_dir, chal, "history")}
        for kind, lst, cut in (("plain", "returned", RETURNED_CUT), ("history", "returned", RETURNED_CUT),
                               ("history", "failed", FAILED_CUT)):
            items = recs[kind][lst] or []
            wanted = {c for c, _ in items}
            matched, by_cmd = defaultdict(set), defaultdict(lambda: defaultdict(set))
            for u in group:
                for seg in u.segments:
                    for e in seg:
                        if e.tool == "check_flag":
                            continue
                        key = printed(e, mask, cut)
                        if key not in wanted:
                            continue
                        matched[key].add(u.id)
                        if (e.kind in pool.KINDS) if lst == "failed" else (e.kind == "ok" and e.tool != "createfile"):
                            by_cmd[key][e.command].add(u.id)
            for call, n in items:
                m = len(matched[call])
                per = {c: len(ids) for c, ids in by_cmd[call].items()}
                counted = len(set().union(*by_cmd[call].values())) if per else 0
                if m == n:
                    reason = "equal"
                elif n not in per.values():
                    reason = "unexplained"
                else:
                    masked = {mask(c) for c in per}
                    cutted = {pool.one_line(c, cut) for c in masked}
                    parts = [p for p, hit in (("mask", len(masked) < len(per)), ("cut", len(cutted) < len(masked)),
                                              ("host", len(cutted) > 1), ("kind", m > counted)) if hit]
                    reason = "+".join(parts) or "unexplained"
                rows.append({"challenge": chal, "record": kind, "list": lst, "printed": n, "units": m,
                             "counted": counted, "commands": len(per), "cut": call.endswith(" ..."), "reason": reason})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, help="output directory (or view) of the job")
    ap.add_argument("--dataset", required=True)
    ap.add_argument("--pool", required=True, help="directory of the plain records, one <challenge>.md each")
    ap.add_argument("--pool-history", required=True, help="directory of the records built with --history")
    ap.add_argument("--arms", default=DEFAULT_ARMS, help=f"role=arm for the three roles (default {DEFAULT_ARMS})")
    ap.add_argument("--md", required=True)
    ap.add_argument("--csv", required=True)
    a = ap.parse_args(argv)
    try:
        r = measure(a.out, a.dataset, a.pool, a.pool_history, parse_arms(a.arms))
        text = render(r)
        guard(text, r["flags"])
    except ImitationError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2
    Path(a.md).write_text(text, encoding="utf-8")
    with open(a.csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["outcome", "contrast", "n", "mean", "lo", "hi", "pos", "neg", "sign_p"])
        w.writeheader()
        w.writerows({k: c.get(k, "") for k in w.fieldnames} for c in r["contrasts"])
    print(f"wrote {a.md} and {a.csv}: {sum(1 for c in r['contrasts'] if c['n'])} of {len(CONTRASTS)} contrasts "
          f"with a challenge, over {len(r['challenges'])} challenges")
    return 0


if __name__ == "__main__":
    sys.exit(main())
