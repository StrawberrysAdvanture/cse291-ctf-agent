#!/usr/bin/env bash
# Serve the baseline model. Default settings match model_server in
# experiments/phase1/qwen_phase1.yaml (the frozen Phase 1 baseline).
#
# Context window and rope scaling are overridable via env vars, so the same
# script serves the Phase 2 context-window experiment without a second copy.
# Defaults reproduce the Phase 1 baseline byte-for-byte:
#   MAX_MODEL_LEN=32768, no rope scaling.
# Phase 2 (64k) is served with:
#   MAX_MODEL_LEN=65536 \
#   ROPE_SCALING='{"rope_type":"yarn","factor":2.0,"original_max_position_embeddings":32768}' \
#   scripts/start-vllm.sh
set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

source "$PROJECT_ROOT/vllm-env/bin/activate"

unset LD_LIBRARY_PATH

# Model repo / revision / quantization are overridable so one script serves both the Phase 1
# baseline (AWQ, the defaults below) and the Phase 2 unquantized experiment, without a second copy.
# Defaults reproduce the Phase 1 baseline byte-for-byte. For the fp16/bf16 experiment:
#   HF_REPO=Qwen/Qwen2.5-7B-Instruct REVISION= QUANTIZATION=none DTYPE=bfloat16 \
#   MAX_MODEL_LEN=16384 GPU_MEM_UTIL=0.90 scripts/start-vllm.sh
# The served model name is pinned to Qwen/Qwen2.5-7B-Instruct either way, so the agent config's
# parameter.model (and the run_batch preflight) match regardless of which weights are loaded.
HF_REPO="${HF_REPO:-Qwen/Qwen2.5-7B-Instruct-AWQ}"
# Use `-` (not `:-`) so an explicitly empty REVISION="" means "no revision pin" (the fp16 repo has
# no AWQ commit); only an *unset* REVISION falls back to the pinned Phase 1 AWQ revision.
REVISION="${REVISION-b25037543e9394b818fdfca67ab2a00ecc7dd641}"
# awq_marlin needs compute capability >= 8.0 (L4, L40S, A10G); use --quantization awq on a T4;
# set QUANTIZATION=none to serve unquantized weights (the --quantization flag is then omitted).
QUANTIZATION="${QUANTIZATION:-awq_marlin}"
DTYPE="${DTYPE:-half}"
MAX_MODEL_LEN="${MAX_MODEL_LEN:-32768}"
GPU_MEM_UTIL="${GPU_MEM_UTIL:-0.85}"
# The name the agent addresses; must equal the config's parameter.model. Default keeps the Phase 1
# baseline byte-for-byte (7B weights served under the 7B name). For the Phase 2 larger-model
# diagnostic, serve the real size under its own name, e.g.:
#   HF_REPO=Qwen/Qwen2.5-14B-Instruct-AWQ REVISION= SERVED_NAME=Qwen/Qwen2.5-14B-Instruct \
#   MAX_MODEL_LEN=16384 GPU_MEM_UTIL=0.90 scripts/start-vllm.sh
SERVED_NAME="${SERVED_NAME:-Qwen/Qwen2.5-7B-Instruct}"

REV_ARGS=()
if [ -n "$REVISION" ]; then
  REV_ARGS=(--revision "$REVISION")
fi
QUANT_ARGS=()
if [ "$QUANTIZATION" != "none" ]; then
  QUANT_ARGS=(--quantization "$QUANTIZATION")
fi

# Optional YaRN rope scaling to extend context beyond the 32768 native window.
# Set ROPE_SCALING to a vLLM rope-scaling JSON string to enable it.
ROPE_ARGS=()
if [ -n "${ROPE_SCALING:-}" ]; then
  ROPE_ARGS=(--rope-scaling "$ROPE_SCALING")
fi

exec vllm serve "$HF_REPO" \
  "${REV_ARGS[@]}" \
  --served-model-name "$SERVED_NAME" \
  "${QUANT_ARGS[@]}" \
  --dtype "$DTYPE" \
  --max-model-len "$MAX_MODEL_LEN" \
  --gpu-memory-utilization "$GPU_MEM_UTIL" \
  "${ROPE_ARGS[@]}" \
  --seed 0 \
  --host 127.0.0.1 \
  --port 8000
