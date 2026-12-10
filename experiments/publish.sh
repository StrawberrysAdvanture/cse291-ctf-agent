#!/usr/bin/env bash
# Turn one experiment job into a small, sanitized bundle for a public repository.
#
# Usage, from the repository root:
#   CTF_PROJECT_DIR=<dir> bash experiments/publish.sh <job-id> <dataset.json> \
#       [--baseline ARM] [--title "text for figure titles"] [--max-trace-mb 40]
#   CTF_PROJECT_DIR=<dir> bash experiments/publish.sh --scan-only <bundle dir> [<dataset.json>]
#
# Reads $CTF_PROJECT_DIR/am-runs/<job-id>/ and never writes there. Writes the bundle to
# $CTF_PROJECT_DIR/publish/<job-id>/ (replaced on every run) and keeps publish.log, with
# every tool's output, in the work area $CTF_PROJECT_DIR/publish/.work/<job-id>/.
# The analysis tools run on a copy of the job's out/ in the work area.
# The final leak scan writes CHECK.txt; on any hit it also writes LEAK_FOUND and exits 1.
# A relative dataset path is looked up in the current directory, then under $CTF_PROJECT_DIR.
#
# Environment: CTF_PROJECT_DIR (required); CTF_KEY_FILE (default $CTF_PROJECT_DIR/.vllm_key);
# CTF_PY and CTF_FIG_PY (default tools/harness-env/bin/python and tools/fig-env/bin/python
# under $CTF_PROJECT_DIR); CTF_SANITIZE_USER, CTF_SANITIZE_HOSTS, CTF_SANITIZE_ROOTS
# (comma-separated extra names to replace and scan for, as in experiments/sanitize.py).
set -u
set -o pipefail

die() { echo "publish: $*" >&2; exit 2; }
usage="usage: CTF_PROJECT_DIR=<dir> bash experiments/publish.sh <job-id> <dataset.json> [--baseline ARM] [--title TEXT] [--max-trace-mb N]
       CTF_PROJECT_DIR=<dir> bash experiments/publish.sh --scan-only <bundle dir> [<dataset.json>]"

# ---------------------------------------------------------------- common setup
[ -n "${CTF_PROJECT_DIR:-}" ] || die "CTF_PROJECT_DIR is not set"
PROJ="${CTF_PROJECT_DIR%/}"
[ -d "$PROJ" ] || die "project directory missing: \$CTF_PROJECT_DIR"
for t in score metrics memory_metrics factorial toolless hazard process digest figures sanitize; do
    [ -f "experiments/$t.py" ] || die "tool missing: experiments/$t.py (run from the repository root)"
done
REPO=$(pwd -P)
export PYTHONPATH="$REPO${PYTHONPATH:+:$PYTHONPATH}"
PY="${CTF_PY:-$PROJ/tools/harness-env/bin/python}"
FIGPY="${CTF_FIG_PY:-$PROJ/tools/fig-env/bin/python}"
KEYFILE="${CTF_KEY_FILE:-$PROJ/.vllm_key}"
[ -x "$PY" ] || die "analysis python missing: $PY"
[ -s "$KEYFILE" ] || die "API key file missing or empty: $KEYFILE"
for c in tar xz split awk stat nice; do command -v "$c" >/dev/null 2>&1 || die "command missing: $c"; done
[ -d "$PROJ/cache/tmp" ] || die "temp directory missing: \$CTF_PROJECT_DIR/cache/tmp"
export TMPDIR="$PROJ/cache/tmp" MPLCONFIGDIR="$PROJ/cache/mpl"
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 NUMEXPR_NUM_THREADS=4
export CTF_PROJECT_DIR="$PROJ"

# What identifies this machine. The domain also comes from resolv.conf, because hostname -f
# often prints the short name only. Domains (names with a dot) join CTF_SANITIZE_HOSTS and
# /data2 joins CTF_SANITIZE_ROOTS, so the sanitizer, the text cleaning and the scan use one list.
ORIG_USERS="${CTF_SANITIZE_USER:-}" ORIG_HOSTS="${CTF_SANITIZE_HOSTS:-}" ORIG_ROOTS="${CTF_SANITIZE_ROOTS:-}"
LOGIN=$(id -un)
HOST_S=$(hostname -s 2>/dev/null || true)
HOST_F=$(hostname -f 2>/dev/null || true)
DOMAINS=""
for d in "$(hostname -d 2>/dev/null || true)" "$( [ "${HOST_F#*.}" != "$HOST_F" ] && echo "${HOST_F#*.}")" \
         $(awk '$1=="search"||$1=="domain"{for(i=2;i<=NF;i++)print $i}' /etc/resolv.conf 2>/dev/null); do
    d="${d%.}"
    case "$d" in *.*) case ",$DOMAINS," in *",$d,"*) ;; *) DOMAINS="${DOMAINS:+$DOMAINS,}$d" ;; esac ;; esac
done
export CTF_SANITIZE_HOSTS="${ORIG_HOSTS:+$ORIG_HOSTS,}$DOMAINS"
export CTF_SANITIZE_ROOTS="${ORIG_ROOTS:+$ORIG_ROOTS,}/data2"
CTF_SANITIZE_HOSTS="${CTF_SANITIZE_HOSTS%,}"
export PUB_LOGIN="$LOGIN" PUB_HOST_S="$HOST_S" PUB_HOST_F="$HOST_F" PUB_DOMAINS="$DOMAINS"
export PUB_USERS="$ORIG_USERS" PUB_HOSTS="$ORIG_HOSTS" PUB_ROOTS="$ORIG_ROOTS"

resolve_dataset() {   # absolute path of a dataset argument, or empty
    local d=$1
    if [ -f "$d" ]; then (cd "$(dirname "$d")" && echo "$(pwd -P)/$(basename "$d")")
    elif [ "${d#/}" = "$d" ] && [ -f "$PROJ/$d" ]; then echo "$PROJ/$d"
    fi
}

# ---------------------------------------------------------------- leak scan
# scan_bundle <bundle dir> <work dir> [<dataset.json>]: writes CHECK.txt (and LEAK_FOUND on a hit).
scan_bundle() {
    local B=$1 W=$2 DS=${3:-} S rc
    S="$W/scan"
    rm -rf "$S" "$B/LEAK_FOUND" && mkdir -p "$S/traces" || return 2
    local unpack=ok
    if [ -f "$B/traces.tar.xz" ]; then
        tar -xJf "$B/traces.tar.xz" -C "$S/traces" && tar -tvJf "$B/traces.tar.xz" > "$S/tar-listing.txt" || unpack=failed
    elif ls "$B"/traces.tar.xz.part* >/dev/null 2>&1; then
        cat "$B"/traces.tar.xz.part* | xz -dc | tar -x -C "$S/traces" \
            && cat "$B"/traces.tar.xz.part* | xz -dc | tar -tv > "$S/tar-listing.txt" || unpack=failed
    else
        unpack=absent
    fi
    nice -n 5 "$PY" - "$B" "$S" "$KEYFILE" "$PROJ" "$unpack" "$DS" <<'PYEOF'
import os, re, sys, time
from pathlib import Path
bundle, scan, keyfile, proj, unpack, ds = sys.argv[1:7]
bundle, scan = Path(bundle), Path(scan)
key = Path(keyfile).read_text(encoding="utf-8").strip()
pats = []
def lit(label, s, icase=False):
    if s:
        pats.append((label, re.compile(re.escape(s.encode("utf-8")), re.I if icase else 0)))
def env_list(name):
    return [x.strip() for x in os.environ.get(name, "").split(",") if x.strip()]
lit("API key (key file)", key)
lit("login name (id -un)", os.environ["PUB_LOGIN"])
lit("host name (hostname -s)", os.environ["PUB_HOST_S"], True)
lit("host name (hostname -f)", os.environ["PUB_HOST_F"], True)
for i, d in enumerate(env_list("PUB_DOMAINS"), 1):
    lit(f"host domain {i} (hostname -d, resolv.conf)", d, True)
lit("$CTF_PROJECT_DIR", proj)
first = "/" + Path(proj).parts[1] if len(Path(proj).parts) > 1 else ""
if first not in ("/home", "/Users"):
    lit("first component of $CTF_PROJECT_DIR", first)
lit("/data2", "/data2")
pats.append(("/home/<name> other than /home/ctfplayer", re.compile(rb"/home/(?!ctfplayer\b)[^/\s\"'`<>|;:,()\[\]{}]")))
for i, x in enumerate(env_list("PUB_USERS"), 1): lit(f"CTF_SANITIZE_USER entry {i}", x)
for i, x in enumerate(env_list("PUB_HOSTS"), 1): lit(f"CTF_SANITIZE_HOSTS entry {i}", x, True)
for i, x in enumerate(env_list("PUB_ROOTS"), 1): lit(f"CTF_SANITIZE_ROOTS entry {i}", x)

files = []   # (label shown in CHECK.txt, path)
for p in sorted(bundle.rglob("*")):
    if p.is_file() and p.name not in ("CHECK.txt", "LEAK_FOUND") and not p.name.startswith("traces.tar.xz"):
        files.append((str(p.relative_to(bundle)), p))
outside = len(files)
for p in sorted((scan / "traces").rglob("*")):
    if p.is_file():
        files.append(("traces.tar.xz:" + str(p.relative_to(scan / "traces")), p))
if (scan / "tar-listing.txt").is_file():
    files.append(("traces.tar.xz (member owners and names, tar -tv)", scan / "tar-listing.txt"))
inside = len(files) - outside

hits = {label: [0, 0, None] for label, _ in pats}
for shown, p in files:
    data = p.read_bytes()
    for label, rx in pats:
        n = len(rx.findall(data))
        if n:
            h = hits[label]
            h[0] += 1; h[1] += n
            h[2] = h[2] or shown
leak = any(h[0] for h in hits.values()) or unpack == "failed"

L = ["# Leak scan", "",
     f"Scanned {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}: {outside} files outside the trace archive, "
     f"{inside} inside it (archive: {unpack}).", "",
     "| pattern | files | matches | first file |", "|---|---|---|---|"]
for label, _ in pats:
    f, n, first_file = hits[label]
    L.append(f"| {label} | {f} | {n} | {first_file or '-'} |")
L.append("")
if unpack == "failed":
    L.append("The trace archive could not be unpacked, so its contents were not scanned.")
if ds:
    from experiments.score import load_dataset, true_flag
    dset = load_dataset(ds)
    flags = {}
    for name in dset:
        try:
            flags[name] = true_flag(ds, name, dset).encode("utf-8")
        except (KeyError, OSError, ValueError):
            pass
    flagged = []
    for shown, p in files[:outside]:
        data = p.read_bytes()
        names = sorted(n for n, fl in flags.items() if fl in data)
        if names:
            flagged.append(f"- {shown}: {len(names)} challenge(s)")
    L.append(f"True flags: checked {len(flags)} challenges of the dataset; {len(flagged)} bundle files outside the "
             "archive contain a true flag. A flag may appear there only inside text the agent itself printed "
             "(digests keep such text); README.md, report/ and memory/ should show none.")
    L += flagged
else:
    L.append("True flags: not checked (no dataset given).")
L += ["", "RESULT: " + ("LEAK FOUND" if leak else "clean")]
(bundle / "CHECK.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
if leak:
    bad = [f"{label}: {h[0]} files, first {h[2]}" for label, h in hits.items() if h[0]]
    if unpack == "failed":
        bad.append("trace archive could not be unpacked")
    (bundle / "LEAK_FOUND").write_text("\n".join(bad) + "\n", encoding="utf-8")
print("\n".join(L))
sys.exit(1 if leak else 0)
PYEOF
    rc=$?
    rm -rf "$S"
    return $rc
}

if [ "${1:-}" = "--scan-only" ]; then
    [ $# -ge 2 ] || die "$usage"
    B="${2%/}"
    [ -d "$B" ] || die "bundle directory missing: $B"
    DS=""
    if [ $# -ge 3 ]; then DS=$(resolve_dataset "$3"); [ -n "$DS" ] || die "dataset missing: $3"; fi
    B=$(cd "$B" && pwd -P)
    W="$(dirname "$B")/.work/$(basename "$B")"
    mkdir -p "$W" || die "cannot create work area $W"
    scan_bundle "$B" "$W" "$DS" 2>>"$W/publish.log"
    rc=$?
    [ $rc -eq 0 ] && echo "leak scan: ok" || echo "leak scan: FAILED (see CHECK.txt; log $W/publish.log)"
    exit $rc
fi

# ---------------------------------------------------------------- arguments
[ $# -ge 2 ] || die "$usage"
JOBID=$1; DS_ARG=$2; shift 2
BASELINE="" TITLE="" MAX_MB=40
while [ $# -gt 0 ]; do
    case "$1" in
        --baseline) [ $# -ge 2 ] || die "--baseline needs an arm"; BASELINE=$2; shift 2 ;;
        --title) [ $# -ge 2 ] || die "--title needs text"; TITLE=$2; shift 2 ;;
        --max-trace-mb) [ $# -ge 2 ] || die "--max-trace-mb needs a number"; MAX_MB=$2; shift 2 ;;
        *) die "unknown argument: $1
$usage" ;;
    esac
done
case "$JOBID" in ""|*/*|.*) die "bad job id: $JOBID" ;; esac
LIMIT=$(awk -v m="$MAX_MB" 'BEGIN{ if (m+0 > 0) printf "%d", m*1048576; else print 0 }')
[ "$LIMIT" -gt 1024 ] || die "--max-trace-mb must be a positive number: $MAX_MB"
JOB="$PROJ/am-runs/$JOBID"
OUT="$JOB/out"
[ -d "$JOB" ] || die "job directory missing: am-runs/$JOBID"
[ -d "$OUT/units" ] || die "job output missing: am-runs/$JOBID/out/units"
DATASET=$(resolve_dataset "$DS_ARG")
[ -n "$DATASET" ] || die "dataset missing: $DS_ARG"

BUNDLE="$PROJ/publish/$JOBID"
WORK="$PROJ/publish/.work/$JOBID"
STAGE="$WORK/bundle"
LOG="$WORK/publish.log"
rm -rf "$WORK/out" "$WORK/traces" "$WORK/figures" "$WORK/scan" "$STAGE" || die "cannot clear work area $WORK"
mkdir -p "$STAGE" || die "cannot create work area $WORK"
: > "$LOG"
MISSING=() NOTES=() TRACE_NOTE="" ARMS_RUN=""

# step <name> <required|optional> <function>: one line per step; tool output goes to publish.log.
step() {
    local name=$1 kind=$2; shift 2
    echo "=== $name $(date -u +%FT%TZ)" >>"$LOG"
    if "$@" >>"$LOG" 2>&1; then echo "$name: ok"; return 0; fi
    echo "$name: FAILED (see publish.log)"
    if [ "$kind" = optional ]; then MISSING+=("$name"); return 1; fi
    echo "publish: required step '$name' failed; no bundle written. Log: $LOG" >&2
    exit 1
}
run_py() { nice -n 5 "$PY" "$@"; }

do_copy() {
    # A plain copy, not hard links: metrics rewrites <out>/report in place, and a hard-linked
    # file would change the job's own copy.
    mkdir -p "$WORK/out" && cp -r "$OUT/." "$WORK/out/" && rm -rf "$WORK/out/report" || return 1
    ARMS_RUN=$(run_py - "$WORK/out" <<'PYEOF'
import sys, yaml
from pathlib import Path
out = Path(sys.argv[1])
plan = yaml.safe_load((out / "plan.yaml").read_text(encoding="utf-8")) if (out / "plan.yaml").is_file() else {}
have = sorted(p.name for p in (out / "units").iterdir() if p.is_dir())
order = [a["name"] for a in (plan or {}).get("arms") or [] if a.get("name") in have]
print(",".join(order + [a for a in have if a not in order]))
PYEOF
    ) || return 1
    echo "arms with units: $ARMS_RUN"
    [ -n "$ARMS_RUN" ]
}
do_rescore() {
    # Score the copy again with the scorer of this checkout, so that the bundle does not depend on
    # the scorer version the job ran with (score.json of each unit and scores.csv are rewritten).
    run_py -m experiments.score --out "$WORK/out" --dataset "$DATASET" --write | tail -5
    [ "${PIPESTATUS[0]}" = 0 ]
}
do_sanitize() {
    run_py -m experiments.sanitize --out "$WORK/out" --dest "$WORK/traces" --key-file "$KEYFILE"
}
do_plan() {
    if [ -f "$JOB/plan.yaml" ]; then cp "$JOB/plan.yaml" "$STAGE/plan.yaml"; else cp "$OUT/plan.yaml" "$STAGE/plan.yaml"; fi
}
do_hparams() {
    [ -f "$JOB/run.log" ] || { echo "run.log missing"; return 1; }
    awk '/RUNTIME_HPARAMS_BEGIN/{f=1} f{print} /RUNTIME_HPARAMS_END/{if(f)exit}' "$JOB/run.log" > "$STAGE/hparams.txt"
    grep -q RUNTIME_HPARAMS_BEGIN "$STAGE/hparams.txt" || { rm -f "$STAGE/hparams.txt"; echo "no RUNTIME_HPARAMS block"; return 1; }
}
do_commit() { cp "$JOB/COMMIT" "$STAGE/COMMIT"; }
do_metrics() {
    run_py -m experiments.metrics --out "$WORK/out" --dataset "$DATASET" || return 1
    mkdir -p "$STAGE/report" || return 1
    local f
    for f in summary.md units.csv segments.csv per_challenge.csv; do cp "$WORK/out/report/$f" "$STAGE/report/" || return 1; done
}
do_metrics_baseline() {
    run_py -m experiments.metrics --out "$WORK/out" --dataset "$DATASET" --baseline "$BASELINE" \
        && cp "$WORK/out/report/summary.md" "$STAGE/report/summary.vs-$BASELINE.md"
}
do_memory() {
    run_py -m experiments.memory_metrics --out "$WORK/out" --dataset "$DATASET" --dest "$STAGE/memory" \
        || { rm -rf "$STAGE/memory"; return 1; }
}
do_contrasts() {
    run_py -m experiments.factorial --out "$WORK/out" --dataset "$DATASET" --dest "$STAGE/report" \
        || { rm -f "$STAGE/report/factorial.md" "$STAGE/report/factorial.csv"; return 1; }
}
do_toolless() {
    run_py -m experiments.toolless --out "$WORK/out" --dest "$STAGE/report/toolless.md" >/dev/null \
        || { rm -f "$STAGE/report/toolless.md"; return 1; }
}
do_hazard() {
    run_py -m experiments.hazard --out "$WORK/out" --dataset "$DATASET" --dest "$STAGE/report" \
        || { rm -f "$STAGE/report/hazard.md" "$STAGE/report/hazard.csv"; return 1; }
}
do_process() {
    # How the calls were spent, compared over challenges; and the same on a subset of the challenges
    # when CTF_PROCESS_SUBSET names a list file (CTF_PROCESS_SUBSET_NAME goes into the file name).
    run_py -m experiments.process --units "$STAGE/report/units.csv" --dest "$STAGE/report" --base retry single || return 1
    if [ -n "${CTF_PROCESS_SUBSET:-}" ]; then
        run_py -m experiments.process --units "$STAGE/report/units.csv" --dest "$STAGE/report" --base retry \
            --only-challenges "$CTF_PROCESS_SUBSET" --suffix "${CTF_PROCESS_SUBSET_NAME:-subset}" || return 1
    fi
}
do_figures() {
    [ -x "$FIGPY" ] || { echo "figure python missing: $FIGPY"; return 1; }
    local base=single
    [ -n "$BASELINE" ] && [ -d "$WORK/out/units/$BASELINE" ] && base=$BASELINE
    local args=(--out "$WORK/out" --dest "$WORK/figures" --arms "$ARMS_RUN" --baseline "$base")
    [ -n "$TITLE" ] && args+=(--title-suffix "$TITLE")
    nice -n 5 "$FIGPY" -m experiments.figures "${args[@]}" || return 1
    mkdir -p "$STAGE/figures" && cp "$WORK/figures/"*.png "$STAGE/figures/" \
        && sed -E 's/ \(`[^`]*\.svg`\)//' "$WORK/figures/figures.md" > "$STAGE/figures/figures.md" \
        || { rm -rf "$STAGE/figures"; return 1; }
}
do_digests() {
    run_py -m experiments.digest --out "$WORK/out" --dataset "$DATASET" --only unsolved --dest "$STAGE/digests" \
        || { rm -rf "$STAGE/digests"; return 1; }
}
do_clean() {
    # Every text file of the bundle through sanitize.clean_str, after making work-area paths relative.
    run_py - "$STAGE" "$KEYFILE" "$STAGE/" "" "$WORK/out" "<out>" "$WORK/" "" <<'PYEOF'
import sys
from pathlib import Path
from experiments.sanitize import clean_str
root, keyfile, *pairs = sys.argv[1:]
key = Path(keyfile).read_text(encoding="utf-8").strip()
reps = list(zip(pairs[0::2], pairs[1::2]))
changed = skipped = 0
for p in sorted(root and Path(root).rglob("*")):
    if not p.is_file() or p.suffix == ".png" or p.name.startswith("traces.tar.xz"):
        continue
    try:
        text = p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        skipped += 1
        print(f"not text, left for the scan: {p.relative_to(root)}")
        continue
    new = text
    for a, b in reps:
        new = new.replace(a, b)
    new = clean_str(new, key)
    if new != text:
        p.write_text(new, encoding="utf-8")
        changed += 1
print(f"cleaned {changed} files; {skipped} not text")
PYEOF
}
do_archive() {
    local size
    rm -f "$STAGE"/traces.tar.xz*
    tar -C "$WORK" --owner=0 --group=0 --numeric-owner -cf - traces | xz -6 -T4 > "$STAGE/traces.tar.xz" || return 1
    size=$(stat -c %s "$STAGE/traces.tar.xz")
    echo "archive: $size bytes, limit $LIMIT"
    [ "$size" -le "$LIMIT" ] && return 0
    tar -C "$WORK" --owner=0 --group=0 --numeric-owner --exclude='*.stdout' --exclude='*.carry.txt' -cf - traces \
        | xz -6 -T4 > "$STAGE/traces.tar.xz" || return 1
    TRACE_NOTE="The full archive exceeded $MAX_MB MB, so it was written without the carry texts (seg<i>.carry.txt) and raw solver output (seg<i>.stdout)."
    size=$(stat -c %s "$STAGE/traces.tar.xz")
    echo "archive without extras: $size bytes"
    [ "$size" -le "$LIMIT" ] && return 0
    split -b $((LIMIT - 1)) -d -a 2 "$STAGE/traces.tar.xz" "$STAGE/traces.tar.xz.part" && rm -f "$STAGE/traces.tar.xz" || return 1
    TRACE_NOTE="$TRACE_NOTE It is still larger, so it is split into parts under $MAX_MB MB: join them with \`cat traces.tar.xz.part* > traces.tar.xz\`."
}
do_readme() {
    local m n
    m=$( [ ${#MISSING[@]} -gt 0 ] && printf '%s\n' "${MISSING[@]}" )
    n=$( [ ${#NOTES[@]} -gt 0 ] && printf '%s\n' "${NOTES[@]}" )
    run_py - "$STAGE" "$WORK/out" "$JOBID" "$TITLE" "$TRACE_NOTE" "$m" "$n" "$ARMS_RUN" <<'PYEOF'
import json, re, sys, time
from pathlib import Path
import yaml
from experiments.score import iter_unit_dirs, load_json
stage, out, job, title, trace_note, missing, notes, arms_run = sys.argv[1:9]
stage, out = Path(stage), Path(out)
plan = yaml.safe_load((stage / "plan.yaml").read_text(encoding="utf-8")) or {} if (stage / "plan.yaml").is_file() else {}
hp = (stage / "hparams.txt").read_text(encoding="utf-8") if (stage / "hparams.txt").is_file() else ""
commit = (stage / "COMMIT").read_text(encoding="utf-8").strip() if (stage / "COMMIT").is_file() else "unknown"
m = re.search(r"\bstarted=(\S+)", hp)
started = m.group(1) if m else "unknown"
ended = []
mf = out / "manifest.jsonl"
if mf.is_file():
    for line in mf.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            e = json.loads(line).get("ended")
        except ValueError:
            continue
        if isinstance(e, (int, float)):
            ended.append(e)
last = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(max(ended))) if ended else "unknown"
model = str((plan.get("env") or {}).get("CTF_MODEL") or "")
if not model:
    m = re.search(r'served_models=\S*?"id":"([^"]+)"', hp)
    model = m.group(1) if m else "unknown"
chal_file = out / "challenges.txt"
chals = [l.strip() for l in chal_file.read_text(encoding="utf-8").splitlines() if l.strip()] if chal_file.is_file() else []
k = int(plan.get("attempts") or 1)
counts = {}
for udir in iter_unit_dirs(out):
    u = load_json(udir / "unit.json") or {}
    arm = udir.parent.parent.name
    c = counts.setdefault(arm, [0, 0])
    c[0 if u.get("status") == "done" else 1] += 1
arms = {a.get("name"): a for a in plan.get("arms") or []}
run = [a for a in arms_run.split(",") if a]
ds = str(plan.get("dataset") or "unknown")
dsp = Path(ds)
L = [f"# Experiment bundle: {job}", ""]
if title:
    L += [title, ""]
L += ["This directory is the published record of one experiment job of the CTF agent: its plan, runtime "
      "hyperparameters, metrics, memory measurements, figures, digests of unsolved units and the agent traces. "
      "API keys, user names, host names and host paths were replaced by placeholders (`<API_KEY>`, `<USER>`, "
      "`<HOST>`, `<HOST_PATH>`, `<HOME>`); `CHECK.txt` holds the leak scan run over every file after that.", "",
      "## Job", "",
      f"- Job id: `{job}`",
      f"- Commit: `{commit}`",
      f"- Started: {started}; last unit finished: {last} (UTC)",
      f"- Model: `{model}`",
      f"- Dataset: `{dsp.parent.name}/{dsp.name}`",
      f"- Challenge list: `{Path(str(plan.get('challenges') or 'unknown')).name}`, {len(chals)} challenges",
      f"- Attempts per arm and challenge: {k}",
      f"- Budget per unit: {plan.get('budget_calls')} model calls; smallest segment {plan.get('min_segment_calls')} calls; "
      f"segment wall-clock limit {plan.get('segment_wall_s')} s",
      "", "## Arms", "",
      "Units per arm: done, error (any other final status) and missing (never finished: the job was stopped "
      "or is partial). Expected units = challenges x attempts.", "",
      "| arm | config | segment size (calls) | max segments | carry | done | error | missing | expected |",
      "|---|---|---|---|---|---|---|---|---|"]
for a in run:
    spec = arms.get(a, {})
    done, err = counts.get(a, [0, 0])
    exp = len(chals) * k
    L.append(f"| {a} | `{spec.get('config', '?')}` | {spec.get('segment_calls', '?')} | "
             f"{spec.get('max_segments', 'unlimited')} | {spec.get('carry', '?')} | {done} | {err} | "
             f"{max(exp - done - err, 0)} | {exp} |")
not_run = [a for a in arms if a not in run]
if not_run:
    L += ["", "Arms in the plan with no units in this job: " + ", ".join(f"`{a}`" for a in not_run) + "."]
L += ["", "## Missing parts", ""]
miss = [x for x in missing.splitlines() if x]
L += [f"- {x}: the step failed; its output is not in this bundle." for x in miss] or ["None: every step succeeded."]
L += [f"- {x}" for x in notes.splitlines() if x]
if trace_note:
    L += ["", "## Trace archive", "", trace_note]

def size(p):
    n = sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else p.stat().st_size
    return f"{n / 1024:.0f} KB" if n >= 1024 else f"{n} B"
desc = {
    "README.md": "this file",
    "plan.yaml": "the rendered plan the runner read",
    "hparams.txt": "the RUNTIME_HPARAMS block of the run log",
    "COMMIT": "the repository commit the job ran",
    "report": "experiments.metrics: summary.md, units.csv, segments.csv, per_challenge.csv; experiments.factorial: factorial.md and .csv (contrasts over challenges); experiments.toolless: toolless.md; experiments.hazard: hazard.md and .csv (events by position in the budget); experiments.process: process.md and .csv (how the calls were spent, compared over challenges)",
    "memory": "experiments.memory_metrics: memory_summary.md, memory_units.csv, memory_transfers.csv",
    "figures": "experiments.figures: PNG figures and figures.md with their captions",
    "digests": "experiments.digest: one digest per unsolved unit, and index.csv",
    "traces.tar.xz": "experiments.sanitize output: unit, score and segment logs of every unit, plan, challenge list, manifest",
    "CHECK.txt": "the leak scan over every file of this bundle, archive contents included",
}
L += ["", "## Contents", "", "| path | size | contents |", "|---|---|---|"]
names = [n for n in desc if (stage / n).exists() or n in ("README.md", "CHECK.txt")]
names += sorted(p.name for p in stage.glob("traces.tar.xz.part*"))
for n in names:
    p = stage / n
    sz = size(p) if p.exists() else "-"
    d = desc.get(n, "part of traces.tar.xz")
    if p.is_dir():
        d += f" ({sum(1 for f in p.rglob('*') if f.is_file())} files)"
    L.append(f"| `{n}{'/' if p.is_dir() else ''}` | {sz} | {d} |")
if (stage / "report" / "summary.md").is_file():
    L += ["", "Start with `report/summary.md`."]
(stage / "README.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("wrote README.md")
PYEOF
}
do_install() { rm -rf "$BUNDLE" && mv "$STAGE" "$BUNDLE"; }

# ---------------------------------------------------------------- steps
step copy required do_copy
step "score again" required do_rescore
step sanitize required do_sanitize
step plan required do_plan
step hparams optional do_hparams
step commit optional do_commit
step metrics required do_metrics
if [ -n "$BASELINE" ]; then
    if [ "$BASELINE" = single ]; then
        NOTES+=("Baseline \`$BASELINE\` is the metrics default; report/summary.md already uses it.")
    elif [ -d "$WORK/out/units/$BASELINE" ]; then
        step "metrics vs $BASELINE" optional do_metrics_baseline
    else
        echo "metrics vs $BASELINE: skipped (no such arm in this job)"
        NOTES+=("No \`summary.vs-$BASELINE.md\`: the job has no units of arm \`$BASELINE\`.")
    fi
fi
step "memory metrics" optional do_memory
step contrasts optional do_contrasts
step "tool-less replies" optional do_toolless
step "budget position" optional do_hazard
step "process contrasts" optional do_process
step figures optional do_figures
step digests optional do_digests
step clean required do_clean
step archive required do_archive
step readme required do_readme
step "clean readme" required do_clean
step install required do_install
rm -rf "$WORK/out" "$WORK/traces" "$WORK/figures"
echo "=== leak scan $(date -u +%FT%TZ)" >>"$LOG"
scan_bundle "$BUNDLE" "$WORK" "$DATASET" >>"$LOG" 2>&1
rc=$?
if [ $rc -eq 0 ]; then echo "leak scan: ok"; else echo "leak scan: FAILED (see CHECK.txt and LEAK_FOUND)"; fi
echo "bundle: publish/$JOBID ($(du -sh "$BUNDLE" | cut -f1))"
exit $rc
