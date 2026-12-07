# Phase 2 — improving solves

Three opt-in levers over the frozen Phase 1 baseline, each gated by a `parameter.*` flag so the
baseline is byte-for-byte reproducible (see `../../report/phase1` and `../phase1/qwen_phase1.yaml`):

1. **Lever 1 — parsing fix** (`lenient_tool_parsing`): accept Qwen's bare `<invoke>` replies and stop
   generation on `</invoke>` (one tool call per reply). Recovers the ~57% dead rounds caused by the
   missing `<function_calls>` wrapper. Code: `llm_ctf/toolcall_repair.py`, `llm_ctf/backends/*`.
2. **Lever 2 — working memory** (`memory:`): structural repeat suppression (serve the cached result
   for an identical call, never re-run it) + a pinned facts block + condensed history. Code:
   `llm_ctf/memory.py`, hooks in `llm_ctf/conversation.py` and `llm_ctf/backends/vllm_backend.py`.
3. **Lever 3 — interactive tool** (`toolset: phase2`): adds `interactive_command` for programs/`nc`
   sessions that block on stdin (the 60 Phase 1 command timeouts). Code: `llm_ctf/tools/tools.py`,
   `llm_ctf/interactive_io.py`.

## Offline tests (no GPU)

    python tests/test_phase2_parsing.py
    python tests/test_phase2_memory.py
    python tests/test_phase2_interactive.py

## Ablation ladder (dev-first)

Serve the model with `scripts/start-vllm.sh`, then run each rung and score it. Baseline reuses the
frozen Phase 1 config; A/B/C are in this directory.

    # rung 0 — baseline (frozen Phase 1)
    python experiments/phase1/run_batch.py --set development --attempts 3 \
        --config experiments/phase1/qwen_phase1.yaml --logroot logs/phase2_dev/baseline
    # rung A — + parsing fix
    python experiments/phase1/run_batch.py --set development --attempts 3 \
        --config experiments/phase2/qwen_phase2_A_parsing.yaml --logroot logs/phase2_dev/A_parsing
    # rung B — + working memory
    python experiments/phase1/run_batch.py --set development --attempts 3 \
        --config experiments/phase2/qwen_phase2_B_memory.yaml --logroot logs/phase2_dev/B_memory
    # rung C — + interactive tool (full)
    python experiments/phase1/run_batch.py --set development --attempts 3 \
        --config experiments/phase2/qwen_phase2.yaml --logroot logs/phase2_dev/C_full

    # score each rung (writes attempts.csv / by_set.csv / by_category.csv)
    python analysis/metrics.py logs/phase2_dev/C_full <dataset_dir> -o results/phase2/dev_C_full

Then the best config is confirmed once on held-out:

    python experiments/phase1/run_batch.py --set heldout --attempts 3 \
        --config experiments/phase2/qwen_phase2.yaml --logroot logs/phase2_heldout/C_full

Primary metric: solve rate. Secondary: `effective_tool_calls`, `repeat_rate`, `context_length`
finish count, and `command_timeouts` (new columns in `analysis/metrics.py`).

GPU cost: g6.xlarge, refresh AWS creds first, **stop the instance when done**; $20/day · $200 total.
