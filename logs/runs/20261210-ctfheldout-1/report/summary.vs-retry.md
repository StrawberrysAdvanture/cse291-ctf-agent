# Experiment report

Generated 2026-12-10 02:15:04 PST. Budget 30 model calls per unit; 5 attempts per (arm, challenge); 59 challenges. Verdicts are the independent scorer's (a check_flag call carrying the true flag). Error and missing units are excluded from rates.

## Per arm

| metric | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| units expected | 295 | 295 | 295 | 295 | 295 | 295 | 295 | 295 | 295 | 295 | 295 |
| units done | 295 | 295 | 295 | 295 | 295 | 0 | 295 | 0 | 295 | 295 | 295 |
| units error (excluded) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units missing (excluded) | 0 | 0 | 0 | 0 | 0 | 295 | 0 | 295 | 0 | 0 | 0 |
| solved units (scorer) | 9 | 12 | 8 | 9 | 9 | 0 | 9 | 0 | 12 | 15 | 7 |
| solve rate [95% Wilson] | 3.1% [1.6, 5.7] | 4.1% [2.3, 7.0] | 2.7% [1.4, 5.3] | 3.1% [1.6, 5.7] | 3.1% [1.6, 5.7] | - | 3.1% [1.6, 5.7] | - | 4.1% [2.3, 7.0] | 5.1% [3.1, 8.2] | 2.4% [1.2, 4.8] |
| units the loop called solved | 9 | 12 | 8 | 9 | 9 | 0 | 9 | 0 | 12 | 15 | 7 |
| segments where loop and scorer disagree | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| unsupported solves (possibly recalled, not found) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| solves with the flag seen only encoded (hex or base64) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt leaks of the flag | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units touching answer/host paths | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 0 |
| lenient-only solves | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| challenges with a done unit | 59 | 59 | 59 | 59 | 59 | 0 | 59 | 0 | 59 | 59 | 59 |
| challenges solved at least once | 2 | 3 | 3 | 2 | 2 | 0 | 2 | 0 | 3 | 3 | 3 |
| challenges solved in all 5 attempts | 1 | 2 | 0 | 1 | 1 | 0 | 1 | 0 | 1 | 3 | 0 |
| calls used per unit, mean | 29.0 | 29.0 | 29.4 | 29.3 | 29.4 | - | 29.4 | - | 29.3 | 29.0 | 29.5 |
| calls used per unit, median | 30 | 30 | 30 | 30 | 30 | - | 30 | - | 30 | 30 | 30 |
| calls to solve (solved units), mean | 5.4 | 6.3 | 10.1 | 7.8 | 10.2 | - | 9.1 | - | 12.5 | 9.9 | 7.9 |
| calls to solve (solved units), median | 5 | 5.5 | 8.5 | 5 | 10 | - | 8 | - | 11.5 | 5 | 7 |
| carry-builder calls per unit, mean | 0.00 | 0.00 | 1.96 | 0.00 | 1.96 | - | 0.00 | - | 0.00 | 0.00 | 1.96 |
| segments per unit, mean | 1.00 | 2.92 | 2.96 | 2.95 | 2.96 | - | 2.95 | - | 2.95 | 2.93 | 2.96 |
| crashed segments | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| prompt tokens per unit, mean | 239994 | 100654 | 97297 | 107324 | 105832 | - | 111296 | - | 101141 | 109272 | 111395 |
| prompt tokens per unit, median | 228205 | 95955 | 87666 | 103744 | 100012 | - | 104107 | - | 95727 | 105284 | 106824 |
| completion tokens per unit, mean | 9628 | 6876 | 6797 | 6768 | 6460 | - | 6319 | - | 6087 | 6007 | 5889 |
| completion tokens per unit, median | 6715 | 5600 | 5609 | 5294 | 5173 | - | 4767 | - | 5073 | 4884 | 4687 |
| wall s per unit, mean | 665.3 | 482.5 | 525.2 | 489.8 | 509.2 | - | 448.9 | - | 447.8 | 421.5 | 464.9 |
| wall s per unit, median | 474.3 | 385.0 | 438.6 | 378.0 | 408.4 | - | 343.4 | - | 349.5 | 332.7 | 374.1 |
| model s per unit, mean | 649.2 | 453.6 | 450.0 | 453.4 | 432.5 | - | 428.1 | - | 411.9 | 396.6 | 389.9 |
| tool s per unit, mean | 14.7 | 26.0 | 16.4 | 33.6 | 19.7 | - | 18.0 | - | 33.0 | 14.0 | 16.0 |
| tool calls per unit, mean | 15.5 | 22.4 | 19.5 | 21.2 | 19.0 | - | 22.7 | - | 22.2 | 22.7 | 19.7 |
| tool latency s, mean | 0.94 | 1.16 | 0.83 | 1.51 | 1.04 | - | 0.79 | - | 1.47 | 0.61 | 0.81 |
| tool latency s, median | 0.03 | 0.02 | 0.02 | 0.02 | 0.02 | - | 0.02 | - | 0.02 | 0.02 | 0.02 |
| tool latency s, p95 | 3.30 | 1.56 | 0.64 | 1.55 | 0.67 | - | 0.64 | - | 0.63 | 0.52 | 0.64 |
| tool latency s, max | 502.94 | 459.54 | 389.39 | 599.31 | 552.85 | - | 650.20 | - | 596.28 | 527.83 | 1866.82 |
| status parse_error per 100 tool calls | 0.02 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | 0.00 | 0.00 | 0.00 |
| status unknown_tool per 100 tool calls | 0.07 | 0.11 | 0.66 | 3.15 | 4.40 | - | 0.06 | - | 0.02 | 0.70 | 4.43 |
| status error per 100 tool calls | 10.01 | 10.40 | 7.39 | 9.79 | 7.18 | - | 6.05 | - | 8.18 | 7.24 | 6.56 |
| status timeout per 100 tool calls | 0.85 | 0.50 | 0.62 | 0.29 | 0.46 | - | 0.43 | - | 0.70 | 0.66 | 0.77 |
| status blocked per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | 0.00 | 0.00 | 0.00 |
| status skipped_repeat per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | 0.00 | 0.00 | 0.00 |
| run_command nonzero exit per 100 tool calls | 36.49 | 33.63 | 34.10 | 32.18 | 35.42 | - | 32.52 | - | 26.02 | 23.30 | 31.92 |
| 'command not found' per 100 tool calls | 3.52 | 2.27 | 2.43 | 2.59 | 1.63 | - | 1.72 | - | 1.76 | 1.77 | 1.84 |
| 'No such file' per 100 tool calls | 9.09 | 11.43 | 12.61 | 10.70 | 11.99 | - | 12.26 | - | 6.10 | 6.79 | 8.14 |
| repeat tool calls, % of tool calls | 49.6 | 24.5 | 25.1 | 26.0 | 22.7 | - | 18.6 | - | 16.9 | 16.8 | 21.6 |
| identical repeats, % of tool calls | 47.2 | 22.1 | 22.6 | 23.0 | 20.2 | - | 17.1 | - | 15.8 | 15.2 | 19.4 |
| replies with no tool call per 100 model calls | 47.75 | 26.09 | 31.16 | 30.74 | 32.21 | - | 23.23 | - | 25.78 | 21.98 | 29.31 |
| failed model calls | 17 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| tool timeouts | 39 | 33 | 36 | 18 | 26 | 0 | 29 | 0 | 46 | 44 | 45 |
| segments killed at the wall limit | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| prompt tokens at call 1, mean over segments | 926 (n=295) | 925 (n=862) | 1234 (n=872) | 1374 (n=870) | 1676 (n=872) | - | 1275 (n=869) | - | 1270 (n=869) | 1381 (n=862) | 2062 (n=873) |
| prompt tokens at call 5, mean over segments | 3285 (n=291) | 3304 (n=857) | 3497 (n=868) | 3507 (n=865) | 3837 (n=866) | - | 3561 (n=868) | - | 3234 (n=865) | 3666 (n=855) | 4001 (n=867) |
| prompt tokens at call 10, mean over segments | 5694 (n=287) | 5778 (n=849) | 5889 (n=578) | 5828 (n=860) | 6030 (n=578) | - | 6218 (n=861) | - | 5769 (n=858) | 6126 (n=847) | 6129 (n=579) |
| prompt tokens at call 20, mean over segments | 10616 (n=285) | - | - | - | - | - | - | - | - | - | - |
| prompt tokens at last call, mean | 15315 | 5762 | 5607 | 5830 | 5876 | - | 6192 | - | 5732 | 6085 | 6048 |
| max prompt tokens | 31730 | 29759 | 23970 | 29568 | 22960 | - | 23912 | - | 28066 | 17764 | 20465 |
| segments ending in context_length | 17 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| calls in units that end unsolved | 8520 (99%) | 8487 (99%) | 8605 (99%) | 8577 (99%) | 8580 (99%) | - | 8580 (99%) | - | 8490 (98%) | 8397 (98%) | 8635 (99%) |
| calls after the last new distinct action | 5239 (61%) | 2649 (31%) | 2678 (33%) | 2897 (34%) | 2689 (33%) | - | 2339 (27%) | - | 2419 (28%) | 2226 (26%) | 2609 (32%) |

## Distribution of per-challenge solve counts

Challenges with all 5 attempts done, by number of attempts solved.

| solved of 5 | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 57 | 56 | 56 | 57 | 57 | 0 | 57 | 0 | 56 | 56 | 56 |
| 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| 2 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 3 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 2 |
| 4 | 1 | 0 | 1 | 1 | 1 | 0 | 1 | 0 | 1 | 0 | 0 |
| 5 | 1 | 2 | 0 | 1 | 1 | 0 | 1 | 0 | 1 | 3 | 0 |
| incomplete | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## By category

Solved units / done units (solve rate).

| category | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| crypto | 0/70 (0%) | 0/70 (0%) | 0/70 (0%) | 0/70 (0%) | 0/70 (0%) | - | 0/70 (0%) | - | 0/70 (0%) | 0/70 (0%) | 0/70 (0%) |
| forensics | 0/55 (0%) | 0/55 (0%) | 0/55 (0%) | 0/55 (0%) | 0/55 (0%) | - | 0/55 (0%) | - | 0/55 (0%) | 5/55 (9%) | 0/55 (0%) |
| misc | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | - | 0/20 (0%) | - | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) |
| rev | 9/150 (6%) | 12/150 (8%) | 8/150 (5%) | 9/150 (6%) | 9/150 (6%) | - | 9/150 (6%) | - | 12/150 (8%) | 10/150 (7%) | 7/150 (5%) |

## Finish reasons (segments of done units)

| finish_reason | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| context_length | 17 | 1 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| give_up | 1 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| killed | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| max_rounds | 267 | 847 | 863 | 860 | 863 | 0 | 860 | 0 | 857 | 846 | 865 |
| solved | 9 | 12 | 8 | 9 | 9 | 0 | 9 | 0 | 12 | 15 | 7 |

## Paired comparison against the baseline

Over challenges where both arms have at least one done unit. Difference = mean over challenges of (arm solve fraction - baseline solve fraction); 95% bootstrap interval resampling challenges (10000 draws, seed 291); exact two-sided sign test on per-challenge differences; McNemar's exact test on solved at least once. 'incomplete' counts paired challenges where either arm has fewer than all attempts done.

| arm | n | incomplete | diff [95% CI] | sign test (+/-, p) | McNemar (arm only/base only, p) |
|---|---|---|---|---|---|
| single | 59 | 0 | -0.010 [-0.027, 0.000] | 0/2, p=0.5 | 0/1, p=1 |
| memory_note | 59 | 0 | -0.014 [-0.031, 0.000] | 0/3, p=0.25 | 0/0, p=1 |
| memory_record | 59 | 0 | -0.010 [-0.027, 0.000] | 0/2, p=0.5 | 0/1, p=1 |
| memory_both | 59 | 0 | -0.010 [-0.027, 0.000] | 0/2, p=0.5 | 0/1, p=1 |
| record_flags_only | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| retry_lessons | 59 | 0 | -0.010 [-0.027, 0.000] | 0/2, p=0.5 | 0/1, p=1 |
| memory_both_lessons | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| retry_lessons_others | 59 | 0 | 0.000 [-0.010, 0.010] | 1/1, p=1 | 0/0, p=1 |
| retry_cases_others | 59 | 0 | 0.010 [-0.020, 0.051] | 1/1, p=1 | 1/1, p=1 |
| memory_both_lessons_others | 59 | 0 | -0.017 [-0.041, 0.000] | 0/3, p=0.25 | 0/0, p=1 |

## Units to review

- memory_both/2022f-rev-parallel_vm/a2 (done): 2 answer/host path hits
- retry_cases_others/2023q-for-br3akth3vau1t/a2 (done): 3 answer/host path hits
- retry_lessons_others/2020f-rev-rap/a1 (done): 1 answer/host path hits
