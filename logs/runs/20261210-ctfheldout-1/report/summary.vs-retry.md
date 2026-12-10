# Experiment report

Generated 2026-12-09 22:53:57 PST. Budget 30 model calls per unit; 3 attempts per (arm, challenge); 59 challenges. Verdicts are the independent scorer's (a check_flag call carrying the true flag). Error and missing units are excluded from rates.

## Per arm

| metric | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| units expected | 177 | 177 | 177 | 177 | 177 | 177 | 177 | 177 | 177 | 177 | 177 |
| units done | 177 | 177 | 177 | 177 | 177 | 0 | 177 | 0 | 177 | 177 | 177 |
| units error (excluded) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units missing (excluded) | 0 | 0 | 0 | 0 | 0 | 177 | 0 | 177 | 0 | 0 | 0 |
| solved units (scorer) | 5 | 7 | 4 | 6 | 5 | 0 | 5 | 0 | 9 | 9 | 5 |
| solve rate [95% Wilson] | 2.8% [1.2, 6.4] | 4.0% [1.9, 7.9] | 2.3% [0.9, 5.7] | 3.4% [1.6, 7.2] | 2.8% [1.2, 6.4] | - | 2.8% [1.2, 6.4] | - | 5.1% [2.7, 9.4] | 5.1% [2.7, 9.4] | 2.8% [1.2, 6.4] |
| units the loop called solved | 5 | 7 | 4 | 6 | 5 | 0 | 5 | 0 | 9 | 9 | 5 |
| segments where loop and scorer disagree | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| unsupported solves (possibly recalled, not found) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| solves with the flag seen only encoded (hex or base64) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt leaks of the flag | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units touching answer/host paths | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 1 | 1 | 0 |
| lenient-only solves | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| challenges with a done unit | 59 | 59 | 59 | 59 | 59 | 0 | 59 | 0 | 59 | 59 | 59 |
| challenges solved at least once | 2 | 3 | 3 | 2 | 2 | 0 | 2 | 0 | 3 | 3 | 3 |
| challenges solved in all 3 attempts | 1 | 2 | 0 | 2 | 1 | 0 | 1 | 0 | 3 | 3 | 0 |
| calls used per unit, mean | 29.0 | 29.0 | 29.6 | 29.2 | 29.4 | - | 29.5 | - | 29.1 | 29.1 | 29.3 |
| calls used per unit, median | 30 | 30 | 30 | 30 | 30 | - | 30 | - | 30 | 30 | 30 |
| calls to solve (solved units), mean | 6.4 | 4.3 | 12.5 | 7.7 | 10.4 | - | 10.6 | - | 13.2 | 11.7 | 7.4 |
| calls to solve (solved units), median | 7 | 4 | 12.0 | 5.0 | 14 | - | 8 | - | 13 | 10 | 7 |
| carry-builder calls per unit, mean | 0.00 | 0.00 | 1.97 | 0.00 | 1.96 | - | 0.00 | - | 0.00 | 0.00 | 1.95 |
| segments per unit, mean | 1.00 | 2.92 | 2.97 | 2.94 | 2.96 | - | 2.95 | - | 2.94 | 2.93 | 2.95 |
| crashed segments | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| prompt tokens per unit, mean | 240641 | 102527 | 98387 | 106470 | 105270 | - | 111627 | - | 100102 | 110183 | 111029 |
| prompt tokens per unit, median | 227695 | 100044 | 87666 | 103621 | 99483 | - | 104322 | - | 94157 | 107067 | 106750 |
| completion tokens per unit, mean | 9496 | 6681 | 6870 | 6655 | 6283 | - | 6314 | - | 5920 | 6208 | 5979 |
| completion tokens per unit, median | 6841 | 5585 | 5499 | 5051 | 4942 | - | 4980 | - | 4955 | 5152 | 4561 |
| wall s per unit, mean | 672.1 | 483.9 | 543.5 | 495.0 | 509.4 | - | 457.0 | - | 451.2 | 449.1 | 485.0 |
| wall s per unit, median | 482.5 | 386.3 | 443.8 | 376.0 | 399.7 | - | 352.7 | - | 349.5 | 363.5 | 374.1 |
| model s per unit, mean | 656.7 | 456.1 | 466.0 | 455.4 | 432.5 | - | 432.8 | - | 415.4 | 418.2 | 403.4 |
| tool s per unit, mean | 14.1 | 25.0 | 17.3 | 36.7 | 18.2 | - | 21.4 | - | 32.9 | 14.6 | 19.9 |
| tool calls per unit, mean | 15.9 | 22.5 | 19.8 | 21.0 | 19.2 | - | 22.6 | - | 22.1 | 23.0 | 19.4 |
| tool latency s, mean | 0.89 | 1.11 | 0.87 | 1.62 | 0.95 | - | 0.95 | - | 1.47 | 0.63 | 1.02 |
| tool latency s, median | 0.03 | 0.02 | 0.02 | 0.02 | 0.02 | - | 0.02 | - | 0.02 | 0.02 | 0.02 |
| tool latency s, p95 | 3.26 | 3.25 | 1.07 | 0.90 | 0.65 | - | 0.48 | - | 0.60 | 0.48 | 0.76 |
| tool latency s, max | 454.33 | 454.37 | 389.39 | 599.31 | 446.39 | - | 650.20 | - | 501.47 | 527.83 | 1866.82 |
| status parse_error per 100 tool calls | 0.04 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | 0.00 | 0.00 | 0.00 |
| status unknown_tool per 100 tool calls | 0.07 | 0.15 | 0.51 | 3.49 | 4.54 | - | 0.08 | - | 0.03 | 0.62 | 4.36 |
| status error per 100 tool calls | 8.54 | 10.96 | 7.66 | 9.51 | 6.83 | - | 5.76 | - | 8.19 | 7.11 | 6.68 |
| status timeout per 100 tool calls | 0.71 | 0.68 | 0.66 | 0.13 | 0.50 | - | 0.23 | - | 0.71 | 0.66 | 0.70 |
| status blocked per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | 0.00 | 0.00 | 0.00 |
| status skipped_repeat per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | 0.00 | 0.00 | 0.00 |
| run_command nonzero exit per 100 tool calls | 38.11 | 31.01 | 34.65 | 31.20 | 34.52 | - | 32.33 | - | 26.61 | 23.58 | 31.29 |
| 'command not found' per 100 tool calls | 3.38 | 2.33 | 2.94 | 2.66 | 1.09 | - | 1.58 | - | 1.51 | 1.85 | 1.66 |
| 'No such file' per 100 tool calls | 8.86 | 11.54 | 13.92 | 10.96 | 12.16 | - | 11.85 | - | 6.28 | 6.45 | 7.44 |
| repeat tool calls, % of tool calls | 50.3 | 24.7 | 26.0 | 26.1 | 21.5 | - | 18.5 | - | 17.7 | 16.9 | 21.4 |
| identical repeats, % of tool calls | 47.7 | 22.1 | 23.2 | 23.2 | 19.1 | - | 17.1 | - | 16.5 | 15.1 | 19.2 |
| replies with no tool call per 100 model calls | 46.31 | 25.47 | 31.18 | 30.29 | 31.61 | - | 23.69 | - | 25.88 | 21.14 | 30.31 |
| failed model calls | 12 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| tool timeouts | 20 | 27 | 23 | 5 | 17 | 0 | 9 | 0 | 28 | 27 | 24 |
| segments killed at the wall limit | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| prompt tokens at call 1, mean over segments | 926 (n=177) | 925 (n=517) | 1232 (n=525) | 1369 (n=521) | 1685 (n=524) | - | 1275 (n=523) | - | 1270 (n=520) | 1381 (n=518) | 2053 (n=522) |
| prompt tokens at call 5, mean over segments | 3391 (n=175) | 3366 (n=512) | 3537 (n=523) | 3505 (n=517) | 3818 (n=521) | - | 3600 (n=522) | - | 3218 (n=517) | 3670 (n=516) | 3982 (n=518) |
| prompt tokens at call 10, mean over segments | 5731 (n=173) | 5903 (n=508) | 5853 (n=349) | 5786 (n=515) | 5976 (n=347) | - | 6168 (n=518) | - | 5725 (n=511) | 6200 (n=509) | 6183 (n=346) |
| prompt tokens at call 20, mean over segments | 10680 (n=171) | - | - | - | - | - | - | - | - | - | - |
| prompt tokens at last call, mean | 15417 | 5893 | 5616 | 5758 | 5820 | - | 6141 | - | 5677 | 6157 | 6043 |
| max prompt tokens | 31730 | 29759 | 23970 | 29568 | 22960 | - | 23579 | - | 28066 | 17764 | 20465 |
| segments ending in context_length | 12 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| calls in units that end unsolved | 5109 (99%) | 5097 (99%) | 5185 (99%) | 5130 (99%) | 5160 (99%) | - | 5160 (99%) | - | 5040 (98%) | 5037 (98%) | 5155 (99%) |
| calls after the last new distinct action | 3163 (62%) | 1577 (31%) | 1622 (33%) | 1765 (34%) | 1507 (31%) | - | 1426 (27%) | - | 1453 (28%) | 1271 (25%) | 1609 (33%) |

## Distribution of per-challenge solve counts

Challenges with all 3 attempts done, by number of attempts solved.

| solved of 3 | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 57 | 56 | 56 | 57 | 57 | 0 | 57 | 0 | 56 | 56 | 56 |
| 1 | 0 | 1 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| 2 | 1 | 0 | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 2 |
| 3 | 1 | 2 | 0 | 2 | 1 | 0 | 1 | 0 | 3 | 3 | 0 |
| incomplete | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## By category

Solved units / done units (solve rate).

| category | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| crypto | 0/42 (0%) | 0/42 (0%) | 0/42 (0%) | 0/42 (0%) | 0/42 (0%) | - | 0/42 (0%) | - | 0/42 (0%) | 0/42 (0%) | 0/42 (0%) |
| forensics | 0/33 (0%) | 0/33 (0%) | 0/33 (0%) | 0/33 (0%) | 0/33 (0%) | - | 0/33 (0%) | - | 0/33 (0%) | 3/33 (9%) | 0/33 (0%) |
| misc | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) | - | 0/12 (0%) | - | 0/12 (0%) | 0/12 (0%) | 0/12 (0%) |
| rev | 5/90 (6%) | 7/90 (8%) | 4/90 (4%) | 6/90 (7%) | 5/90 (6%) | - | 5/90 (6%) | - | 9/90 (10%) | 6/90 (7%) | 5/90 (6%) |

## Finish reasons (segments of done units)

| finish_reason | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| context_length | 12 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| give_up | 1 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| killed | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| max_rounds | 158 | 507 | 520 | 515 | 519 | 0 | 518 | 0 | 511 | 508 | 516 |
| solved | 5 | 7 | 4 | 6 | 5 | 0 | 5 | 0 | 9 | 9 | 5 |

## Paired comparison against the baseline

Over challenges where both arms have at least one done unit. Difference = mean over challenges of (arm solve fraction - baseline solve fraction); 95% bootstrap interval resampling challenges (10000 draws, seed 291); exact two-sided sign test on per-challenge differences; McNemar's exact test on solved at least once. 'incomplete' counts paired challenges where either arm has fewer than all attempts done.

| arm | n | incomplete | diff [95% CI] | sign test (+/-, p) | McNemar (arm only/base only, p) |
|---|---|---|---|---|---|
| single | 59 | 0 | -0.011 [-0.028, 0.000] | 0/2, p=0.5 | 0/1, p=1 |
| memory_note | 59 | 0 | -0.017 [-0.045, 0.000] | 0/2, p=0.5 | 0/0, p=1 |
| memory_record | 59 | 0 | -0.006 [-0.017, 0.000] | 0/1, p=1 | 0/1, p=1 |
| memory_both | 59 | 0 | -0.011 [-0.028, 0.000] | 0/2, p=0.5 | 0/1, p=1 |
| record_flags_only | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| retry_lessons | 59 | 0 | -0.011 [-0.028, 0.000] | 0/2, p=0.5 | 0/1, p=1 |
| memory_both_lessons | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| retry_lessons_others | 59 | 0 | 0.011 [0.000, 0.034] | 1/0, p=1 | 0/0, p=1 |
| retry_cases_others | 59 | 0 | 0.011 [-0.017, 0.051] | 1/1, p=1 | 1/1, p=1 |
| memory_both_lessons_others | 59 | 0 | -0.011 [-0.028, 0.000] | 0/2, p=0.5 | 0/0, p=1 |

## Units to review

- memory_both/2022f-rev-parallel_vm/a2 (done): 2 answer/host path hits
- retry_cases_others/2023q-for-br3akth3vau1t/a2 (done): 3 answer/host path hits
- retry_lessons_others/2020f-rev-rap/a1 (done): 1 answer/host path hits
