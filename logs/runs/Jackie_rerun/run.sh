#!/usr/bin/env bash
# Paired run: M3 memory (control) vs M3 memory + guidance (error hints, guardrails, notes),
# Phase 1 development set (10 challenges), 30 rounds in both arms, local vLLM (32768 tokens, the phase1-phase2 window; the original run used 8000).
# Arms alternate per challenge. Usage: run.sh RUN_DIR
set -u
RUN=$1
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$ROOT"
source ../ctf-env/bin/activate
ROUNDS=30
while read -r chal; do
  [ -z "$chal" ] && continue
  for arm in control guidance; do
    if [ $arm = control ]; then cfg=config/qwen_memory_facts.yaml; else cfg=config/qwen_memory_facts_guidance.yaml; fi
    echo "$(date -u +%FT%TZ) START $arm $chal"
    timeout --signal=TERM 45m python llm_ctf_solve.py --challenge "$chal" --split development \
      -c "$cfg" -m $ROUNDS -q -L "$RUN/logs" > "$RUN/stdout/$arm-$chal.txt" 2>&1
    echo "$(date -u +%FT%TZ) DONE $arm $chal exit=$?"
  done
done < "$RUN/challenges.txt"
echo "$(date -u +%FT%TZ) ALL DONE"
