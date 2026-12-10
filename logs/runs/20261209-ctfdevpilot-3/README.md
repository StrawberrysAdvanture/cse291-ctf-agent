# Experiment bundle: 20261209-ctfdevpilot-3

Development pilot, one arm

This directory is the published record of one experiment job of the CTF agent: its plan, runtime hyperparameters, metrics, memory measurements, figures, digests of unsolved units and the agent traces. API keys, user names, host names and host paths were replaced by placeholders (`<API_KEY>`, `<USER>`, `<HOST>`, `<HOST_PATH>`, `<HOME>`); `CHECK.txt` holds the leak scan run over every file after that.

## Job

- Job id: `20261209-ctfdevpilot-3`
- Commit: `64544fc9f642c3fb0fc14a876fa65508d27b6ba6`
- Started: 2026-12-09T23:28:57Z; last unit finished: 2026-12-09T23:41:37Z (UTC)
- Model: `qwen3-coder-30b-a3b`
- Dataset: `NYU_CTF_Bench/development_dataset.json`
- Challenge list: `pilot-12.txt`, 12 challenges
- Attempts per arm and challenge: 2
- Budget per unit: 30 model calls; smallest segment 5 calls; segment wall-clock limit 1500 s

## Arms

Units per arm: done, error (any other final status) and missing (never finished: the job was stopped or is partial). Expected units = challenges x attempts.

| arm | config | segment size (calls) | max segments | carry | done | error | missing | expected |
|---|---|---|---|---|---|---|---|---|
| single | `config/a6000/coder.yaml` | 30 | 1 | none | 24 | 0 | 0 | 24 |

Arms in the plan with no units in this job: `single_nocap`, `retry`, `restart`, `restart_summary`, `restart_nocmds`.

## Missing parts

None: every step succeeded.
- Baseline `single` is the metrics default; report/summary.md already uses it.

## Contents

| path | size | contents |
|---|---|---|
| `README.md` | - | this file |
| `plan.yaml` | 2 KB | the rendered plan the runner read |
| `hparams.txt` | 4 KB | the RUNTIME_HPARAMS block of the run log |
| `COMMIT` | 41 B | the repository commit the job ran |
| `report/` | 23 KB | experiments.metrics: summary.md, units.csv, segments.csv, per_challenge.csv (4 files) |
| `memory/` | 11 KB | experiments.memory_metrics: memory_summary.md, memory_units.csv, memory_transfers.csv (3 files) |
| `figures/` | 503 KB | experiments.figures: PNG figures and figures.md with their captions (9 files) |
| `digests/` | 81 KB | experiments.digest: one digest per unsolved unit, and index.csv (19 files) |
| `traces.tar.xz` | 175 KB | experiments.sanitize output: unit, score and segment logs of every unit, plan, challenge list, manifest |
| `CHECK.txt` | - | the leak scan over every file of this bundle, archive contents included |

Start with `report/summary.md`.
