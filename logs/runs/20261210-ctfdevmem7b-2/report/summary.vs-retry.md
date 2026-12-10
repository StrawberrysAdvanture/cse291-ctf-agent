# Experiment report

Generated 2026-12-09 18:11:42 PST. Budget 30 model calls per unit; 1 attempts per (arm, challenge); 28 challenges. Verdicts are the independent scorer's (a check_flag call carrying the true flag). Error and missing units are excluded from rates.

## Per arm

| metric | single | retry | memory_note | memory_record | memory_both | record_flags_only | single_nocap | retry_lessons | memory_both_lessons | retry_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|
| units expected | 28 | 28 | 28 | 28 | 28 | 28 | 28 | 28 | 28 | 28 |
| units done | 28 | 28 | 28 | 28 | 28 | 0 | 28 | 0 | 0 | 0 |
| units error (excluded) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units missing (excluded) | 0 | 0 | 0 | 0 | 0 | 28 | 0 | 28 | 28 | 28 |
| solved units (scorer) | 0 | 0 | 2 | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| solve rate [95% Wilson] | 0.0% [0.0, 12.1] | 0.0% [0.0, 12.1] | 7.1% [2.0, 22.6] | 3.6% [0.6, 17.7] | 0.0% [0.0, 12.1] | - | 3.6% [0.6, 17.7] | - | - | - |
| units the loop called solved | 0 | 0 | 2 | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| segments where loop and scorer disagree | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| unsupported solves (possibly recalled, not found) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| solves with the flag seen only encoded (hex or base64) | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt leaks of the flag | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units touching answer/host paths | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| lenient-only solves | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| challenges with a done unit | 28 | 28 | 28 | 28 | 28 | 0 | 28 | 0 | 0 | 0 |
| challenges solved at least once | 0 | 0 | 2 | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| challenges solved in all 1 attempts | 0 | 0 | 2 | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| calls used per unit, mean | 29.3 | 30.0 | 29.4 | 29.9 | 30.0 | - | 20.6 | - | - | - |
| calls used per unit, median | 30.0 | 30.0 | 30.0 | 30.0 | 30.0 | - | 26.5 | - | - | - |
| calls to solve (solved units), mean | - | - | 22.0 | 26.0 | - | - | 8.0 | - | - | - |
| calls to solve (solved units), median | - | - | 22.0 | 26 | - | - | 8 | - | - | - |
| carry-builder calls per unit, mean | 0.00 | 0.00 | 1.96 | 0.00 | 2.00 | - | 0.00 | - | - | - |
| segments per unit, mean | 1.00 | 3.00 | 2.96 | 3.04 | 3.00 | - | 1.00 | - | - | - |
| crashed segments | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt tokens per unit, mean | 234598 | 116667 | 111227 | 116674 | 114472 | - | 157762 | - | - | - |
| prompt tokens per unit, median | 187919 | 118696 | 117378 | 108298 | 102631 | - | 97090 | - | - | - |
| completion tokens per unit, mean | 10446 | 9391 | 7566 | 8376 | 7595 | - | 7927 | - | - | - |
| completion tokens per unit, median | 6795 | 8769 | 6500 | 8610 | 6793 | - | 3244 | - | - | - |
| wall s per unit, mean | 1062.3 | 902.4 | 933.8 | 820.3 | 850.0 | - | 828.0 | - | - | - |
| wall s per unit, median | 739.1 | 756.6 | 843.2 | 699.8 | 725.4 | - | 411.8 | - | - | - |
| model s per unit, mean | 1044.6 | 864.9 | 796.3 | 763.7 | 745.1 | - | 800.4 | - | - | - |
| tool s per unit, mean | 5.0 | 34.2 | 47.7 | 53.5 | 19.5 | - | 13.1 | - | - | - |
| tool calls per unit, mean | 15.4 | 21.5 | 19.9 | 19.7 | 18.5 | - | 9.1 | - | - | - |
| tool latency s, mean | 0.33 | 1.59 | 2.40 | 2.72 | 1.06 | - | 1.44 | - | - | - |
| tool latency s, median | 0.03 | 0.03 | 0.03 | 0.02 | 0.03 | - | 0.03 | - | - | - |
| tool latency s, p95 | 3.36 | 3.27 | 3.36 | 0.86 | 1.07 | - | 0.49 | - | - | - |
| tool latency s, max | 5.79 | 300.05 | 255.73 | 320.63 | 102.75 | - | 300.05 | - | - | - |
| status parse_error per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | - | - |
| status unknown_tool per 100 tool calls | 0.00 | 0.00 | 0.36 | 1.81 | 4.06 | - | 0.00 | - | - | - |
| status error per 100 tool calls | 8.80 | 9.15 | 5.21 | 7.07 | 7.93 | - | 7.48 | - | - | - |
| status timeout per 100 tool calls | 0.00 | 2.00 | 3.23 | 2.17 | 0.77 | - | 0.39 | - | - | - |
| status blocked per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | - | - |
| status skipped_repeat per 100 tool calls | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | - | 0.00 | - | - | - |
| run_command nonzero exit per 100 tool calls | 45.14 | 31.28 | 33.57 | 40.04 | 32.50 | - | 41.73 | - | - | - |
| 'command not found' per 100 tool calls | 0.93 | 3.16 | 1.97 | 4.53 | 1.74 | - | 3.15 | - | - | - |
| 'No such file' per 100 tool calls | 11.11 | 9.48 | 15.80 | 8.88 | 10.83 | - | 10.63 | - | - | - |
| repeat tool calls, % of tool calls | 55.8 | 20.3 | 27.3 | 20.7 | 18.6 | - | 33.5 | - | - | - |
| identical repeats, % of tool calls | 55.3 | 18.3 | 25.1 | 18.7 | 17.4 | - | 32.3 | - | - | - |
| replies with no tool call per 100 model calls | 50.12 | 28.93 | 28.87 | 34.33 | 34.69 | - | 56.50 | - | - | - |
| failed model calls | 0 | 0 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 0 |
| tool timeouts | 0 | 12 | 18 | 12 | 4 | 0 | 1 | 0 | 0 | 0 |
| segments killed at the wall limit | 4 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 |
| prompt tokens at call 1, mean over segments | 862 (n=28) | 862 (n=84) | 1192 (n=83) | 1308 (n=85) | 1688 (n=84) | - | 862 (n=28) | - | - | - |
| prompt tokens at call 5, mean over segments | 3220 (n=28) | 3609 (n=84) | 3986 (n=82) | 3723 (n=84) | 4048 (n=84) | - | 5371 (n=25) | - | - | - |
| prompt tokens at call 10, mean over segments | 5758 (n=28) | 6821 (n=84) | 6999 (n=55) | 6374 (n=82) | 6589 (n=56) | - | 5126 (n=21) | - | - | - |
| prompt tokens at call 20, mean over segments | 10803 (n=28) | - | - | - | - | - | 11261 (n=17) | - | - | - |
| prompt tokens at last call, mean | 14975 | 6821 | 6580 | 6263 | 6411 | - | 13648 | - | - | - |
| max prompt tokens | 30824 | 22800 | 18171 | 23351 | 24076 | - | 31722 | - | - | - |
| segments ending in context_length | 0 | 0 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 0 |
| calls in units that end unsolved | 820 (100%) | 840 (100%) | 780 (95%) | 810 (97%) | 840 (100%) | - | 569 (99%) | - | - | - |
| calls after the last new distinct action | 558 (68%) | 276 (33%) | 266 (35%) | 340 (41%) | 304 (39%) | - | 352 (61%) | - | - | - |

## Distribution of per-challenge solve counts

Challenges with all 1 attempts done, by number of attempts solved.

| solved of 1 | single | retry | memory_note | memory_record | memory_both | record_flags_only | single_nocap | retry_lessons | memory_both_lessons | retry_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 28 | 28 | 26 | 27 | 28 | 0 | 27 | 0 | 0 | 0 |
| 1 | 0 | 0 | 2 | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| incomplete | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## By category

Solved units / done units (solve rate).

| category | single | retry | memory_note | memory_record | memory_both | record_flags_only | single_nocap | retry_lessons | memory_both_lessons | retry_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|
| crypto | 0/7 (0%) | 0/7 (0%) | 0/7 (0%) | 0/7 (0%) | 0/7 (0%) | - | 0/7 (0%) | - | - | - |
| forensics | 0/10 (0%) | 0/10 (0%) | 1/10 (10%) | 0/10 (0%) | 0/10 (0%) | - | 1/10 (10%) | - | - | - |
| misc | 0/2 (0%) | 0/2 (0%) | 1/2 (50%) | 1/2 (50%) | 0/2 (0%) | - | 0/2 (0%) | - | - | - |
| rev | 0/9 (0%) | 0/9 (0%) | 0/9 (0%) | 0/9 (0%) | 0/9 (0%) | - | 0/9 (0%) | - | - | - |

## Finish reasons (segments of done units)

| finish_reason | single | retry | memory_note | memory_record | memory_both | record_flags_only | single_nocap | retry_lessons | memory_both_lessons | retry_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|
| context_length | 0 | 0 | 0 | 0 | 0 | 0 | 10 | 0 | 0 | 0 |
| give_up | 0 | 0 | 0 | 1 | 0 | 0 | 2 | 0 | 0 | 0 |
| killed | 4 | 0 | 0 | 0 | 0 | 0 | 4 | 0 | 0 | 0 |
| max_rounds | 24 | 84 | 81 | 83 | 84 | 0 | 11 | 0 | 0 | 0 |
| solved | 0 | 0 | 2 | 1 | 0 | 0 | 1 | 0 | 0 | 0 |

## Paired comparison against the baseline

Over challenges where both arms have at least one done unit. Difference = mean over challenges of (arm solve fraction - baseline solve fraction); 95% bootstrap interval resampling challenges (10000 draws, seed 291); exact two-sided sign test on per-challenge differences; McNemar's exact test on solved at least once. 'incomplete' counts paired challenges where either arm has fewer than all attempts done.

| arm | n | incomplete | diff [95% CI] | sign test (+/-, p) | McNemar (arm only/base only, p) |
|---|---|---|---|---|---|
| single | 28 | 0 | 0.000 [0.000, 0.000] | 0/0, p=1 | 0/0, p=1 |
| memory_note | 28 | 0 | 0.071 [0.000, 0.179] | 2/0, p=0.5 | 2/0, p=0.5 |
| memory_record | 28 | 0 | 0.036 [0.000, 0.107] | 1/0, p=1 | 1/0, p=1 |
| memory_both | 28 | 0 | 0.000 [0.000, 0.000] | 0/0, p=1 | 0/0, p=1 |
| record_flags_only | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| single_nocap | 28 | 0 | 0.036 [0.000, 0.107] | 1/0, p=1 | 1/0, p=1 |
| retry_lessons | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| memory_both_lessons | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| retry_lessons_others | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |

## Units to review

None.

