#!/usr/bin/env bash
# Four arms on the 20 held-out challenges of origin/phase1-phase2 (experiments/phase1/challenges.yaml),
# test split, one attempt per arm, 30 rounds, local vLLM with max-model-len 32768 (the phase1-phase2 window).
#   control  config/qwen_memory_facts_guidance.yaml
#   callfmt  + memory.call_format: xml, parameter.text_tool_calls   (ideas 1 and 2)
#   pyrun    + parameter.python_run                                  (python_run tool)
#   all      all three
# Arms of one challenge run one after another (they share the challenge server), in an order
# rotated per challenge; WORKERS challenges run at a time. Usage: run.sh RUN_DIR [WORKERS]
set -u
RUN=$(cd "$1" && pwd); WORKERS=${2:-4}
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$ROOT"
source ../ctf-env/bin/activate
one() {
  n=$1; chal=$2; arms=(control callfmt pyrun all)
  for k in 0 1 2 3; do
    arm=${arms[$(( (n + k) % 4 ))]}
    case $arm in
      control) cfg=config/qwen_memory_facts_guidance.yaml; extra="";;
      callfmt) cfg=config/qwen_memory_facts_guidance_callfmt.yaml; extra="";;
      pyrun)   cfg=config/qwen_memory_facts_guidance_pyrun.yaml; extra="";;
      all)     cfg=config/qwen_memory_facts_guidance_pyrun.yaml; extra="--text-tool-calls on --memory-call-format xml";;
    esac
    echo "$(date -u +%FT%TZ) START $arm $chal"
    timeout --signal=TERM 45m python llm_ctf_solve.py --challenge "$chal" --split test \
      -c "$cfg" -m 30 -q $extra -L "$RUN/logs/$arm" > "$RUN/stdout/$arm-$chal.txt" 2>&1
    echo "$(date -u +%FT%TZ) DONE $arm $chal exit=$?"
  done
}
export -f one; export RUN
nl -v0 -w1 -s' ' "$RUN/${LIST:-challenges.txt}" | xargs -P "$WORKERS" -L1 bash -c 'one "$0" "$1"'
echo "$(date -u +%FT%TZ) ALL DONE"
