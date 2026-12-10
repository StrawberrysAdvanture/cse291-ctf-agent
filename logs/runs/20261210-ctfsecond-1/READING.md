# Reading of this bundle

This directory is the record of the second held-out comparison, job `20261210-ctfsecond-1`, as the view of its first 3 whole replicates (`REPLICATES` holds 3; `README.md` names the view `20261210-ctfsecond-1-r3`). File names are relative to this directory. The full report is `logs/phase2-second-comparison.md`.

The comparison is a follow-up. Its design was fixed before any of its units ran, but after results of the first held-out job (`logs/runs/20261210-ctfheldout-1/`) had been read, and its two pool arms get, as memory, records built from that job's held-out attempts. Read every number below as a result of that follow-up.

## What ran

- Model Qwen/Qwen2.5-7B-Instruct, 59 file-only held-out challenges, 3 attempts per arm and challenge, 30 model calls per unit, smallest segment 5 calls, segment wall limit 2,400 s (README.md, plan.yaml).
- Started 2026-12-10T10:11:47Z with 40 units at a time (hparams.txt). `README.md` gives the time of the last finished unit as unknown, because the view of whole replicates has no manifest. The pipeline stopped the runner at 2026-12-10T14:34:49Z, because a fourth replicate could not be whole by the stop time of 15:30Z (the stop record of the pipeline, which is neither in this bundle nor in the repository); units of that fourth replicate are not in this bundle.
- Seven arms (README.md, plan.yaml): `retry` (cold retries, segments of 10 calls); `retry_pool` and `retry_pool_history` (cold retries whose every segment opens with a record pooled by code from the first job's attempts on the same challenge, the second also listing the forms that failed and the rejected flags; the records are in `memory/pool/` of the repository); `retry_skills` (notes mined by code from development attempts, `memory/skills/dev_all_models/`); `retry_team_notes` (the teammates' mistake notes, `memory/notes/team/`); `single_team_harness` and `single_team_memory` (one conversation of 30 calls in the teammates' tool-call format, without and with their in-conversation memory).
- Every arm: 177 units done, 0 error, 0 missing (README.md). `README.md` lists no missing part. `CHECK.txt` ends `RESULT: clean`, and its line on true flags says 0 bundle files outside the archive hold one.

## Solves

| Arm | Solved / done units | Solve rate [95% Wilson] | Challenges solved at least once |
|---|---|---|---|
| retry | 6 / 177 | 3.4% [1.6, 7.2] | 2 |
| retry_pool | 11 / 177 | 6.2% [3.5, 10.8] | 4 |
| retry_pool_history | 12 / 177 | 6.8% [3.9, 11.5] | 4 |
| retry_skills | 6 / 177 | 3.4% [1.6, 7.2] | 2 |
| retry_team_notes | 6 / 177 | 3.4% [1.6, 7.2] | 2 |
| single_team_harness | 5 / 177 | 2.8% [1.2, 6.4] | 3 |
| single_team_memory | 4 / 177 | 2.3% [0.9, 5.7] | 2 |

Source: report/summary.md. The scorer found 0 unsupported solves and 0 solves with the flag seen only in encoded form in every arm, so all solves are supported (report/summary.md).

All 50 solved units are on 4 challenges (report/per_challenge.csv; figures/figures.md counts 50 solved and 1,189 unsolved units): 2023q-rev-baby_s_first (3, 3, 3, 3, 3, 2, 3 in the order of the table), 2023q-rev-baby_s_third (3, 2, 3, 3, 3, 2, 1), 2023q-rev-rebug_1 (0, 3, 3, 0, 0, 1, 0) and 2021q-for-lazy_leaks (0, 3, 3, 0, 0, 0, 0). These are the 4 challenges that some unit of the first job had solved; on the other 55, listed in `memory/pool/heldout_first_run/unsolved-before.txt` of the repository, every arm solved 0 units (report/process.unsolved-before.md, outcome `solved`).

## Contrasts named before the run

report/factorial.md: mean over 59 challenges of the difference in solve fraction, 95% bootstrap interval over challenges, challenges higher / lower, sign test.

| Contrast | Solved, points | Higher / lower | p |
|---|---|---|---|
| retry_pool - retry | +2.8 [-1.1, +8.5] | 2 / 1 | 1.000 |
| retry_pool_history - retry | +3.4 [+0.0, +8.5] | 2 / 0 | 0.500 |
| retry_skills - retry | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_team_notes - retry | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_pool_history - retry_pool | +0.6 [+0.0, +1.7] | 1 / 0 | 1.000 |
| single_team_memory - single_team_harness | -0.6 [-2.3, +1.1] | 1 / 2 | 1.000 |

Every interval includes zero: no contrast can be told apart from zero. The same holds for the flag appearing in tool output (report/factorial.md, outcome `surfaced`). Calls used is not one of the outcomes named before the run; on it, retry_pool - retry is -1.01 calls [-2.29, -0.08] and single_team_memory - single_team_harness +1.42 [+0.63, +2.20] (report/factorial.md).

report/summary.vs-retry.md pairs every arm with retry, the two team arms too. The rows of the team arms are descriptive only: those arms differ from retry in tool-call format, backend and segmenting. The contrasts of the design are the six above.

## How the calls were spent

report/process.md gives eight outcomes per arm and the same six contrasts. The intervals that exclude zero:

- retry_team_notes - retry: failed tool calls -17.33 per 100 tool calls [-21.02, -13.70], 'No such file' results -5.82 [-9.68, -2.90], calls to tools that do not exist +0.46 [+0.08, +0.91], repeats -7.94 [-11.47, -4.66].
- retry_skills - retry: calls to tools that do not exist +8.05 [+5.85, +10.31], repeats -7.23 [-10.91, -3.64].
- retry_pool_history - retry: calls to tools that do not exist +6.16 [+4.18, +8.32]; retry_pool_history - retry_pool on the same outcome +5.02 [+3.12, +7.00].
- retry_pool - retry: 'No such file' results -3.71 [-8.11, -0.36], calls to tools that do not exist +1.14 [+0.55, +1.93].
- Both pool arms against retry: fewer distinct actions per unit (-3.23 [-4.52, -1.92] and -3.79 [-5.23, -2.41]) and more model calls after the last new distinct action (+5.18 [+0.40, +9.85] and +7.93 [+3.38, +12.84] per 100 model calls).
- All four retry-based memory arms against retry: more replies without a tool call (+4.66 [+0.53, +8.74] to +8.07 [+3.98, +12.37] per 100 model calls).
- single_team_memory - single_team_harness: repeats -17.61 [-21.81, -13.24], late calls -39.35 [-43.65, -34.92], replies without a tool call +17.62 [+15.52, +19.60], distinct actions +2.08 [+0.81, +3.24].

Replies without a tool call per arm, in report/toolless.md: from 140 of 4,962 replies (2.8%, single_team_harness) to 1,688 of 5,046 (33.5%, retry_pool_history), with retry at 1,309 of 5,220 (25.1%).

In the two team arms the teammates' harness refuses some repeated calls (status `skipped_repeat`: 46.22 and 17.04 per 100 tool calls in single_team_harness and single_team_memory), and those calls still count as repeats (61.8 and 43.1) (report/summary.md).

Mean prompt tokens per unit range from 75,229 (single_team_memory) to 255,632 (single_team_harness), with retry at 104,257; 31 segments of single_team_harness ended at the context limit (report/summary.md).

## The imitation measure (report/imitation.md, report/imitation.csv)

These two files were made by `experiments/imitation.py` after the bundle was published and were added to this directory after the bundle's own leak scan; `CHECK.txt` does not cover them. The flag and host-detail checks run before the commit cover them. The measure was fixed before any unit of this job ran and after three replicates of the first job had been read; it measures how the memory text was used and is not one of the outcomes named before the run (logs/phase2-second-comparison.md, section 3). It counts, per 100 calls, how often an arm ran the calls printed in a pooled record, against retry measured on the same record.

- Every done unit of the pool arms got the record the tool read: 177 of 177 for each arm, by the sha256 the runner logged (report/imitation.md).
- retry_pool - retry, calls of the plain record's returned list: +5.13 per 100 calls [+1.36, +8.97], 38 / 21 challenges, p 0.036; retry's own share is 18.2 per 100 calls (713 of 3,910).
- retry_pool_history - retry, calls of the history record's returned list: -0.88 [-5.19, +3.74], which cannot be told apart from zero; forms of its failed list: -4.28 [-8.23, -0.65], 22 / 34, p 0.141; retry's shares 18.2 and 17.0.
- retry_pool_history - retry_pool, forms of the failed list: +1.10 [-2.15, +4.39], which cannot be told apart from zero.
- Segments that open with a call of the plain record's returned list: retry_pool - retry +9.82 per 100 segments [+0.52, +19.27]; retry_pool_history - retry -12.62 [-22.87, -2.33]; retry's share 43.8 (230 of 525).

The counts show which calls were run, not why.

## Cells that are not measurements

- memory/memory_summary.md measures only text carried at restarts. It does not see the pooled text the two pool arms get in every segment, the notes of retry_skills and retry_team_notes, or the in-conversation memory of single_team_memory; its cells "nothing", "0 / 0" and "- (0)" for those arms mean that the tool does not measure them.
- The team arms' backend logs a list of prompt tokens per call and nothing else per call. For those two arms, the completion-token cells ("-"), the per-call prompt-token rows ("-") and the failed-model-call count (0) of report/summary.md, the count of replies cut at the token limit in the digests and report/toolless.md, the `pt=None` of the digests, the completion-token panel of figures/cost.png and the team panels of figures/context_growth.png ("no segment logs") are not measurements. Their prompt tokens per unit, largest prompt, tool-call and status rows and replies without a tool call are.
- report/summary.md ends its paired section with a line saying that the baseline `single` has no data; this job has no `single` arm, and the paired comparison is in report/summary.vs-retry.md.
- report/hazard.md has rows for arms of the first job's plan that this job does not have ("No finished units", "No row"); they carry no data.

## Where to look next

- report/summary.md: every per-arm metric; report/per_challenge.csv and report/units.csv: per challenge and per unit.
- report/hazard.md: solves by position in the budget (retry_pool solved 10 of its 11 units in the first segment).
- figures/figures.md: the captions of the eight figures.
- digests/: the published bundle has one digest per unsolved unit (1,189, as README.md says); this repository copy holds the 397 digests of the first replicate (attempt a0) and digests/index.csv with all 1,189 rows. Every other file of this directory, except REPLICATES, READING.md and the two imitation files, has the same sha256 as the published bundle on the GPU box.
- traces.tar.xz: the sanitized unit and segment logs of every unit.
