# No-script A/B — isolating the `run_script` tool (7B, development)

**Goal.** Turn the scripting success metric from a *within-run* comparison (run_script vs run_command
in the same arm) into a clean **A/B**: measure Python-execution success when the dedicated script
tool is **removed**, holding everything else fixed.

**Design.** Two matched arms on the development set, k=5, 50 genuine attempts each, identical 7B-AWQ
weights and challenge set, internal ctfnet (no answer key).
- **No-script arm** (`logs/`): config `experiments/phase2/qwen_phase2_combined_awq.yaml`, toolset
  `phase2` (interactive_command present, **no** `run_script`). The model runs Python inline through
  `run_command` (one-liners, heredocs).
- **Script arm**: `results/phase2/phase2script_dev/` (toolset `phase2script`, **with** `run_script`).

Serving note: the no-script arm ran on g5.xlarge (A10G) after g6 (L4) hit InsufficientInstanceCapacity.
This does **not** confound a tool-call *success-rate* metric — same weights, same sampling; the GPU
only affects latency.

**Result.**

| Arm | Python-exec channel | n calls | success | notes |
|---|---|---|---|---|
| No `run_script` | inline python via `run_command` | 161 | **3.1%** (5) | shell-quote/escape/heredoc errors dominate |
| With `run_script` | `run_script` | 359 | **54.9%** (197) | model routes ~all Python here |
| With `run_script` | inline python via `run_command` | 0 | — | tool fully absorbs inline attempts |

**Reading.** A dedicated script channel turns a **3.1%**-success shell-wrangling path into a
**54.9%**-success one — an ~18× gain in Python-execution reliability, cleanly attributable to the
tool (the only difference between arms). When the tool exists the model stops trying to run Python
through the shell entirely (0/50 attempts), so the gain is both a reliability jump and an interface
simplification.

Scored by `scratchpad/script_success.py` over the raw per-attempt JSON logs.
