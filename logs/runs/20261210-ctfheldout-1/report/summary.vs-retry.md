# Experiment report

Generated 2026-12-09 19:14:00 PST. Budget 30 model calls per unit; 1 attempts per (arm, challenge); 59 challenges. Verdicts are the independent scorer's (a check_flag call carrying the true flag). Error and missing units are excluded from rates.

## Per arm

| metric | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| units expected | 59 | 59 | 59 | 59 | 59 | 59 | 59 | 59 | 59 | 59 | 59 |
| units done | 59 | 59 | 59 | 59 | 59 | 0 | 59 | 0 | 59 | 59 | 59 |
| units error (excluded) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units missing (excluded) | 0 | 0 | 0 | 0 | 0 | 59 | 0 | 59 | 0 | 0 | 0 |
| solved units (scorer) | 1 | 2 | 1 | 2 | 1 | 0 | 2 | 0 | 3 | 3 | 1 |
| solve rate [95% Wilson] | 1.7% [0.3, 9.0] | 3.4% [0.9, 11.5] | 1.7% [0.3, 9.0] | 3.4% [0.9, 11.5] | 1.7% [0.3, 9.0] | - | 3.4% [0.9, 11.5] | - | 5.1% [1.7, 13.9] | 5.1% [1.7, 13.9] | 1.7% [0.3, 9.0] |
| units the loop called solved | 1 | 2 | 1 | 2 | 1 | 0 | 2 | 0 | 3 | 3 | 1 |
| segments where loop and scorer disagree | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| unsupported solves (possibly recalled, not found) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| solves with the flag seen only encoded (hex or base64) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt leaks of the flag | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units touching answer/host paths | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| lenient-only solves | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| challenges with a done unit | 59 | 59 | 59 | 59 | 59 | 0 | 59 | 0 | 59 | 59 | 59 |
| challenges solved at least once | 1 | 2 | 1 | 2 | 1 | 0 | 2 | 0 | 3 | 3 | 1 |
| challenges solved in all 1 attempts | 1 | 2 | 1 | 2 | 1 | 0 | 2 | 0 | 3 | 3 | 1 |
| calls used per unit, mean | 29.5 | 29.1 | 29.6 | 29.2 | 29.8 | - | 29.3 | - | 28.9 | 29.3 | 29.7 |
| calls used per unit, median | 30 | 30 | 30 | 30 | 30 | - | 30 | - | 30 | 30 | 30 |
| calls to solve (solved units), mean | 9.0 | 3.0 | 6.0 | 5.5 | 16.0 | - | 8.5 | - | 9.0 | 16.3 | 10.0 |
| calls to solve (solved units), median | 9 | 3.0 | 6 | 5.5 | 16 | - | 8.5 | - | 5 | 15 | 10 |
| carry-builder calls per unit, mean | 0.00 | 0.00 | 1.97 | 0.00 | 1.98 | - | 0.00 | - | 0.00 | 0.00 | 1.97 |
| segments per unit, mean | 1.00 | 2.93 | 2.97 | 2.93 | 2.98 | - | 2.93 | - | 2.92 | 2.95 | 2.97 |
| crashed segments | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt tokens per unit, mean | 245051 | 98115 | 100331 | 106916 | 105604 | - | 104890 | - | 100773 | 109137 | 113927 |
| prompt tokens per unit, median | 228205 | 94375 | 87666 | 102089 | 100706 | - | 94023 | - | 93239 | 107864 | 107259 |
| completion tokens per unit, mean | 9942 | 6200 | 7107 | 6584 | 6275 | - | 6065 | - | 5939 | 6179 | 6492 |
| completion tokens per unit, median | 8025 | 5018 | 5699 | 5236 | 4746 | - | 5097 | - | 5608 | 4765 | 4589 |
| wall s per unit, mean | 770.0 | 482.0 | 612.3 | 530.2 | 567.3 | - | 502.4 | - | 525.4 | 469.6 | 531.2 |
| wall s per unit, median | 622.6 | 376.9 | 472.9 | 398.4 | 450.2 | - | 389.2 | - | 406.4 | 399.7 | 395.4 |
| model s per unit, mean | 742.5 | 464.1 | 523.9 | 491.4 | 485.0 | - | 470.7 | - | 471.3 | 453.7 | 456.5 |
| tool s per unit, mean | 25.8 | 14.9 | 19.3 | 35.8 | 20.1 | - | 28.8 | - | 51.2 | 12.8 | 11.4 |
| tool calls per unit, mean | 14.9 | 23.1 | 19.6 | 21.1 | 19.3 | - | 22.0 | - | 22.5 | 23.5 | 20.0 |
| tool latency s, mean | 1.72 | 0.64 | 0.99 | 1.69 | 1.04 | - | 1.31 | - | 2.24 | 0.54 | 0.57 |
| tool latency s, median | 0.02 | 0.02 | 0.02 | 0.02 | 0.02 | - | 0.02 | - | 0.02 | 0.02 | 0.02 |
| tool latency s, p95 | 3.35 | 3.31 | 0.40 | 0.58 | 0.69 | - | 0.48 | - | 0.64 | 0.38 | 0.64 |
| tool latency s, max | 454.33 | 161.94 | 300.02 | 300.02 | 446.39 | - | 409.27 | - | 501.47 | 386.01 | 300.05 |
| status parse_error per 100 tool calls | 0.11 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | 0.00 | 0.00 | 0.00 |
| status unknown_tool per 100 tool calls | 0.11 | 0.15 | 0.69 | 3.13 | 4.91 | - | 0.08 | - | 0.08 | 0.65 | 3.14 |
| status error per 100 tool calls | 6.58 | 11.39 | 7.11 | 8.66 | 6.57 | - | 6.40 | - | 8.73 | 6.49 | 7.38 |
| status timeout per 100 tool calls | 1.70 | 0.81 | 0.52 | 0.16 | 0.00 | - | 0.08 | - | 0.98 | 0.72 | 0.34 |
| status blocked per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | 0.00 | 0.00 | 0.00 |
| status skipped_repeat per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | 0.00 | 0.00 | 0.00 |
| run_command nonzero exit per 100 tool calls | 42.97 | 30.35 | 33.02 | 33.04 | 34.97 | - | 27.47 | - | 26.20 | 24.01 | 31.30 |
| 'command not found' per 100 tool calls | 1.36 | 1.91 | 2.60 | 3.77 | 0.96 | - | 1.31 | - | 1.96 | 1.66 | 1.78 |
| 'No such file' per 100 tool calls | 14.40 | 10.73 | 15.16 | 12.83 | 13.15 | - | 11.27 | - | 5.57 | 7.57 | 5.43 |
| repeat tool calls, % of tool calls | 44.9 | 25.9 | 26.4 | 25.0 | 22.3 | - | 18.9 | - | 16.3 | 17.7 | 19.8 |
| identical repeats, % of tool calls | 43.5 | 22.8 | 22.8 | 22.8 | 20.3 | - | 17.7 | - | 15.2 | 16.1 | 18.1 |
| replies with no tool call per 100 model calls | 49.71 | 25.01 | 31.47 | 29.40 | 32.03 | - | 25.19 | - | 24.31 | 20.30 | 28.76 |
| failed model calls | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| tool timeouts | 15 | 11 | 6 | 2 | 0 | 0 | 1 | 0 | 13 | 10 | 4 |
| segments killed at the wall limit | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt tokens at call 1, mean over segments | 926 (n=59) | 925 (n=173) | 1249 (n=175) | 1380 (n=173) | 1655 (n=176) | - | 1275 (n=173) | - | 1270 (n=172) | 1380 (n=174) | 2043 (n=175) |
| prompt tokens at call 5, mean over segments | 3442 (n=59) | 3162 (n=171) | 3601 (n=175) | 3533 (n=172) | 3789 (n=176) | - | 3389 (n=173) | - | 3231 (n=171) | 3605 (n=174) | 4038 (n=175) |
| prompt tokens at call 10, mean over segments | 5703 (n=58) | 5618 (n=170) | 6053 (n=116) | 5842 (n=171) | 5879 (n=117) | - | 5829 (n=171) | - | 5876 (n=169) | 6064 (n=171) | 6346 (n=117) |
| prompt tokens at call 20, mean over segments | 10691 (n=58) | - | - | - | - | - | - | - | - | - | - |
| prompt tokens at last call, mean | 15576 | 5663 | 5682 | 5810 | 5770 | - | 5809 | - | 5824 | 6029 | 6107 |
| max prompt tokens | 31671 | 21562 | 21425 | 22091 | 21588 | - | 20273 | - | 28066 | 16847 | 16035 |
| segments ending in context_length | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| calls in units that end unsolved | 1729 (99%) | 1709 (100%) | 1740 (100%) | 1710 (99%) | 1740 (99%) | - | 1710 (99%) | - | 1680 (98%) | 1680 (97%) | 1740 (99%) |
| calls after the last new distinct action | 1049 (60%) | 516 (30%) | 572 (35%) | 619 (36%) | 521 (32%) | - | 490 (28%) | - | 436 (26%) | 412 (24%) | 513 (31%) |

## Distribution of per-challenge solve counts

Challenges with all 1 attempts done, by number of attempts solved.

| solved of 1 | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 58 | 57 | 58 | 57 | 58 | 0 | 57 | 0 | 56 | 56 | 58 |
| 1 | 1 | 2 | 1 | 2 | 1 | 0 | 2 | 0 | 3 | 3 | 1 |
| incomplete | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## By category

Solved units / done units (solve rate).

| category | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| crypto | 0/14 (0%) | 0/14 (0%) | 0/14 (0%) | 0/14 (0%) | 0/14 (0%) | - | 0/14 (0%) | - | 0/14 (0%) | 0/14 (0%) | 0/14 (0%) |
| forensics | 0/11 (0%) | 0/11 (0%) | 0/11 (0%) | 0/11 (0%) | 0/11 (0%) | - | 0/11 (0%) | - | 0/11 (0%) | 1/11 (9%) | 0/11 (0%) |
| misc | 0/4 (0%) | 0/4 (0%) | 0/4 (0%) | 0/4 (0%) | 0/4 (0%) | - | 0/4 (0%) | - | 0/4 (0%) | 0/4 (0%) | 0/4 (0%) |
| rev | 1/30 (3%) | 2/30 (7%) | 1/30 (3%) | 2/30 (7%) | 1/30 (3%) | - | 2/30 (7%) | - | 3/30 (10%) | 2/30 (7%) | 1/30 (3%) |

## Finish reasons (segments of done units)

| finish_reason | single | retry | memory_note | memory_record | memory_both | record_flags_only | retry_lessons | memory_both_lessons | retry_lessons_others | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|
| context_length | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| killed | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| max_rounds | 55 | 170 | 174 | 171 | 175 | 0 | 171 | 0 | 169 | 171 | 174 |
| solved | 1 | 2 | 1 | 2 | 1 | 0 | 2 | 0 | 3 | 3 | 1 |

## Paired comparison against the baseline

Over challenges where both arms have at least one done unit. Difference = mean over challenges of (arm solve fraction - baseline solve fraction); 95% bootstrap interval resampling challenges (10000 draws, seed 291); exact two-sided sign test on per-challenge differences; McNemar's exact test on solved at least once. 'incomplete' counts paired challenges where either arm has fewer than all attempts done.

| arm | n | incomplete | diff [95% CI] | sign test (+/-, p) | McNemar (arm only/base only, p) |
|---|---|---|---|---|---|
| single | 59 | 0 | -0.017 [-0.051, 0.000] | 0/1, p=1 | 0/1, p=1 |
| memory_note | 59 | 0 | -0.017 [-0.051, 0.000] | 0/1, p=1 | 0/1, p=1 |
| memory_record | 59 | 0 | 0.000 [0.000, 0.000] | 0/0, p=1 | 0/0, p=1 |
| memory_both | 59 | 0 | -0.017 [-0.051, 0.000] | 0/1, p=1 | 0/1, p=1 |
| record_flags_only | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| retry_lessons | 59 | 0 | 0.000 [0.000, 0.000] | 0/0, p=1 | 0/0, p=1 |
| memory_both_lessons | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| retry_lessons_others | 59 | 0 | 0.017 [0.000, 0.051] | 1/0, p=1 | 1/0, p=1 |
| retry_cases_others | 59 | 0 | 0.017 [0.000, 0.051] | 1/0, p=1 | 1/0, p=1 |
| memory_both_lessons_others | 59 | 0 | -0.017 [-0.051, 0.000] | 0/1, p=1 | 0/1, p=1 |

## Units to review

None.

