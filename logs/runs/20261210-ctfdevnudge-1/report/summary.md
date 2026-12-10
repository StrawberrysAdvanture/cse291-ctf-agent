# Experiment report

Generated 2026-12-09 18:12:12 PST. Budget 30 model calls per unit; 1 attempts per (arm, challenge); 12 challenges. Verdicts are the independent scorer's (a check_flag call carrying the true flag). Error and missing units are excluded from rates.

## Per arm

| metric | single | retry | memory_note | memory_record | memory_both | record_flags_only | single_nocap | retry_lessons | memory_both_lessons | retry_lessons_others | single_xml | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| units expected | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 |
| units done | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12 | 0 | 0 |
| units error (excluded) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units missing (excluded) | 0 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 12 | 0 | 12 | 12 |
| solved units (scorer) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| solve rate [95% Wilson] | 0.0% [0.0, 24.2] | - | - | - | - | - | - | - | - | - | 8.3% [1.5, 35.4] | - | - |
| units the loop called solved | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| segments where loop and scorer disagree | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| unsupported solves (possibly recalled, not found) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| solves with the flag seen only encoded (hex or base64) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt leaks of the flag | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| units touching answer/host paths | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| lenient-only solves | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| challenges with a done unit | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12 | 0 | 0 |
| challenges solved at least once | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| challenges solved in all 1 attempts | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| calls used per unit, mean | 29.1 | - | - | - | - | - | - | - | - | - | 24.4 | - | - |
| calls used per unit, median | 30.0 | - | - | - | - | - | - | - | - | - | 27.0 | - | - |
| calls to solve (solved units), mean | - | - | - | - | - | - | - | - | - | - | 7.0 | - | - |
| calls to solve (solved units), median | - | - | - | - | - | - | - | - | - | - | 7 | - | - |
| carry-builder calls per unit, mean | 0.00 | - | - | - | - | - | - | - | - | - | 0.00 | - | - |
| segments per unit, mean | 1.00 | - | - | - | - | - | - | - | - | - | 1.00 | - | - |
| crashed segments | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt tokens per unit, mean | 204870 | - | - | - | - | - | - | - | - | - | - | - | - |
| prompt tokens per unit, median | 195872 | - | - | - | - | - | - | - | - | - | - | - | - |
| completion tokens per unit, mean | 9147 | - | - | - | - | - | - | - | - | - | - | - | - |
| completion tokens per unit, median | 5413 | - | - | - | - | - | - | - | - | - | - | - | - |
| wall s per unit, mean | 1162.5 | - | - | - | - | - | - | - | - | - | 1692.9 | - | - |
| wall s per unit, median | 650.2 | - | - | - | - | - | - | - | - | - | 2216.6 | - | - |
| model s per unit, mean | 1146.1 | - | - | - | - | - | - | - | - | - | 1651.5 | - | - |
| tool s per unit, mean | 1.6 | - | - | - | - | - | - | - | - | - | 1.6 | - | - |
| tool calls per unit, mean | 17.5 | - | - | - | - | - | - | - | - | - | 28.2 | - | - |
| tool latency s, mean | 0.09 | - | - | - | - | - | - | - | - | - | 0.06 | - | - |
| tool latency s, median | 0.03 | - | - | - | - | - | - | - | - | - | 0.01 | - | - |
| tool latency s, p95 | 0.23 | - | - | - | - | - | - | - | - | - | 0.10 | - | - |
| tool latency s, max | 3.36 | - | - | - | - | - | - | - | - | - | 3.40 | - | - |
| status parse_error per 100 tool calls | 0.00 | - | - | - | - | - | - | - | - | - | 0.00 | - | - |
| status unknown_tool per 100 tool calls | 0.00 | - | - | - | - | - | - | - | - | - | 0.00 | - | - |
| status error per 100 tool calls | 16.67 | - | - | - | - | - | - | - | - | - | 2.07 | - | - |
| status timeout per 100 tool calls | 0.00 | - | - | - | - | - | - | - | - | - | 0.00 | - | - |
| status blocked per 100 tool calls | 0.00 | - | - | - | - | - | - | - | - | - | 0.00 | - | - |
| status skipped_repeat per 100 tool calls | 0.00 | - | - | - | - | - | - | - | - | - | 0.00 | - | - |
| run_command nonzero exit per 100 tool calls | 38.10 | - | - | - | - | - | - | - | - | - | 69.82 | - | - |
| 'command not found' per 100 tool calls | 1.43 | - | - | - | - | - | - | - | - | - | 2.07 | - | - |
| 'No such file' per 100 tool calls | 1.43 | - | - | - | - | - | - | - | - | - | 32.84 | - | - |
| repeat tool calls, % of tool calls | 56.7 | - | - | - | - | - | - | - | - | - | 74.6 | - | - |
| identical repeats, % of tool calls | 55.7 | - | - | - | - | - | - | - | - | - | 74.6 | - | - |
| replies with no tool call per 100 model calls | 39.83 | - | - | - | - | - | - | - | - | - | 48.81 | - | - |
| failed model calls | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| tool timeouts | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| segments killed at the wall limit | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 0 |
| prompt tokens at call 1, mean over segments | 849 (n=12) | - | - | - | - | - | - | - | - | - | - | - | - |
| prompt tokens at call 5, mean over segments | 2387 (n=12) | - | - | - | - | - | - | - | - | - | - | - | - |
| prompt tokens at call 10, mean over segments | 5145 (n=12) | - | - | - | - | - | - | - | - | - | - | - | - |
| prompt tokens at call 20, mean over segments | 9728 (n=12) | - | - | - | - | - | - | - | - | - | - | - | - |
| prompt tokens at last call, mean | 13622 | - | - | - | - | - | - | - | - | - | - | - | - |
| max prompt tokens | 27854 | - | - | - | - | - | - | - | - | - | - | - | - |
| segments ending in context_length | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| calls in units that end unsolved | 349 (100%) | - | - | - | - | - | - | - | - | - | 286 (98%) | - | - |
| calls after the last new distinct action | 216 (62%) | - | - | - | - | - | - | - | - | - | 226 (77%) | - | - |

## Distribution of per-challenge solve counts

Challenges with all 1 attempts done, by number of attempts solved.

| solved of 1 | single | retry | memory_note | memory_record | memory_both | record_flags_only | single_nocap | retry_lessons | memory_both_lessons | retry_lessons_others | single_xml | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 11 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| incomplete | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## By category

Solved units / done units (solve rate).

| category | single | retry | memory_note | memory_record | memory_both | record_flags_only | single_nocap | retry_lessons | memory_both_lessons | retry_lessons_others | single_xml | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| crypto | 0/3 (0%) | - | - | - | - | - | - | - | - | - | 0/3 (0%) | - | - |
| forensics | 0/3 (0%) | - | - | - | - | - | - | - | - | - | 0/3 (0%) | - | - |
| misc | 0/2 (0%) | - | - | - | - | - | - | - | - | - | 1/2 (50%) | - | - |
| rev | 0/4 (0%) | - | - | - | - | - | - | - | - | - | 0/4 (0%) | - | - |

## Finish reasons (segments of done units)

| finish_reason | single | retry | memory_note | memory_record | memory_both | record_flags_only | single_nocap | retry_lessons | memory_both_lessons | retry_lessons_others | single_xml | retry_cases_others | memory_both_lessons_others |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| killed | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 5 | 0 | 0 |
| max_rounds | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 6 | 0 | 0 |
| solved | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |

## Paired comparison against the baseline

Over challenges where both arms have at least one done unit. Difference = mean over challenges of (arm solve fraction - baseline solve fraction); 95% bootstrap interval resampling challenges (10000 draws, seed 291); exact two-sided sign test on per-challenge differences; McNemar's exact test on solved at least once. 'incomplete' counts paired challenges where either arm has fewer than all attempts done.

| arm | n | incomplete | diff [95% CI] | sign test (+/-, p) | McNemar (arm only/base only, p) |
|---|---|---|---|---|---|
| retry | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| memory_note | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| memory_record | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| memory_both | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| record_flags_only | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| single_nocap | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| retry_lessons | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| memory_both_lessons | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| retry_lessons_others | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| single_xml | 12 | 0 | 0.083 [0.000, 0.250] | 1/0, p=1 | 1/0, p=1 |
| retry_cases_others | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| memory_both_lessons_others | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |

## Units to review

None.

