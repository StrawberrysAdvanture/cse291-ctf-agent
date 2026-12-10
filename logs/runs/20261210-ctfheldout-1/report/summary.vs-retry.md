# Experiment report

Generated 2026-12-10 00:36:27 PST. Budget 30 model calls per unit; 4 attempts per (arm, challenge); 59 challenges. Verdicts are the independent scorer's (a check_flag call carrying the true flag). Error and missing units are excluded from rates.

## Per arm

| metric | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| units expected | 236 | 236 | 236 | 236 | 236 | 236 | 236 | 236 | 236 | 236 | 236 |
| units done | 236 | 236 | 236 | 236 | 236 | 0 | 236 | 0 | 236 | 236 | 236 |
| units error (excluded) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units missing (excluded) | 0 | 0 | 0 | 0 | 0 | 236 | 0 | 236 | 0 | 0 | 0 |
| solved units (scorer) | 7 | 10 | 6 | 7 | 7 | 0 | 7 | 0 | 10 | 12 | 5 |
| solve rate [95% Wilson] | 3.0% [1.4, 6.0] | 4.2% [2.3, 7.6] | 2.5% [1.2, 5.4] | 3.0% [1.4, 6.0] | 3.0% [1.4, 6.0] | - | 3.0% [1.4, 6.0] | - | 4.2% [2.3, 7.6] | 5.1% [2.9, 8.7] | 2.1% [0.9, 4.9] |
| units the loop called solved | 7 | 10 | 6 | 7 | 7 | 0 | 7 | 0 | 10 | 12 | 5 |
| segments where loop and scorer disagree | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| unsupported solves (possibly recalled, not found) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| solves with the flag seen only encoded (hex or base64) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt leaks of the flag | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units touching answer/host paths | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 0 |
| lenient-only solves | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| challenges with a done unit | 59 | 59 | 59 | 59 | 59 | 0 | 59 | 0 | 59 | 59 | 59 |
| challenges solved at least once | 2 | 3 | 3 | 2 | 2 | 0 | 2 | 0 | 3 | 3 | 3 |
| challenges solved in all 4 attempts | 1 | 2 | 0 | 1 | 1 | 0 | 1 | 0 | 1 | 3 | 0 |
| calls used per unit, mean | 29.0 | 29.0 | 29.5 | 29.3 | 29.4 | - | 29.4 | - | 29.3 | 29.0 | 29.5 |
| calls used per unit, median | 30.0 | 30.0 | 30.0 | 30.0 | 30.0 | - | 30.0 | - | 30.0 | 30.0 | 30.0 |
| calls to solve (solved units), mean | 5.6 | 6.1 | 12.0 | 7.3 | 8.1 | - | 9.6 | - | 12.9 | 11.3 | 7.4 |
| calls to solve (solved units), median | 5 | 5.0 | 12.0 | 5 | 5 | - | 8 | - | 11.5 | 8.5 | 7 |
| carry-builder calls per unit, mean | 0.00 | 0.00 | 1.96 | 0.00 | 1.95 | - | 0.00 | - | 0.00 | 0.00 | 1.96 |
| segments per unit, mean | 1.00 | 2.92 | 2.97 | 2.95 | 2.95 | - | 2.95 | - | 2.94 | 2.93 | 2.96 |
| crashed segments | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| prompt tokens per unit, mean | 239299 | 101028 | 98352 | 107263 | 105024 | - | 111208 | - | 101708 | 110108 | 110338 |
| prompt tokens per unit, median | 223618 | 95942 | 87650 | 103963 | 99210 | - | 103993 | - | 96914 | 106720 | 104767 |
| completion tokens per unit, mean | 9370 | 6795 | 6777 | 6707 | 6203 | - | 6240 | - | 6053 | 6038 | 5869 |
| completion tokens per unit, median | 6352 | 5582 | 5666 | 5394 | 4928 | - | 4786 | - | 5038 | 4874 | 4630 |
| wall s per unit, mean | 662.1 | 485.9 | 532.7 | 489.0 | 499.4 | - | 447.0 | - | 452.5 | 427.0 | 469.1 |
| wall s per unit, median | 459.8 | 385.6 | 441.6 | 378.2 | 395.1 | - | 340.0 | - | 350.4 | 339.5 | 377.3 |
| model s per unit, mean | 645.5 | 455.6 | 454.1 | 453.4 | 423.5 | - | 426.1 | - | 416.1 | 401.3 | 392.3 |
| tool s per unit, mean | 15.4 | 27.5 | 18.9 | 32.7 | 18.4 | - | 18.1 | - | 33.5 | 12.8 | 17.0 |
| tool calls per unit, mean | 15.4 | 22.5 | 19.8 | 21.0 | 19.2 | - | 22.6 | - | 22.3 | 22.8 | 19.6 |
| tool latency s, mean | 0.99 | 1.22 | 0.95 | 1.47 | 0.96 | - | 0.80 | - | 1.49 | 0.56 | 0.86 |
| tool latency s, median | 0.03 | 0.02 | 0.02 | 0.02 | 0.02 | - | 0.02 | - | 0.02 | 0.02 | 0.02 |
| tool latency s, p95 | 3.31 | 2.40 | 0.67 | 0.91 | 0.64 | - | 0.64 | - | 0.64 | 0.45 | 0.64 |
| tool latency s, max | 502.94 | 459.54 | 389.39 | 599.31 | 446.39 | - | 650.20 | - | 501.47 | 527.83 | 1866.82 |
| status parse_error per 100 tool calls | 0.03 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | 0.00 | 0.00 | 0.00 |
| status unknown_tool per 100 tool calls | 0.05 | 0.13 | 0.54 | 3.21 | 4.42 | - | 0.06 | - | 0.02 | 0.69 | 4.36 |
| status error per 100 tool calls | 10.29 | 10.72 | 7.51 | 9.54 | 6.89 | - | 5.97 | - | 8.17 | 7.15 | 6.75 |
| status timeout per 100 tool calls | 0.80 | 0.62 | 0.73 | 0.36 | 0.42 | - | 0.39 | - | 0.76 | 0.65 | 0.63 |
| status blocked per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | 0.00 | 0.00 | 0.00 |
| status skipped_repeat per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | 0.00 | 0.00 | 0.00 |
| run_command nonzero exit per 100 tool calls | 36.53 | 32.63 | 34.17 | 31.63 | 34.83 | - | 31.60 | - | 26.32 | 23.77 | 31.99 |
| 'command not found' per 100 tool calls | 2.99 | 2.23 | 2.66 | 2.63 | 1.57 | - | 1.76 | - | 1.90 | 1.80 | 2.03 |
| 'No such file' per 100 tool calls | 9.13 | 11.27 | 13.08 | 10.39 | 11.55 | - | 11.92 | - | 6.45 | 6.96 | 8.58 |
| repeat tool calls, % of tool calls | 49.5 | 24.7 | 25.9 | 25.1 | 22.3 | - | 18.3 | - | 17.2 | 17.1 | 21.8 |
| identical repeats, % of tool calls | 47.2 | 22.4 | 23.2 | 22.2 | 20.0 | - | 16.9 | - | 16.1 | 15.4 | 19.7 |
| replies with no tool call per 100 model calls | 47.66 | 25.68 | 30.72 | 31.15 | 31.32 | - | 23.28 | - | 25.49 | 21.60 | 29.84 |
| failed model calls | 15 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| tool timeouts | 29 | 33 | 34 | 18 | 19 | 0 | 21 | 0 | 40 | 35 | 29 |
| segments killed at the wall limit | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| prompt tokens at call 1, mean over segments | 926 (n=236) | 925 (n=689) | 1236 (n=699) | 1368 (n=696) | 1684 (n=697) | - | 1275 (n=696) | - | 1270 (n=695) | 1381 (n=691) | 2049 (n=699) |
| prompt tokens at call 5, mean over segments | 3320 (n=233) | 3317 (n=684) | 3525 (n=696) | 3506 (n=692) | 3819 (n=692) | - | 3567 (n=695) | - | 3256 (n=692) | 3693 (n=686) | 3945 (n=695) |
| prompt tokens at call 10, mean over segments | 5733 (n=230) | 5810 (n=677) | 5904 (n=464) | 5841 (n=689) | 5984 (n=461) | - | 6191 (n=689) | - | 5804 (n=686) | 6146 (n=679) | 6062 (n=464) |
| prompt tokens at call 20, mean over segments | 10621 (n=228) | - | - | - | - | - | - | - | - | - | - |
| prompt tokens at last call, mean | 15182 | 5794 | 5652 | 5818 | 5814 | - | 6164 | - | 5767 | 6109 | 5963 |
| max prompt tokens | 31730 | 29759 | 23970 | 29568 | 22960 | - | 23579 | - | 28066 | 17764 | 20465 |
| segments ending in context_length | 15 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| calls in units that end unsolved | 6814 (99%) | 6777 (99%) | 6895 (99%) | 6870 (99%) | 6870 (99%) | - | 6870 (99%) | - | 6780 (98%) | 6717 (98%) | 6925 (99%) |
| calls after the last new distinct action | 4219 (62%) | 2110 (31%) | 2136 (33%) | 2323 (34%) | 2069 (32%) | - | 1864 (27%) | - | 1930 (28%) | 1761 (26%) | 2137 (33%) |

## Distribution of per-challenge solve counts

Challenges with all 4 attempts done, by number of attempts solved.

| solved of 4 | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 57 | 56 | 56 | 57 | 57 | 0 | 57 | 0 | 56 | 56 | 56 |
| 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| 2 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| 3 | 1 | 0 | 1 | 1 | 1 | 0 | 1 | 0 | 2 | 0 | 0 |
| 4 | 1 | 2 | 0 | 1 | 1 | 0 | 1 | 0 | 1 | 3 | 0 |
| incomplete | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## By category

Solved units / done units (solve rate).

| category | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| crypto | 0/56 (0%) | 0/56 (0%) | 0/56 (0%) | 0/56 (0%) | 0/56 (0%) | - | 0/56 (0%) | - | 0/56 (0%) | 0/56 (0%) | 0/56 (0%) |
| forensics | 0/44 (0%) | 0/44 (0%) | 0/44 (0%) | 0/44 (0%) | 0/44 (0%) | - | 0/44 (0%) | - | 0/44 (0%) | 4/44 (9%) | 0/44 (0%) |
| misc | 0/16 (0%) | 0/16 (0%) | 0/16 (0%) | 0/16 (0%) | 0/16 (0%) | - | 0/16 (0%) | - | 0/16 (0%) | 0/16 (0%) | 0/16 (0%) |
| rev | 7/120 (6%) | 10/120 (8%) | 6/120 (5%) | 7/120 (6%) | 7/120 (6%) | - | 7/120 (6%) | - | 10/120 (8%) | 8/120 (7%) | 5/120 (4%) |

## Finish reasons (segments of done units)

| finish_reason | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| context_length | 15 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| give_up | 1 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| killed | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| max_rounds | 212 | 676 | 692 | 689 | 690 | 0 | 689 | 0 | 685 | 678 | 693 |
| solved | 7 | 10 | 6 | 7 | 7 | 0 | 7 | 0 | 10 | 12 | 5 |

## Paired comparison against the baseline

Over challenges where both arms have at least one done unit. Difference = mean over challenges of (arm solve fraction - baseline solve fraction); 95% bootstrap interval resampling challenges (10000 draws, seed 291); exact two-sided sign test on per-challenge differences; McNemar's exact test on solved at least once. 'incomplete' counts paired challenges where either arm has fewer than all attempts done.

| arm | n | incomplete | diff [95% CI] | sign test (+/-, p) | McNemar (arm only/base only, p) |
|---|---|---|---|---|---|
| single | 59 | 0 | -0.013 [-0.034, 0.000] | 0/2, p=0.5 | 0/1, p=1 |
| memory_note | 59 | 0 | -0.017 [-0.038, 0.000] | 0/3, p=0.25 | 0/0, p=1 |
| memory_record | 59 | 0 | -0.013 [-0.034, 0.000] | 0/2, p=0.5 | 0/1, p=1 |
| memory_both | 59 | 0 | -0.013 [-0.034, 0.000] | 0/2, p=0.5 | 0/1, p=1 |
| record_flags_only | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| retry_lessons | 59 | 0 | -0.013 [-0.034, 0.000] | 0/2, p=0.5 | 0/1, p=1 |
| memory_both_lessons | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| retry_lessons_others | 59 | 0 | 0.000 [-0.013, 0.013] | 1/1, p=1 | 0/0, p=1 |
| retry_cases_others | 59 | 0 | 0.008 [-0.025, 0.051] | 1/1, p=1 | 1/1, p=1 |
| memory_both_lessons_others | 59 | 0 | -0.021 [-0.051, 0.000] | 0/3, p=0.25 | 0/0, p=1 |

## Units to review

- memory_both/2022f-rev-parallel_vm/a2 (done): 2 answer/host path hits
- retry_cases_others/2023q-for-br3akth3vau1t/a2 (done): 3 answer/host path hits
- retry_lessons_others/2020f-rev-rap/a1 (done): 1 answer/host path hits
