# Experiment report

Generated 2026-12-09 16:14:18 PST. Budget 30 model calls per unit; 2 attempts per (arm, challenge); 12 challenges. Verdicts are the independent scorer's (a check_flag call carrying the true flag). Error and missing units are excluded from rates.

## Per arm

| metric | single_nocap | single | retry | restart | restart_summary | restart_nocmds |
|---|---|---|---|---|---|---|
| units expected | 24 | 24 | 24 | 24 | 24 | 24 |
| units done | 0 | 24 | 0 | 0 | 0 | 0 |
| units error (excluded) | 0 | 0 | 0 | 0 | 0 | 0 |
| units missing (excluded) | 24 | 0 | 24 | 24 | 24 | 24 |
| solved units (scorer) | 0 | 6 | 0 | 0 | 0 | 0 |
| solve rate [95% Wilson] | - | 25.0% [12.0, 44.9] | - | - | - | - |
| units the loop called solved | 0 | 6 | 0 | 0 | 0 | 0 |
| segments where loop and scorer disagree | 0 | 0 | 0 | 0 | 0 | 0 |
| unsupported solves (possibly recalled, not found) | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt leaks of the flag | 0 | 0 | 0 | 0 | 0 | 0 |
| units touching answer/host paths | 0 | 0 | 0 | 0 | 0 | 0 |
| lenient-only solves | 0 | 0 | 0 | 0 | 0 | 0 |
| challenges with a done unit | 0 | 12 | 0 | 0 | 0 | 0 |
| challenges solved at least once | 0 | 3 | 0 | 0 | 0 | 0 |
| challenges solved in all 2 attempts | 0 | 3 | 0 | 0 | 0 | 0 |
| calls used per unit, mean | - | 23.1 | - | - | - | - |
| calls used per unit, median | - | 30.0 | - | - | - | - |
| calls to solve (solved units), mean | - | 10.8 | - | - | - | - |
| calls to solve (solved units), median | - | 11.5 | - | - | - | - |
| carry-builder calls per unit, mean | - | 0.00 | - | - | - | - |
| segments per unit, mean | - | 1.00 | - | - | - | - |
| crashed segments | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt tokens per unit, mean | - | 162957 | - | - | - | - |
| prompt tokens per unit, median | - | 189876 | - | - | - | - |
| completion tokens per unit, mean | - | 4927 | - | - | - | - |
| completion tokens per unit, median | - | 3582 | - | - | - | - |
| wall s per unit, mean | - | 306.9 | - | - | - | - |
| wall s per unit, median | - | 306.7 | - | - | - | - |
| model s per unit, mean | - | 304.9 | - | - | - | - |
| tool s per unit, mean | - | 0.9 | - | - | - | - |
| tool calls per unit, mean | - | 23.1 | - | - | - | - |
| tool latency s, mean | - | 0.04 | - | - | - | - |
| tool latency s, median | - | 0.02 | - | - | - | - |
| tool latency s, p95 | - | 0.21 | - | - | - | - |
| tool latency s, max | - | 0.99 | - | - | - | - |
| status parse_error per 100 tool calls | - | 0.00 | - | - | - | - |
| status unknown_tool per 100 tool calls | - | 0.00 | - | - | - | - |
| status error per 100 tool calls | - | 0.36 | - | - | - | - |
| status timeout per 100 tool calls | - | 0.00 | - | - | - | - |
| status blocked per 100 tool calls | - | 0.00 | - | - | - | - |
| status skipped_repeat per 100 tool calls | - | 0.00 | - | - | - | - |
| run_command nonzero exit per 100 tool calls | - | 14.62 | - | - | - | - |
| 'command not found' per 100 tool calls | - | 1.08 | - | - | - | - |
| 'No such file' per 100 tool calls | - | 3.79 | - | - | - | - |
| repeat tool calls, % of tool calls | - | 5.2 | - | - | - | - |
| identical repeats, % of tool calls | - | 3.8 | - | - | - | - |
| replies with no tool call per 100 model calls | - | 0.00 | - | - | - | - |
| failed model calls | 0 | 2 | 0 | 0 | 0 | 0 |
| tool timeouts | 0 | 0 | 0 | 0 | 0 | 0 |
| segments killed at the wall limit | 0 | 0 | 0 | 0 | 0 | 0 |
| prompt tokens at call 1, mean over segments | - | 1027 (n=24) | - | - | - | - |
| prompt tokens at call 5, mean over segments | - | 2556 (n=24) | - | - | - | - |
| prompt tokens at call 10, mean over segments | - | 5448 (n=22) | - | - | - | - |
| prompt tokens at call 20, mean over segments | - | 9477 (n=14) | - | - | - | - |
| prompt tokens at last call, mean | - | 13151 | - | - | - | - |
| max prompt tokens | - | 27614 | - | - | - | - |
| segments ending in context_length | 0 | 2 | 0 | 0 | 0 | 0 |
| calls in units that end unsolved | - | 489 (88%) | - | - | - | - |
| calls after the last new distinct action | - | 1 (0%) | - | - | - | - |

## Distribution of per-challenge solve counts

Challenges with all 2 attempts done, by number of attempts solved.

| solved of 2 | single_nocap | single | retry | restart | restart_summary | restart_nocmds |
|---|---|---|---|---|---|---|
| 0 | 0 | 9 | 0 | 0 | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | 0 | 3 | 0 | 0 | 0 | 0 |
| incomplete | 0 | 0 | 0 | 0 | 0 | 0 |

## By category

Solved units / done units (solve rate).

| category | single_nocap | single | retry | restart | restart_summary | restart_nocmds |
|---|---|---|---|---|---|---|
| crypto | - | 0/6 (0%) | - | - | - | - |
| forensics | - | 2/6 (33%) | - | - | - | - |
| misc | - | 4/4 (100%) | - | - | - | - |
| rev | - | 0/8 (0%) | - | - | - | - |

## Finish reasons (segments of done units)

| finish_reason | single_nocap | single | retry | restart | restart_summary | restart_nocmds |
|---|---|---|---|---|---|---|
| context_length | 0 | 2 | 0 | 0 | 0 | 0 |
| give_up | 0 | 4 | 0 | 0 | 0 | 0 |
| max_rounds | 0 | 12 | 0 | 0 | 0 | 0 |
| solved | 0 | 6 | 0 | 0 | 0 | 0 |

## Paired comparison against the baseline

Over challenges where both arms have at least one done unit. Difference = mean over challenges of (arm solve fraction - baseline solve fraction); 95% bootstrap interval resampling challenges (10000 draws, seed 291); exact two-sided sign test on per-challenge differences; McNemar's exact test on solved at least once. 'incomplete' counts paired challenges where either arm has fewer than all attempts done.

| arm | n | incomplete | diff [95% CI] | sign test (+/-, p) | McNemar (arm only/base only, p) |
|---|---|---|---|---|---|
| single_nocap | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| retry | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| restart | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| restart_summary | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |
| restart_nocmds | 0 | 0 | - [-, -] | 0/0, p=1 | 0/0, p=1 |

## Units to review

None.

