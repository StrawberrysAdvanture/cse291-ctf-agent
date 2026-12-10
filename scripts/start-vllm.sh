#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VLLM_ENV="${VLLM_ENV:-$REPO_ROOT/.venv-vllm}"

source "$VLLM_ENV/bin/activate"

unset LD_LIBRARY_PATH

exec vllm serve Qwen/Qwen2.5-7B-Instruct-AWQ \
  --served-model-name Qwen/Qwen2.5-7B-Instruct \
  --quantization awq \
  --dtype half \
  --max-model-len 8000 \
  --gpu-memory-utilization 0.80 \
  --host 127.0.0.1 \
  --port "${VLLM_PORT:-18000}"
