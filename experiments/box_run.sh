#!/usr/bin/env bash
# Run one experiment plan on the box as a recorded job, then score it and build the report.
#   bash experiments/box_run.sh <job-id> <plan.yaml> <concurrency> [extra run_matrix arguments]
# Run from the repository checkout the job should use; the commit is written to the run directory.
# Start it inside tmux:  tmux new-session -d -s am-<job-id> "bash experiments/box_run.sh ..."
set -u
JOB=$1; PLAN=$2; CONC=$3; shift 3
P=${CTF_PROJECT_DIR:-/local1/yubenjamin2022/cse291-ctf}
PY=${CTF_PYTHON:-$P/tools/harness-env/bin/python}
RUN=$P/am-runs/$JOB
OUT=$RUN/out
mkdir -p "$RUN" "$P/runs/sandbox-homes" "$P/cache/tmp" "$P/cache/ghidra-home" "$P/cache/decomp"
export TMPDIR=$P/cache/tmp PYTHONUNBUFFERED=1
export CTF_KEY_FILE=$P/.vllm_key
DATASET=$(awk '$1=="dataset:"{print $2}' "$PLAN")
ENDPOINT=$(awk '$1=="endpoint:"{print $2}' "$PLAN")
export CTF_CARRY_ENDPOINT=$ENDPOINT
{
  echo "RUNTIME_HPARAMS_BEGIN"
  echo "job=$JOB started=$(date -u +%FT%TZ) host=$(hostname -s) concurrency=$CONC extra=$*"
  echo "commit=$(git rev-parse HEAD) dirty_files=$(git status --porcelain | wc -l)"
  echo "plan=$PLAN plan_sha256=$(sha256sum "$PLAN" | cut -c1-16)"
  sed 's/^/plan| /' "$PLAN"
  echo "served_models=$(curl -s -m 10 -H "Authorization: Bearer $(cat "$CTF_KEY_FILE")" "$ENDPOINT/models" | tr ',' '\n' | grep -o '"id":"[^"]*"' | head -3 | tr '\n' ' ')"
  echo "rootfs=$(readlink -f "$P/sandbox/rootfs") bwrap=$("$P/tools/bin/bwrap" --version 2>&1 | head -1)"
  echo "RUNTIME_HPARAMS_END"
} | tee "$RUN/run.log"
git rev-parse HEAD > "$RUN/COMMIT"
cp "$PLAN" "$RUN/plan.yaml"
# The model-written summary arm (experiments/facts.py) calls the server itself.
export CTF_CARRY_MODEL=${CTF_CARRY_MODEL:-$("$PY" -c "import yaml,sys; p=yaml.safe_load(open(sys.argv[1])); print(yaml.safe_load(open(p['arms'][0]['config']))['parameter']['model'])" "$PLAN")}

"$PY" -m experiments.run_matrix --plan "$PLAN" --out "$OUT" --concurrency "$CONC" "$@" 2>&1 | tee -a "$RUN/run.log"
rc=${PIPESTATUS[0]}
echo "RUN_MATRIX_EXIT rc=$rc $(date -u +%FT%TZ)" | tee -a "$RUN/run.log"
"$PY" -m experiments.score --out "$OUT" --dataset "$DATASET" --write 2>&1 | tail -40 | tee -a "$RUN/run.log"
"$PY" -m experiments.metrics --out "$OUT" --dataset "$DATASET" 2>&1 | tail -20 | tee -a "$RUN/run.log"
# Sandbox scratch of finished attempts is removed by the harness; what killed segments leave
# behind under runs/sandbox-homes is left in place and reported, never deleted here.
echo "sandbox scratch left: $(ls "$P/runs/sandbox-homes" | wc -l) directories" | tee -a "$RUN/run.log"
if [ "$rc" = "0" ]; then echo "JOB_DONE $JOB $(date -u +%FT%TZ)" | tee -a "$RUN/run.log"; else echo "JOB_FAIL $JOB rc=$rc $(date -u +%FT%TZ)" | tee -a "$RUN/run.log"; fi
