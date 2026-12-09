#!/usr/bin/env bash
cd /home/ubuntu/project/cse291-ctf-agent
D=logs/ubuntu/subset-local9-m3-20261209
for c in $(grep -v '^#' config/challenges/dev-subset-local-9.txt); do
  echo "=== $(date -u +%H:%M:%S) $c" >> $D/batch.log
  timeout 3600 .venv-agent/bin/python llm_ctf_solve.py -c config/qwen_memory_facts.yaml \
    --split development --challenge "$c" --backend vllm --model Qwen/Qwen2.5-7B-Instruct \
    --noninteractive-apt on --logdir $D/logs --disable-markdown > $D/$c.out 2>&1
  echo "rc=$?" >> $D/batch.log
done
echo "=== DONE $(date -u +%H:%M:%S)" >> $D/batch.log
