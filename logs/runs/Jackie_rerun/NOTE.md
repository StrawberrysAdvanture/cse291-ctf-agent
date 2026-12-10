# Jackie_rerun: M3 memory vs M3 + guidance, Phase 1 development set, 32768-token window

2026-12-10 09:19–10:02 UTC. Rerun of `../20261209-143638-guidance-vs-m3-phase1dev/` with its `run.sh`,
`challenges.txt` and both configs unchanged (`control.yaml`, `guidance.yaml` are identical to that run's copies).
The one change is the model server: `--max-model-len 32768` (the window used on `origin/phase1-phase2`)
in place of 8000. Same model revision (b250375), vLLM 0.7.3, `--seed 0`, 30 rounds, one attempt per arm, arms
alternating per challenge, run one at a time. 20/20 runs exit 0. Code: branch `jacky-toolcall-python-run`
working tree with its new options off (default prompts byte-identical to `origin/jacky`).

`compare.md` (from `compare.py`) puts both arms next to the 8000-token runs; `report-*.md` is the full
`scripts/run_report.py` output per arm.

Not the same as the original host: Ghidra is not installed here, so `decompile_function` /
`disassemble_function` return an "unavailable" error (28 calls) where the original runs returned
"function not found" or real output.

Conversation logs and stdout are in `logs.tgz`.
