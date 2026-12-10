#!/usr/bin/env bash
# vLLM server for the experiments: one GPU, localhost only, key-protected. This is the launcher
# the runs of 2026-12-09 and 2026-12-10 used, with the machine's paths replaced by variables.
#   CTF_PROJECT_DIR=<dir> CTF_GPU=<index> bash experiments/serve_model.sh 2>&1 | tee serve.log
# Settings (environment; defaults in brackets are the values of the 7B runs):
#   CTF_SERVE_MODEL  [Qwen/Qwen2.5-7B-Instruct-AWQ]  weights, a Hugging Face id or a local path
#   CTF_SERVED_NAME  [Qwen/Qwen2.5-7B-Instruct]      the model name the configs and plans use
#   CTF_PORT [18291]   CTF_MAX_LEN [32768]   CTF_GPU_MEM [0.90]   CTF_MAX_SEQS [64]
#   CTF_SERVE_EXTRA  [--enable-auto-tool-choice --tool-call-parser hermes]
#                    server-side tool-call parsing for Qwen2.5; the vllm_native backend needs it
#   CTF_VLLM [vllm]  the vllm executable (the runs used vLLM 0.19.1, where prefix caching is on
#                    by default)
#   CTF_HF_HOME [$CTF_PROJECT_DIR/hf_home]   CTF_HF_OFFLINE [0; the runs used 1 with the weights
#                    downloaded beforehand]
# The API key is created on first use in $CTF_PROJECT_DIR/.vllm_key (mode 600) and is never
# printed; experiments/box_run.sh and the plans read the same file.
# The script refuses to start when the GPU already has a compute process or more than 200 MiB in
# use. It tries twice. To stop the server for good, create the file $CTF_PROJECT_DIR/serve.STOP
# before ending the vllm process; otherwise the second attempt starts.
set -u
P=${CTF_PROJECT_DIR:?set CTF_PROJECT_DIR to the project directory}
GPU=${CTF_GPU:?set CTF_GPU to the index of the GPU to use}
MODEL=${CTF_SERVE_MODEL:-Qwen/Qwen2.5-7B-Instruct-AWQ}
SERVED=${CTF_SERVED_NAME:-Qwen/Qwen2.5-7B-Instruct}
PORT=${CTF_PORT:-18291}
MAXLEN=${CTF_MAX_LEN:-32768}
GPUMEM=${CTF_GPU_MEM:-0.90}
MAXSEQS=${CTF_MAX_SEQS:-64}
EXTRA_DEFAULT="--enable-auto-tool-choice --tool-call-parser hermes"
EXTRA=${CTF_SERVE_EXTRA-$EXTRA_DEFAULT}
VLLM=${CTF_VLLM:-vllm}
command -v "$VLLM" >/dev/null 2>&1 || { echo "SERVE_ABORT vllm executable not found: $VLLM"; exit 2; }
command -v nvidia-smi >/dev/null 2>&1 || { echo "SERVE_ABORT nvidia-smi not found"; exit 2; }

export CUDA_VISIBLE_DEVICES=$GPU
export HF_HOME=${CTF_HF_HOME:-$P/hf_home} HF_HUB_OFFLINE=${CTF_HF_OFFLINE:-0}
export XDG_CACHE_HOME=$P/cache/xdg VLLM_CACHE_ROOT=$P/cache/vllm TMPDIR=$P/cache/tmp
export TRITON_CACHE_DIR=$P/cache/triton TORCHINDUCTOR_CACHE_DIR=$P/cache/inductor
mkdir -p "$HF_HOME" "$XDG_CACHE_HOME" "$VLLM_CACHE_ROOT" "$TMPDIR" "$TRITON_CACHE_DIR" "$TORCHINDUCTOR_CACHE_DIR" \
    || { echo "SERVE_ABORT cannot create cache directories under the project directory"; exit 2; }
KEYFILE=$P/.vllm_key
if [ ! -s "$KEYFILE" ]; then (umask 077; head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n' > "$KEYFILE"); fi
chmod 600 "$KEYFILE"
VLLM_API_KEY=$(cat "$KEYFILE"); export VLLM_API_KEY

uuid=$(nvidia-smi --query-gpu=index,uuid --format=csv,noheader | awk -F', ' -v g="$GPU" '$1==g{print $2}')
attempt=1
while [ $attempt -le 2 ]; do
  # Checked right before every start: the card must have no compute process at all.
  holders=$(nvidia-smi --query-compute-apps=gpu_uuid,pid --format=csv,noheader | grep -c "$uuid")
  used=$(nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits | awk -F', ' -v g="$GPU" '$1==g{print $2}')
  if [ -z "$uuid" ] || [ "$holders" != "0" ] || [ "${used:-99999}" -gt 200 ]; then
    echo "SERVE_ABORT gpu $GPU not free (holders=$holders used=${used}MiB) $(date -u +%FT%TZ)"; exit 3
  fi
  echo "RUNTIME_HPARAMS_BEGIN"
  echo "attempt=$attempt gpu=$GPU model=$MODEL served_name=$SERVED port=$PORT max_model_len=$MAXLEN gpu_mem_util=$GPUMEM max_num_seqs=$MAXSEQS seed=0"
  echo "extra_args=$EXTRA"
  echo "vllm=$("$VLLM" --version 2>/dev/null | tail -1) offline=$HF_HUB_OFFLINE started=$(date -u +%FT%TZ)"
  echo "RUNTIME_HPARAMS_END"
  # shellcheck disable=SC2086
  "$VLLM" serve "$MODEL" --served-model-name "$SERVED" --host 127.0.0.1 --port "$PORT" \
      --max-model-len "$MAXLEN" --gpu-memory-utilization "$GPUMEM" --seed 0 $EXTRA --max-num-seqs "$MAXSEQS"
  rc=$?
  echo "SERVE_EXIT rc=$rc attempt=$attempt $(date -u +%FT%TZ)"
  [ -f "$P/serve.STOP" ] && { echo "SERVE_STOPPED on request"; exit 0; }
  attempt=$((attempt+1))
  sleep 20
done
echo "SERVE_FAIL after 2 attempts $(date -u +%FT%TZ)"
exit 1
