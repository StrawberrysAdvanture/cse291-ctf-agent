# Experiment report

Generated 2026-12-10 06:37:12 PST. Budget 30 model calls per unit; 3 attempts per (arm, challenge); 59 challenges. Verdicts are the independent scorer's (a check_flag call carrying the true flag). Error and missing units are excluded from rates.

## Per arm

| metric | retry | retry_pool | retry_pool_history | retry_skills | retry_team_notes | single_team_harness | single_team_memory |
|---|---|---|---|---|---|---|---|
| units expected | 177 | 177 | 177 | 177 | 177 | 177 | 177 |
| units done | 177 | 177 | 177 | 177 | 177 | 177 | 177 |
| units error (excluded) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units missing (excluded) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| solved units (scorer) | 6 | 11 | 12 | 6 | 6 | 5 | 4 |
| solve rate [95% Wilson] | 3.4% [1.6, 7.2] | 6.2% [3.5, 10.8] | 6.8% [3.9, 11.5] | 3.4% [1.6, 7.2] | 3.4% [1.6, 7.2] | 2.8% [1.2, 6.4] | 2.3% [0.9, 5.7] |
| units the loop called solved | 6 | 11 | 12 | 6 | 6 | 5 | 4 |
| segments where loop and scorer disagree | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| unsupported solves (possibly recalled, not found) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| solves with the flag seen only encoded (hex or base64) | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt leaks of the flag | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units touching answer/host paths | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| lenient-only solves | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| challenges with a done unit | 59 | 59 | 59 | 59 | 59 | 59 | 59 |
| challenges solved at least once | 2 | 4 | 4 | 2 | 2 | 3 | 2 |
| challenges solved in all 3 attempts | 2 | 3 | 4 | 2 | 2 | 0 | 1 |
| calls used per unit, mean | 29.5 | 28.5 | 28.5 | 29.2 | 29.2 | 28.0 | 29.5 |
| calls used per unit, median | 30 | 30 | 30 | 30 | 30 | 30 | 30 |
| calls to solve (solved units), mean | 15.0 | 5.6 | 8.0 | 5.7 | 5.3 | 7.0 | 5.8 |
| calls to solve (solved units), median | 14.0 | 4 | 4.0 | 4.0 | 5.0 | 7 | 5.5 |
| carry-builder calls per unit, mean | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| segments per unit, mean | 2.97 | 2.89 | 2.89 | 2.94 | 2.93 | 1.00 | 1.00 |
| crashed segments | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| prompt tokens per unit, mean | 104257 | 129308 | 127049 | 113601 | 104491 | 255632 | 75229 |
| prompt tokens per unit, median | 96981 | 127321 | 123381 | 107078 | 99781 | 225940 | 76282 |
| completion tokens per unit, mean | 6974 | 7707 | 6978 | 6271 | 6337 | - | - |
| completion tokens per unit, median | 5319 | 6133 | 5335 | 4579 | 4857 | - | - |
| wall s per unit, mean | 479.6 | 502.7 | 454.6 | 409.2 | 413.6 | 500.9 | 656.8 |
| wall s per unit, median | 377.3 | 404.3 | 330.3 | 305.9 | 322.2 | 362.7 | 643.3 |
| model s per unit, mean | 443.8 | 483.2 | 441.1 | 395.9 | 401.4 | 485.0 | 640.9 |
| tool s per unit, mean | 32.8 | 16.4 | 10.7 | 10.4 | 9.3 | 14.9 | 15.0 |
| tool calls per unit, mean | 22.8 | 19.5 | 19.6 | 19.6 | 20.8 | 30.4 | 23.4 |
| tool latency s, mean | 1.44 | 0.84 | 0.54 | 0.53 | 0.45 | 0.49 | 0.64 |
| tool latency s, median | 0.03 | 0.03 | 0.02 | 0.02 | 0.02 | 0.00 | 0.02 |
| tool latency s, p95 | 1.65 | 1.93 | 1.58 | 0.52 | 0.52 | 0.26 | 0.51 |
| tool latency s, max | 632.51 | 337.90 | 586.12 | 300.06 | 300.06 | 320.29 | 589.00 |
| status parse_error per 100 tool calls | 0.02 | 0.00 | 0.03 | 0.00 | 0.00 | 1.02 | 0.63 |
| status unknown_tool per 100 tool calls | 0.10 | 1.10 | 6.54 | 8.00 | 0.60 | 0.13 | 0.05 |
| status error per 100 tool calls | 10.02 | 9.79 | 8.41 | 5.46 | 6.36 | 2.12 | 7.13 |
| status timeout per 100 tool calls | 0.89 | 0.75 | 0.00 | 0.46 | 0.33 | 0.28 | 0.80 |
| status blocked per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| status skipped_repeat per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 46.22 | 17.04 |
| run_command nonzero exit per 100 tool calls | 31.34 | 30.14 | 27.84 | 26.92 | 18.83 | 46.69 | 44.97 |
| 'command not found' per 100 tool calls | 2.36 | 2.06 | 0.86 | 1.55 | 0.79 | 2.08 | 2.20 |
| 'No such file' per 100 tool calls | 11.06 | 7.64 | 9.57 | 7.97 | 5.51 | 9.13 | 12.69 |
| repeat tool calls, % of tool calls | 22.9 | 25.9 | 28.6 | 15.8 | 15.9 | 61.8 | 43.1 |
| identical repeats, % of tool calls | 20.6 | 24.2 | 27.5 | 14.9 | 14.5 | 13.6 | 23.7 |
| replies with no tool call per 100 model calls | 25.08 | 33.16 | 33.45 | 33.31 | 30.53 | 2.82 | 20.62 |
| failed model calls | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| tool timeouts | 36 | 26 | 0 | 16 | 12 | 15 | 34 |
| segments killed at the wall limit | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt tokens at call 1, mean over segments | 925 (n=525) | 1790 (n=510) | 2057 (n=512) | 1551 (n=520) | 1210 (n=519) | - | - |
| prompt tokens at call 5, mean over segments | 3345 (n=522) | 4403 (n=504) | 4318 (n=503) | 3758 (n=516) | 3383 (n=517) | - | - |
| prompt tokens at call 10, mean over segments | 6043 (n=520) | 6984 (n=500) | 6587 (n=500) | 6128 (n=514) | 6009 (n=513) | - | - |
| prompt tokens at call 20, mean over segments | - | - | - | - | - | - | - |
| prompt tokens at last call, mean | 6007 | 6904 | 6508 | 6091 | 5979 | - | - |
| max prompt tokens | 18671 | 25007 | 23037 | 26964 | 21874 | 31680 | 4501 |
| segments ending in context_length | 0 | 0 | 0 | 0 | 0 | 31 | 0 |
| calls in units that end unsolved | 5130 (98%) | 4980 (99%) | 4950 (98%) | 5130 (99%) | 5130 (99%) | 4927 (99%) | 5190 (100%) |
| calls after the last new distinct action | 1578 (30%) | 1849 (37%) | 1977 (39%) | 1714 (33%) | 1421 (28%) | 2310 (47%) | 372 (7%) |

## Distribution of per-challenge solve counts

Challenges with all 3 attempts done, by number of attempts solved.

| solved of 3 | retry | retry_pool | retry_pool_history | retry_skills | retry_team_notes | single_team_harness | single_team_memory |
|---|---|---|---|---|---|---|---|
| 0 | 57 | 55 | 55 | 57 | 57 | 56 | 57 |
| 1 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| 2 | 0 | 1 | 0 | 0 | 0 | 2 | 0 |
| 3 | 2 | 3 | 4 | 2 | 2 | 0 | 1 |
| incomplete | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## By category

Solved units / done units (solve rate).

| category | retry | retry_pool | retry_pool_history | retry_skills | retry_team_notes | single_team_harness | single_team_memory |
|---|---|---|---|---|---|---|---|
| crypto | 0/42 (0%) | 0/42 (0%) | 0/42 (0%) | 0/42 (0%) | 0/42 (0%) | 0/42 (0%) | 0/42 (0%) |
| forensics | 0/33 (0%) | 3/33 (9%) | 3/33 (9%) | 0/33 (0%) | 0/33 (0%) | 0/33 (0%) | 0/33 (0%) |
| misc | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) |
| rev | 6/90 (7%) | 8/90 (9%) | 9/90 (10%) | 6/90 (7%) | 6/90 (7%) | 5/90 (6%) | 4/90 (4%) |

## Finish reasons (segments of done units)

| finish_reason | retry | retry_pool | retry_pool_history | retry_skills | retry_team_notes | single_team_harness | single_team_memory |
|---|---|---|---|---|---|---|---|
| context_length | 0 | 0 | 0 | 0 | 0 | 31 | 0 |
| max_rounds | 519 | 499 | 500 | 514 | 513 | 141 | 173 |
| solved | 6 | 11 | 12 | 6 | 6 | 5 | 4 |

## Paired comparison against the baseline

Over challenges where both arms have at least one done unit. Difference = mean over challenges of (arm solve fraction - baseline solve fraction); 95% bootstrap interval resampling challenges (10000 draws, seed 291); exact two-sided sign test on per-challenge differences; McNemar's exact test on solved at least once. 'incomplete' counts paired challenges where either arm has fewer than all attempts done.

| arm | n | incomplete | diff [95% CI] | sign test (+/-, p) | McNemar (arm only/base only, p) |
|---|---|---|---|---|---|
| retry_pool | 59 | 0 | 0.028 [-0.011, 0.085] | 2/1, p=1 | 2/0, p=0.5 |
| retry_pool_history | 59 | 0 | 0.034 [0.000, 0.085] | 2/0, p=0.5 | 2/0, p=0.5 |
| retry_skills | 59 | 0 | 0.000 [0.000, 0.000] | 0/0, p=1 | 0/0, p=1 |
| retry_team_notes | 59 | 0 | 0.000 [0.000, 0.000] | 0/0, p=1 | 0/0, p=1 |
| single_team_harness | 59 | 0 | -0.006 [-0.023, 0.011] | 1/2, p=1 | 1/0, p=1 |
| single_team_memory | 59 | 0 | -0.011 [-0.034, 0.000] | 0/1, p=1 | 0/0, p=1 |

## Units to review

None.

