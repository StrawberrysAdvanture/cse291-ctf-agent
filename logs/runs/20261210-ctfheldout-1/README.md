# Experiment bundle: 20261210-ctfheldout-1-r4

held-out list, 59 challenges, Qwen2.5-7B, first 4 replicates

This directory is the published record of one experiment job of the CTF agent: its plan, runtime hyperparameters, metrics, memory measurements, figures, digests of unsolved units and the agent traces. API keys, user names, host names and host paths were replaced by placeholders (`<API_KEY>`, `<USER>`, `<HOST>`, `<HOST_PATH>`, `<HOME>`); `CHECK.txt` holds the leak scan run over every file after that.

## Job

- Job id: `20261210-ctfheldout-1-r4`
- Commit: `a6f46d8e064c257f6c15cb75644133da8c06a178`
- Started: 2026-12-10T00:54:18Z; last unit finished: unknown (UTC)
- Model: `Qwen/Qwen2.5-7B-Instruct`
- Dataset: `NYU_CTF_Bench/test_dataset.json`
- Challenge list: `heldout-static.txt`, 59 challenges
- Attempts per arm and challenge: 4
- Budget per unit: 30 model calls; smallest segment 5 calls; segment wall-clock limit 2400 s

## Arms

Units per arm: done, error (any other final status) and missing (never finished: the job was stopped or is partial). Expected units = challenges x attempts.

| arm | config | segment size (calls) | max segments | carry | done | error | missing | expected |
|---|---|---|---|---|---|---|---|---|
| single | `config/a6000/q7b.yaml` | 30 | 1 | none | 236 | 0 | 0 | 236 |
| retry | `config/a6000/q7b.yaml` | 10 | unlimited | none | 236 | 0 | 0 | 236 |
| memory_note | `config/a6000/q7b.yaml` | 10 | unlimited | summary | 236 | 0 | 0 | 236 |
| memory_record | `config/a6000/q7b.yaml` | 10 | unlimited | facts | 236 | 0 | 0 | 236 |
| memory_both | `config/a6000/q7b.yaml` | 10 | unlimited | hybrid | 236 | 0 | 0 | 236 |
| retry_lessons | `config/a6000/q7b_lessons.yaml` | 10 | unlimited | none | 236 | 0 | 0 | 236 |
| retry_lessons_others | `config/a6000/q7b_lessons_others.yaml` | 10 | unlimited | none | 236 | 0 | 0 | 236 |
| retry_cases_others | `config/a6000/q7b_cases_others.yaml` | 10 | unlimited | none | 236 | 0 | 0 | 236 |
| memory_both_lessons_others | `config/a6000/q7b_lessons_others.yaml` | 10 | unlimited | hybrid | 236 | 0 | 0 | 236 |

Arms in the plan with no units in this job: `record_flags_only`, `memory_both_lessons`.

## Missing parts

None: every step succeeded.

## Contents

| path | size | contents |
|---|---|---|
| `README.md` | - | this file |
| `plan.yaml` | 4 KB | the rendered plan the runner read |
| `hparams.txt` | 10 KB | the RUNTIME_HPARAMS block of the run log |
| `COMMIT` | 41 B | the repository commit the job ran |
| `report/` | 2331 KB | experiments.metrics: summary.md, units.csv, segments.csv, per_challenge.csv; experiments.factorial: factorial.md and .csv (contrasts over challenges); experiments.toolless: toolless.md; experiments.hazard: hazard.md and .csv (events by position in the budget) (10 files) |
| `memory/` | 1230 KB | experiments.memory_metrics: memory_summary.md, memory_units.csv, memory_transfers.csv (3 files) |
| `figures/` | 3529 KB | experiments.figures: PNG figures and figures.md with their captions (9 files) |
| `digests/` | 9859 KB | experiments.digest: one digest per unsolved unit, and index.csv (2054 files) |
| `traces.tar.xz` | 10533 KB | experiments.sanitize output: unit, score and segment logs of every unit, plan, challenge list, manifest |
| `CHECK.txt` | - | the leak scan over every file of this bundle, archive contents included |

Start with `report/summary.md`.
