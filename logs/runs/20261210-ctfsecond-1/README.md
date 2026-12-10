# Experiment bundle: 20261210-ctfsecond-1-r3

held-out list, 59 challenges, Qwen2.5-7B, second comparison, first 3 replicates

This directory is the published record of one experiment job of the CTF agent: its plan, runtime hyperparameters, metrics, memory measurements, figures, digests of unsolved units and the agent traces. API keys, user names, host names and host paths were replaced by placeholders (`<API_KEY>`, `<USER>`, `<HOST>`, `<HOST_PATH>`, `<HOME>`); `CHECK.txt` holds the leak scan run over every file after that.

## Job

- Job id: `20261210-ctfsecond-1-r3`
- Commit: `73f8d2ddbeaa9b3f86a833f70983f3846fc406bc`
- Started: 2026-12-10T10:11:47Z; last unit finished: unknown (UTC)
- Model: `Qwen/Qwen2.5-7B-Instruct`
- Dataset: `NYU_CTF_Bench/test_dataset.json`
- Challenge list: `heldout-static.txt`, 59 challenges
- Attempts per arm and challenge: 3
- Budget per unit: 30 model calls; smallest segment 5 calls; segment wall-clock limit 2400 s

## Arms

Units per arm: done, error (any other final status) and missing (never finished: the job was stopped or is partial). Expected units = challenges x attempts.

| arm | config | segment size (calls) | max segments | carry | done | error | missing | expected |
|---|---|---|---|---|---|---|---|---|
| retry | `config/a6000/q7b.yaml` | 10 | unlimited | none | 177 | 0 | 0 | 177 |
| retry_pool | `config/a6000/q7b.yaml` | 10 | unlimited | pool | 177 | 0 | 0 | 177 |
| retry_pool_history | `config/a6000/q7b.yaml` | 10 | unlimited | pool | 177 | 0 | 0 | 177 |
| retry_skills | `config/a6000/q7b_skills.yaml` | 10 | unlimited | none | 177 | 0 | 0 | 177 |
| retry_team_notes | `config/a6000/q7b_team_notes.yaml` | 10 | unlimited | none | 177 | 0 | 0 | 177 |
| single_team_harness | `config/a6000/q7b_team_harness.yaml` | 30 | 1 | none | 177 | 0 | 0 | 177 |
| single_team_memory | `config/a6000/q7b_team_memory.yaml` | 30 | 1 | none | 177 | 0 | 0 | 177 |

## Missing parts

None: every step succeeded.

## Contents

| path | size | contents |
|---|---|---|
| `README.md` | - | this file |
| `plan.yaml` | 4 KB | the rendered plan the runner read |
| `hparams.txt` | 11 KB | the RUNTIME_HPARAMS block of the run log |
| `COMMIT` | 41 B | the repository commit the job ran |
| `report/` | 1256 KB | experiments.metrics: summary.md, units.csv, segments.csv, per_challenge.csv; experiments.factorial: factorial.md and .csv (contrasts over challenges); experiments.toolless: toolless.md; experiments.hazard: hazard.md and .csv (events by position in the budget); experiments.process: process.md and .csv (how the calls were spent, compared over challenges) (14 files) |
| `memory/` | 493 KB | experiments.memory_metrics: memory_summary.md, memory_units.csv, memory_transfers.csv (3 files) |
| `figures/` | 2332 KB | experiments.figures: PNG figures and figures.md with their captions (9 files) |
| `digests/` | 5726 KB | experiments.digest: one digest per unsolved unit, and index.csv (1190 files) |
| `traces.tar.xz` | 6469 KB | experiments.sanitize output: unit, score and segment logs of every unit, plan, challenge list, manifest |
| `CHECK.txt` | - | the leak scan over every file of this bundle, archive contents included |

Start with `report/summary.md`.
