#!/usr/bin/env bash
# Runs on the experiment box. Builds the two pooled records from the whole replicates of the first
# held-out job, then launches the second held-out comparison from the checkout of one commit.
#   launch_second.sh <checkout-short> <job-id> <replicates> <concurrency> <first-job-id>
# Prints one line that starts with LAUNCHED or LAUNCH_FAIL. Refuses a second launch of the same job.
set -u
C=$1; J=$2; K=$3; CONC=$4; HJ=$5
P=<project dir>
W=$P/wt/$C
PY=$P/tools/harness-env/bin/python
M=$P/memory-second
DS=$P/bench/NYU_CTF_Bench/test_dataset.json
LIST=config/challenges/a6000/variant-with-boxonly/heldout-static.txt
N=59; ARMS=9
[ -d "$W" ] || { echo "LAUNCH_FAIL no checkout $W"; exit 2; }
cd "$W" || exit 2
[ "$(git status --porcelain | wc -l)" = 0 ] || { echo "LAUNCH_FAIL checkout $W is not clean"; exit 2; }
for f in memory/skills/dev_all_models/general.md memory/skills/dev_all_models/rev.md memory/notes/team/general.md \
         memory/notes/team/rev.md experiments/plans/heldout_second.yaml experiments/pool.py "$LIST" \
         config/a6000/q7b_skills.yaml config/a6000/q7b_team_notes.yaml config/a6000/q7b_team_harness.yaml \
         config/a6000/q7b_team_memory.yaml; do
  [ -f "$f" ] || { echo "LAUNCH_FAIL missing $f in $W"; exit 2; }
done
tmux has-session -t "=am-$J" 2>/dev/null && { echo "LAUNCH_FAIL session am-$J exists"; exit 2; }
[ -e "$P/am-runs/$J" ] && { echo "LAUNCH_FAIL run directory of $J exists"; exit 2; }
# Whole replicates of the first job: the pooled records are built from exactly these.
WHOLE=0
for k in 1 2 3 4 5; do
  c=$(ls $P/am-runs/$HJ/out/units/*/*/a$((k-1))/unit.json 2>/dev/null | wc -l)
  if [ "$c" -ge $((N*ARMS)) ]; then WHOLE=$k; else break; fi
done
[ "$WHOLE" -ge 2 ] || { echo "LAUNCH_FAIL only $WHOLE whole replicates in $HJ"; exit 2; }
if [ ! -f "$M/BUILT" ]; then
  rm -rf "$M" && mkdir -p "$M" || { echo "LAUNCH_FAIL cannot create $M"; exit 2; }
  export PYTHONDONTWRITEBYTECODE=1 TMPDIR=$P/cache/tmp
  # The builder replaces host details in the pooled texts by the sanitizer's rules; these name
  # what the rules must cover besides this machine's own user, mount and host names.
  export CTF_PROJECT_DIR=$P CTF_SANITIZE_ROOTS=<mount root 1>,<mount root 2> CTF_SANITIZE_HOSTS=<host name part>,<domain>
  if ! { nice -n 5 "$PY" -m experiments.pool --scope challenge --out "$P/am-runs/$HJ/out" --max-attempt "$WHOLE" \
           --dataset "$DS" --dest "$M/heldout_first_run" --hide-prefix "$P" \
      && nice -n 5 "$PY" -m experiments.pool --scope challenge --out "$P/am-runs/$HJ/out" --max-attempt "$WHOLE" \
           --dataset "$DS" --dest "$M/heldout_first_run_history" --hide-prefix "$P" --history; } > "$M/build.log" 2>&1; then
    echo "LAUNCH_FAIL pool build failed: $(tail -1 "$M/build.log")"; exit 2
  fi
  n1=$(ls "$M"/heldout_first_run/*.md | wc -l); n2=$(ls "$M"/heldout_first_run_history/*.md | wc -l)
  if [ "$n1" != "$N" ] || [ "$n2" != "$N" ]; then echo "LAUNCH_FAIL pooled records for $n1 and $n2 challenges, expected $N"; exit 2; fi
  # The challenges no source unit solved: the pool arms are also compared on these alone.
  "$PY" -c "import json,sys; p=json.load(open(sys.argv[1])); print('\n'.join(sorted(c for c,s in p['per_challenge'].items() if s['solved_units']==0)))" \
      "$M/heldout_first_run/provenance.json" > "$M/unsolved-before.txt" || { echo "LAUNCH_FAIL cannot list the unsolved challenges"; exit 2; }
  [ -s "$M/unsolved-before.txt" ] || { echo "LAUNCH_FAIL the list of unsolved challenges is empty"; exit 2; }
  echo "whole_replicates=$WHOLE built=$(date -u +%FT%TZ) commit=$(git rev-parse HEAD)" > "$M/BUILT"
fi
code=$(curl -s -m 15 -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $(cat $P/.vllm_key)" http://127.0.0.1:18291/v1/models)
[ "$code" = 200 ] || { echo "LAUNCH_FAIL the model server does not answer (http $code)"; exit 3; }
tmux new-session -d -s "am-$J" "cd $W && CTF_PROJECT_DIR=$P CTF_MODEL=Qwen/Qwen2.5-7B-Instruct \
CTF_BASE_CONFIG=config/a6000/q7b.yaml CTF_SKILLS_CONFIG=config/a6000/q7b_skills.yaml \
CTF_TEAM_NOTES_CONFIG=config/a6000/q7b_team_notes.yaml CTF_TEAM_HARNESS_CONFIG=config/a6000/q7b_team_harness.yaml \
CTF_TEAM_MEMORY_CONFIG=config/a6000/q7b_team_memory.yaml CTF_POOL_DIR=$M/heldout_first_run \
CTF_POOL_HISTORY_DIR=$M/heldout_first_run_history CTF_HELDOUT_LIST=$LIST CTF_B=30 CTF_S=10 CTF_K=$K \
bash experiments/box_run.sh $J experiments/plans/heldout_second.yaml $CONC" \
  || { echo "LAUNCH_FAIL tmux could not start the session am-$J"; exit 3; }
echo "LAUNCHED am-$J from $W at $(date -u +%FT%TZ); pooled records from $WHOLE replicates of $HJ ($(cat "$M/BUILT"))"
