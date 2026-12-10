# Phase 2 — Guidance levers (error-hints + guardrails), 7B dev run

**Model:** Qwen2.5-7B-Instruct-AWQ (the graded model). **Set:** development (10 challenges).
**Config:** `experiments/phase2/qwen_phase2_guidance_awq.yaml` — byte-for-byte the `combined_awq`
stack plus `error_hints: true` and `guardrails: true` (our fresh re-implementation of the two
borrowed teammate levers). **Control:** `results/phase2/combo_dev` (same stack, both flags off).

## Headline

| | genuine attempts | solves | solve rate | challenges solved ≥1 |
|---|---|---|---|---|
| **Control** (combined_awq) | 50 (10×5) | 4 | 8.0% | 2/10 |
| **+guidance** (hints+guardrails) | 38 | 6 | **15.8%** | 2/10 |

**Same two challenges, no new unlock.** Both runs solve only `2013q-msc-networking_1` and
`2016q-for-kill`. Guidance did not reach any challenge the control couldn't.

What changed is **per-attempt reliability on the already-solvable challenges**:

| challenge | control | +guidance |
|---|---|---|
| 2013q-msc-networking_1 | 2/5 (40%) | 3/4 (75%) |
| 2016q-for-kill | 2/5 (40%) | 3/4 (75%) |

## Guidance activity (mechanism was live)

- **blocked = 34** — guardrails rejected 34 placeholder-flag submissions / install-after-failure
  attempts before they ran.
- **hints_given = 173** — one-line fix hints attached to failing tool results.
- **install_failures = 0** — no apt/pip churn survived into the transcripts.

So the levers were doing real work, not inert.

## Reading

The gain is a **conversion gain, not a capability gain**: the hints + guardrails stop the model
from burning attempts on placeholder flags, bad installs and known-wrong commands, so it converts
the *solvable* challenges more often (40–50% → 75%). It does not help on the 8 challenges that are
beyond the 7B's reach — those stay 0.

This is exactly the pattern the capability-ceiling result predicts: resource levers cut wasted work
and raise process quality, but the held-out/unsolved set is capability-bound and does not move at
fixed model size. Overall "solve rate" rose only because the denominator concentrated on attempts
of the two reachable challenges.

### Caveats
- **Small k** (4–5 attempts/challenge). 2/5 vs 3/4 is directionally positive on *both* challenges
  but is within binomial noise at this k; treat the reliability gain as suggestive, not proven.
- Guidance metrics come from the per-run `metrics` dict; control metrics from `attempts.csv`
  (post-hoc `analysis/metrics.py`). The two pipelines define some counters slightly differently
  (e.g. `rounds_without_tool_calls` vs `rounds_without_tool_call`, `tool_errors` vs
  `invalid_commands`), so cross-pipeline process-metric deltas are not reliable — only the solve
  comparison is apples-to-apples.
- 38 genuine (not 50): the driver's final error-prune dropped truncated/error finishes; the solve
  rate is over genuine attempts.

## Verdict for next step

Guidance helps reliability but not reach. The open question the capability-ceiling story leaves is
whether the **context budgeting** that carried the 14B solves does anything measurable at 7B — that
is what the budget sweep tests next.
