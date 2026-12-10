# Tool-call format and python_run, 20 held-out challenges, 30 rounds, 32768-token window

2026-12-10 06:40–07:54 UTC. Branch `jacky-toolcall-python-run` (uncommitted working tree). Challenges: the
20 `heldout` ids of `origin/phase1-phase2:experiments/phase1/challenges.yaml` (test split). Model server:
Qwen2.5-7B-Instruct-AWQ, revision b250375, vLLM 0.7.3, `--max-model-len 32768 --seed 0` (the phase1-phase2
window; Jacky's dev runs used 8000). One attempt per arm, temperature 0.6, 30 rounds (the configs' budget;
phase1-phase2 used 20 rounds and 3 attempts, so solve counts are not comparable with that branch).

Arms (`run.sh`): `control` = `config/qwen_memory_facts_guidance.yaml`; `callfmt` = + `memory.call_format: xml`
and `parameter.text_tool_calls`; `pyrun` = + `parameter.python_run`; `all` = all three. Arms of one challenge
ran one after another in rotated order, 4 challenges at a time. `2023f-web-shreeramquest` failed at
`docker compose up` in all four arms during the parallel pass (no model call) and was rerun alone; those four
logs replace the failed ones. 84 runs exit 0.

Files: `compare.md` (table below and per-challenge rows, from `compare.py`, which uses the counters of
`scripts/run_report.py`), `report-<arm>.md` (full `run_report.py` output per arm), `logs/<arm>/`, `stdout/`.

Headline (see `compare.md` for every row):

| Metric | control | callfmt | pyrun | all |
|---|---|---|---|---|
| Solved | 0/20 | 0/20 | 0/20 | 0/20 |
| Replies with no tool call | 125 (20.2%) | 8 (1.3%) | 132 (21.5%) | 2 (0.3%) |
| Registered calls | 495 | 612 | 482 | 618 |
| Productive calls | 223 (45.1%) | 287 (46.9%) | 208 (43.2%) | 309 (50.0%) |
| Productive calls per model reply | 0.360 | 0.463 | 0.339 | 0.498 |
| Ran, non-zero exit | 156 (31.5%) | 191 (31.2%) | 156 (32.4%) | 140 (22.7%) |
| Repeated calls | 178 (36.0%) | 307 (50.2%) | 206 (42.7%) | 267 (43.2%) |
| Challenges with a loop | 17 | 19 | 15 | 17 |
| Python executions that were productive | 7/81 (8.6%) | 6/98 (6.1%) | 31/77 (40.3%) | 45/94 (47.9%) |
| Python failures that were syntax/quoting errors | 59 | 86 | 1 | 1 |

One attempt per challenge per arm: differences of a few points between arms are within run-to-run variation.

Host note (added after the run): Ghidra is not installed on this machine, so every `decompile_function` /
`disassemble_function` call failed with a file-not-found error; these are the "file or tool unavailable"
rejections (most of the rejected calls in every arm) and are an environment gap, not agent behaviour.
Conversation logs and stdout are in `logs.tgz` (the raw files are 937 MB, one log alone 917 MB).
