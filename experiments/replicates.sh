#!/usr/bin/env bash
# Make a job view that holds only the first N replicates of a run, so that a run ordered
# replicate by replicate (plan key `order: by_attempt`) can be analysed and published after any
# whole replicate, while it is still running.
#   CTF_PROJECT_DIR=... bash experiments/replicates.sh <job-id> <N>
# Writes $CTF_PROJECT_DIR/am-runs/<job-id>-r<N>/ with run.log, COMMIT, plan.yaml and out/ in which
# every unit directory a0..a<N-1> that is finished is a hard-linked copy (the job's own files are
# never changed) and `attempts` in the stored plans reads N. Prints how many units each arm has,
# and exits 3 if any arm lacks finished units for the N replicates (the view is still written).
set -u
JOB=$1; N=$2
P=${CTF_PROJECT_DIR:?set CTF_PROJECT_DIR to the project directory}
SRC=$P/am-runs/$JOB
DST=$P/am-runs/$JOB-r$N
[ -d "$SRC/out/units" ] || { echo "no units under $SRC/out"; exit 2; }
case "$N" in ''|*[!0-9]*) echo "N must be a whole number"; exit 2;; esac
rm -rf "$DST.tmp"; mkdir -p "$DST.tmp/out/units"
for f in run.log COMMIT; do [ -f "$SRC/$f" ] && cp "$SRC/$f" "$DST.tmp/$f"; done
for f in "$SRC/plan.yaml" "$SRC/out/plan.yaml"; do
  [ -f "$f" ] && sed -E "s/^attempts:[[:space:]]*[0-9]+/attempts: $N/" "$f" > "$DST.tmp/${f#$SRC/}"
done
[ -f "$SRC/out/challenges.txt" ] && cp "$SRC/out/challenges.txt" "$DST.tmp/out/challenges.txt"
missing=0
total=$(grep -c . "$SRC/out/challenges.txt" 2>/dev/null || echo 0)   # challenges in the plan
for arm_dir in "$SRC"/out/units/*/; do
  arm=$(basename "$arm_dir"); have=0; want=0
  for chal_dir in "$arm_dir"*/; do
    chal=$(basename "$chal_dir")
    k=0
    while [ $k -lt "$N" ]; do
      want=$((want+1))
      if [ -f "$chal_dir/a$k/unit.json" ]; then
        mkdir -p "$DST.tmp/out/units/$arm/$chal"
        cp -al "$chal_dir/a$k" "$DST.tmp/out/units/$arm/$chal/a$k" && have=$((have+1))
      fi
      k=$((k+1))
    done
  done
  [ "$total" -gt 0 ] && want=$((total * N))    # challenges not started yet have no directory
  echo "$arm: $have of $want units"
  [ "$have" -lt "$want" ] && missing=1
done
rm -rf "$DST"; mv "$DST.tmp" "$DST"
echo "view written: $DST (first $N replicates)"
[ "$missing" = 0 ] || { echo "INCOMPLETE: at least one arm lacks finished units for $N replicates"; exit 3; }
