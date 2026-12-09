#!/usr/bin/env bash
# Run one experiment plan as a recorded job, then score it and build the report.
#   CTF_PROJECT_DIR=/path/to/project bash experiments/box_run.sh <job-id> <plan.yaml> <concurrency> [run_matrix arguments]
# Run from the repository checkout the job should use (one checkout per commit: a running job
# reads the solver's code at every segment, so its checkout must not change under it).
# The plan may refer to ${CTF_PROJECT_DIR}; the rendered copy is what runs and what is stored.
# Start it inside tmux:  tmux new-session -d -s am-<job-id> "cd <checkout> && CTF_PROJECT_DIR=... bash experiments/box_run.sh ..."
set -u
JOB=$1; PLAN_SRC=$2; CONC=$3; shift 3
P=${CTF_PROJECT_DIR:?set CTF_PROJECT_DIR to the project directory}
export CTF_PROJECT_DIR=$P
PY=${CTF_PYTHON:-$P/tools/harness-env/bin/python}
RUN=$P/am-runs/$JOB
OUT=$RUN/out
mkdir -p "$RUN" "$P/runs/sandbox-homes" "$P/cache/tmp" "$P/cache/ghidra-home" "$P/cache/decomp"
export TMPDIR=$P/cache/tmp PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
export CTF_KEY_FILE=$P/.vllm_key
PLAN=$RUN/plan.yaml
"$PY" -c "import os,sys; sys.stdout.write(os.path.expandvars(open(sys.argv[1]).read()))" "$PLAN_SRC" > "$PLAN" || exit 2
# A variable the plan names and the launch did not set stays as ${NAME}: stop and say which.
if grep -v '^ *#' "$PLAN" | grep -o '\${[A-Za-z_][A-Za-z0-9_]*}' | sort -u | grep . ; then
  echo "PLAN_ERROR: the variables above are not set; nothing was run" | tee "$RUN/run.log"; exit 2
fi
DATASET=$(awk '$1=="dataset:"{print $2}' "$PLAN")
ENDPOINT=$(awk '$1=="endpoint:"{print $2}' "$PLAN")
# The model-written summary arm (experiments/facts.py) calls the server itself.
export CTF_CARRY_ENDPOINT=$ENDPOINT
export CTF_CARRY_MODEL=${CTF_CARRY_MODEL:-$("$PY" -c "import yaml,sys; p=yaml.safe_load(open(sys.argv[1])); print((p.get('env') or {}).get('CTF_MODEL') or yaml.safe_load(open(p['arms'][0]['config']))['parameter']['model'])" "$PLAN")}
{
  echo "RUNTIME_HPARAMS_BEGIN"
  echo "job=$JOB started=$(date -u +%FT%TZ) concurrency=$CONC extra=$*"
  echo "commit=$(git rev-parse HEAD) dirty_files=$(git status --porcelain | wc -l)"
  echo "plan_source=$PLAN_SRC plan_sha256=$(sha256sum "$PLAN_SRC" | cut -c1-16)"
  sed 's/^/plan| /' "$PLAN_SRC"
  for c in $(grep -o 'config: [^,} ]*' "$PLAN" | awk '{print $2}' | sort -u); do
    echo "config=$c sha256=$(sha256sum "$c" | cut -c1-16)"
    awk '/^parameter:/{p=1;next} /^[a-z]/{p=0} p&&NF{print "config| " $0}' "$c"
  done
  echo "served_models=$(curl -s -m 10 -H "Authorization: Bearer $(cat "$CTF_KEY_FILE")" "$ENDPOINT/models" | tr ',' '\n' | grep -o '"id":"[^"]*"' | head -1)"
  echo "rootfs=$(basename "$(readlink -f "$P/sandbox/rootfs")") bwrap=$("$P/tools/bin/bwrap" --version 2>&1 | head -1) carry_model=$CTF_CARRY_MODEL"
  echo "RUNTIME_HPARAMS_END"
} | tee "$RUN/run.log"
git rev-parse HEAD > "$RUN/COMMIT"

"$PY" -m experiments.run_matrix --plan "$PLAN" --out "$OUT" --concurrency "$CONC" "$@" 2>&1 | tee -a "$RUN/run.log"
rc=${PIPESTATUS[0]}
echo "RUN_MATRIX_EXIT rc=$rc $(date -u +%FT%TZ)" | tee -a "$RUN/run.log"
"$PY" -m experiments.score --out "$OUT" --dataset "$DATASET" --write 2>&1 | tail -40 | tee -a "$RUN/run.log"
"$PY" -m experiments.metrics --out "$OUT" --dataset "$DATASET" 2>&1 | tail -20 | tee -a "$RUN/run.log"
# Sandbox scratch of finished attempts is removed by the harness; what killed segments leave
# behind under runs/sandbox-homes is left in place and reported, never deleted here.
echo "sandbox scratch left: $(ls "$P/runs/sandbox-homes" | wc -l) directories" | tee -a "$RUN/run.log"
if [ "$rc" = "0" ]; then echo "JOB_DONE $JOB $(date -u +%FT%TZ)" | tee -a "$RUN/run.log"; else echo "JOB_FAIL $JOB rc=$rc $(date -u +%FT%TZ)" | tee -a "$RUN/run.log"; fi
