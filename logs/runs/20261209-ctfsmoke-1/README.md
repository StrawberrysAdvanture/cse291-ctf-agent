# Experiment bundle: 20261209-ctfsmoke-1

Smoke test

This directory is the published record of one experiment job of the CTF agent: its plan, runtime hyperparameters, metrics, memory measurements, figures, digests of unsolved units and the agent traces. API keys, user names, host names and host paths were replaced by placeholders (`<API_KEY>`, `<USER>`, `<HOST>`, `<HOST_PATH>`, `<HOME>`); `CHECK.txt` holds the leak scan run over every file after that.

## Job

- Job id: `20261209-ctfsmoke-1`
- Commit: `cc1e3653635a70a67e2425ac598d610f0a214780`
- Started: 2026-12-09T22:46:47Z; last unit finished: 2026-12-09T22:56:00Z (UTC)
- Model: `qwen3.5-9b`
- Dataset: `NYU_CTF_Bench/development_dataset.json`
- Challenge list: `pilot-12.txt`, 12 challenges
- Attempts per arm and challenge: 1
- Budget per unit: 24 model calls; smallest segment 5 calls; segment wall-clock limit 900 s

## Arms

Units per arm: done, error (any other final status) and missing (never finished: the job was stopped or is partial). Expected units = challenges x attempts.

| arm | config | segment size (calls) | max segments | carry | done | error | missing | expected |
|---|---|---|---|---|---|---|---|---|
| single | `config/a6000/base.yaml` | 24 | 1 | none | 8 | 0 | 4 | 12 |
| restart2 | `config/a6000/base.yaml` | 12 | unlimited | facts | 2 | 0 | 10 | 12 |

## Missing parts

None: every step succeeded.

## Contents

| path | size | contents |
|---|---|---|
| `README.md` | - | this file |
| `plan.yaml` | 1 KB | the rendered plan the runner read |
| `hparams.txt` | 2 KB | the RUNTIME_HPARAMS block of the run log |
| `COMMIT` | 41 B | the repository commit the job ran |
| `report/` | 17 KB | experiments.metrics: summary.md, units.csv, segments.csv, per_challenge.csv (5 files) |
| `memory/` | 11 KB | experiments.memory_metrics: memory_summary.md, memory_units.csv, memory_transfers.csv (3 files) |
| `figures/` | 602 KB | experiments.figures: PNG figures and figures.md with their captions (9 files) |
| `digests/` | 32 KB | experiments.digest: one digest per unsolved unit, and index.csv (9 files) |
| `traces.tar.xz` | 181 KB | experiments.sanitize output: unit, score and segment logs of every unit, plan, challenge list, manifest |
| `CHECK.txt` | - | the leak scan over every file of this bundle, archive contents included |

Start with `report/summary.md`.
