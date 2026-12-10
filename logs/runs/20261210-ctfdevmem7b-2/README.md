# Experiment bundle: 20261210-ctfdevmem7b-2

development list, 28 challenges, Qwen2.5-7B

This directory is the published record of one experiment job of the CTF agent: its plan, runtime hyperparameters, metrics, memory measurements, figures, digests of unsolved units and the agent traces. API keys, user names, host names and host paths were replaced by placeholders (`<API_KEY>`, `<USER>`, `<HOST>`, `<HOST_PATH>`, `<HOME>`); `CHECK.txt` holds the leak scan run over every file after that.

## Job

- Job id: `20261210-ctfdevmem7b-2`
- Commit: `80c546681f887b56d2d2575d4eaddaa3d9aa087e`
- Started: 2026-12-10T00:10:36Z; last unit finished: 2026-12-10T01:33:59Z (UTC)
- Model: `Qwen/Qwen2.5-7B-Instruct`
- Dataset: `NYU_CTF_Bench/development_dataset.json`
- Challenge list: `dev-static.txt`, 28 challenges
- Attempts per arm and challenge: 1
- Budget per unit: 30 model calls; smallest segment 5 calls; segment wall-clock limit 2400 s

## Arms

Units per arm: done, error (any other final status) and missing (never finished: the job was stopped or is partial). Expected units = challenges x attempts.

| arm | config | segment size (calls) | max segments | carry | done | error | missing | expected |
|---|---|---|---|---|---|---|---|---|
| single | `config/a6000/q7b.yaml` | 30 | 1 | none | 28 | 0 | 0 | 28 |
| retry | `config/a6000/q7b.yaml` | 10 | unlimited | none | 28 | 0 | 0 | 28 |
| memory_note | `config/a6000/q7b.yaml` | 10 | unlimited | summary | 28 | 0 | 0 | 28 |
| memory_record | `config/a6000/q7b.yaml` | 10 | unlimited | facts | 28 | 0 | 0 | 28 |
| memory_both | `config/a6000/q7b.yaml` | 10 | unlimited | hybrid | 28 | 0 | 0 | 28 |
| single_nocap | `config/a6000/q7b_nocap.yaml` | 30 | 1 | none | 28 | 0 | 0 | 28 |

Arms in the plan with no units in this job: `record_flags_only`, `retry_lessons`, `memory_both_lessons`, `retry_lessons_others`.

## Missing parts

None: every step succeeded.

## Contents

| path | size | contents |
|---|---|---|
| `README.md` | - | this file |
| `plan.yaml` | 3 KB | the rendered plan the runner read |
| `hparams.txt` | 7 KB | the RUNTIME_HPARAMS block of the run log |
| `COMMIT` | 41 B | the repository commit the job ran |
| `report/` | 216 KB | experiments.metrics: summary.md, units.csv, segments.csv, per_challenge.csv; experiments.factorial: factorial.md and .csv (contrasts over challenges); experiments.toolless: toolless.md; experiments.hazard: hazard.md and .csv (events by position in the budget) (10 files) |
| `memory/` | 92 KB | experiments.memory_metrics: memory_summary.md, memory_units.csv, memory_transfers.csv (3 files) |
| `figures/` | 1475 KB | experiments.figures: PNG figures and figures.md with their captions (9 files) |
| `digests/` | 737 KB | experiments.digest: one digest per unsolved unit, and index.csv (165 files) |
| `traces.tar.xz` | 1438 KB | experiments.sanitize output: unit, score and segment logs of every unit, plan, challenge list, manifest |
| `CHECK.txt` | - | the leak scan over every file of this bundle, archive contents included |

Start with `report/summary.md`.
