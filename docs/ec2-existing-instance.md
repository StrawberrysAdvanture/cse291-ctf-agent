# Existing EC2 instance setup

Run from the repository root on `jacky`. Do not run `aws/ctf-aws.sh launch`,
`aws/remote/bootstrap.sh`, or `aws/remote/job.sh` on this manually managed host:
those scripts manage infrastructure, download data/models, or shut down the host.

## Python environments

System prerequisites: `build-essential`, `python3-dev`, and `python3-venv`.
Triton requires a C compiler even when using prebuilt vLLM wheels.

```bash
python3 -m venv .venv-agent
.venv-agent/bin/python -m pip install -r requirements-agent-ec2.txt
python3 -m venv .venv-vllm
.venv-vllm/bin/python -m pip install -r requirements-vllm-ec2.txt
.venv-agent/bin/python -m pytest tests/ -q
```

The vLLM version matches the AWS runner. The agent uses httpx 0.27.2 because
Anthropic 0.25.7 fails to construct a client with httpx 0.28.1.
Environments and `keys.cfg` are ignored by Git. The local endpoint is
`MODEL_URL: http://127.0.0.1:18000/v1` in `keys.cfg`.

## First model smoke test (7B download approved)

The user approved downloading only Qwen2.5-7B-Instruct-AWQ. Start the existing launcher:

```bash
bash scripts/start-vllm.sh
```

It serves the AWQ model on localhost port 18000 with 15000 context tokens and 80%
GPU memory utilization. In another terminal:

```bash
curl --fail http://127.0.0.1:18000/v1/models
curl --fail http://127.0.0.1:18000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"Qwen/Qwen2.5-7B-Instruct","messages":[{"role":"user","content":"Reply OK"}],"max_tokens":8,"temperature":0}'
```

## First CTF experiment (requires challenge preparation and approval)

The challenge image `ctfenv`, Docker network `ctfnet`, and development dataset
must exist first. They are not downloaded or built by the lightweight setup.
The image build is large; review `Dockerfile` before building. Dataset loading
can trigger a download. Select an instructor-approved development challenge and
check its service requirements without opening reference solutions.

The existing baseline config limits the run to three rounds:

```bash
.venv-agent/bin/python llm_ctf_solve.py \
  --config config/qwen_baseline.yaml \
  --split development --challenge 2016q-cry-sleeping_guard \
  --backend vllm --model Qwen/Qwen2.5-7B-Instruct \
  --logdir logs/ubuntu/ec2-first
```

The config overrides some CLI parameters, including max_rounds; change the
chosen config deliberately when changing the round budget. This command has
not been executed against a real model. No benchmark results are implied.

## Git upstream

`jacky` was created at `origin/aws-gpu-runner` commit
`55b21725195cfd23258929f5b5e384de1063d15d`. Its upstream is configured as
`origin/jacky`, which did not exist during setup. Publishing requires approval;
then `git push -u origin jacky` establishes the actual remote branch.

## Verified setup status

- Host DMI: Amazon EC2, g6.xlarge; NVIDIA L4, 23034 MiB VRAM.
- Driver 595.91.07; CUDA driver compatibility reports 13.2.
- Python 3.12.3; PyTorch 2.7.1+cu126 (CUDA runtime 12.6),
  vLLM 0.10.1.1, Transformers 4.55.2.
- vLLM detects the CUDA platform; a two-element GPU tensor test passed.
- Both environments pass `pip check`; existing offline tests: 88 passed.
- Server CLI help passed. A single real 7B inference request passed: prompt
  "Reply with exactly OK", response "OK", 33 prompt tokens and 2 completion tokens.
  The server was stopped afterward. No CTF evaluation was run.
- NVIDIA modules were loaded manually; `/etc/modules-load.d/ctf-nvidia.conf`
  now requests nvidia and nvidia_uvm at boot. Future boot behavior is unverified.
- Docker Engine and Compose are installed. With explicit user approval, ubuntu
  was added to the docker group. Reconnect SSH to activate the membership.
- Dataset v20250206, ctfenv image, official Sleeping Guard service image, and
  ctfnet were prepared. The optional image bootstrap reported missing tools;
  see logs/ubuntu/sleeping-guard-first/diagnostics.md. The user stopped the
  evaluation before harness launch and requested diagnostics only.
- No infrastructure changes, commits, or pushes were performed.

Only `Qwen/Qwen2.5-7B-Instruct-AWQ` was downloaded (approximately 5.2 GB).
No 32B model was downloaded. Weights remain outside Git in the Hugging Face cache.
