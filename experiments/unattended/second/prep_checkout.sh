#!/usr/bin/env bash
# On the experiment box: make the read-only checkout of one commit of the round-2 branch, run the
# test suite in it, and build the pooled records with it and with the previous checkout from the
# whole replicates of the first held-out job, to compare them. Writes only the new checkout and
# a new directory under cache/tmp/r2.
#   prep_checkout.sh <new short commit> <previous short commit>
set -u
C=$1; OLD=$2
P=<project dir>
PY=$P/tools/harness-env/bin/python
HJ=20261210-ctfheldout-1
DS=$P/bench/NYU_CTF_Bench/test_dataset.json
cd $P/repo || exit 2
git fetch -q origin autoresearch-round2 || { echo "FETCH_FAILED"; exit 2; }
full=$(git rev-parse "$C^{commit}") || { echo "NO_SUCH_COMMIT $C"; exit 2; }
[ "$(git rev-parse origin/autoresearch-round2)" = "$full" ] || { echo "the remote branch is not at $C"; exit 2; }
if [ ! -d "$P/wt/$C" ]; then git worktree add -q --detach "$P/wt/$C" "$full" || { echo "WORKTREE_FAILED"; exit 2; }; fi
cd "$P/wt/$C" || exit 2
echo "checkout $(git rev-parse --short HEAD); dirty files $(git status --porcelain | wc -l); CR bytes in box_run.sh $(tr -cd '\r' < experiments/box_run.sh | wc -c)"
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=$P/cache/tmp
nice -n 5 "$PY" -m pytest -q -p no:cacheprovider --ignore=tests/test_figures.py 2>&1 | tail -2
echo "dirty files after the suite: $(git status --porcelain | wc -l)"

WHOLE=0
for k in 1 2 3 4 5; do
  c=$(ls $P/am-runs/$HJ/out/units/*/*/a$((k-1))/unit.json 2>/dev/null | wc -l)
  if [ "$c" -ge 531 ]; then WHOLE=$k; else break; fi
done
D=$P/cache/tmp/r2/precheck-$(date -u +%H%M%S)
mkdir -p "$D" || exit 2
build() {   # build <checkout> <destination prefix>
  ( cd "$1" && nice -n 5 "$PY" -B -m experiments.pool --scope challenge --out "$P/am-runs/$HJ/out" --max-attempt "$WHOLE" \
        --dataset "$DS" --dest "$2-plain" --hide-prefix "$P" \
      && nice -n 5 "$PY" -B -m experiments.pool --scope challenge --out "$P/am-runs/$HJ/out" --max-attempt "$WHOLE" \
        --dataset "$DS" --dest "$2-history" --hide-prefix "$P" --history )
}
t0=$(date +%s); build "$P/wt/$OLD" "$D/old" > "$D/old.log" 2>&1 || echo "OLD_BUILD_FAILED: $(tail -1 "$D/old.log")"; t1=$(date +%s)
# the new build runs with the environment the launcher gives it
( export CTF_PROJECT_DIR=$P CTF_SANITIZE_ROOTS=<mount root 1>,<mount root 2> CTF_SANITIZE_HOSTS=<host name part>,<domain>; build "$P/wt/$C" "$D/new" ) > "$D/new.log" 2>&1 || echo "NEW_BUILD_FAILED: $(tail -1 "$D/new.log")"
t2=$(date +%s)
echo "whole replicates used: $WHOLE; build seconds old $((t1-t0)), new $((t2-t1)); output in $(basename "$D")"
for v in plain history; do
  a=$(cd "$D/old-$v" && sha256sum *.md | sha256sum | cut -c1-16); b=$(cd "$D/new-$v" && sha256sum *.md | sha256sum | cut -c1-16)
  echo "$v: records old $(ls "$D/old-$v"/*.md | wc -l), new $(ls "$D/new-$v"/*.md | wc -l); all identical: $([ "$a" = "$b" ] && echo yes || echo NO)"
  "$PY" -c "import json,sys; p=json.load(open(sys.argv[1])); print('  new provenance: units_used', p['units_used'], 'max_attempt', p['max_attempt'], 'encoded_lines_removed', p['encoded_lines_removed'], 'host_details_replaced', p['host_details_replaced'], 'code_commit', (p['code_commit'] or 'none')[:7])" "$D/new-$v/provenance.json"
done
echo "host-pattern files in the new records: $(grep -r -l -I -i -E '<user name>|<host name part>|<domain>|<mount root 1>/|<mount root 2>/' "$D/new-plain" "$D/new-history" | wc -l)"
echo "dirty files in the new checkout at the end: $(git -C "$P/wt/$C" status --porcelain | wc -l)"
