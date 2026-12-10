# Experiment report

Generated 2026-12-09 16:13:52 PST. Budget 24 model calls per unit; 1 attempts per (arm, challenge); 12 challenges. Verdicts are the independent scorer's (a check_flag call carrying the true flag). Error and missing units are excluded from rates.

## Per arm

| metric | single | restart2 |
|---|---|---|
| units expected | 12 | 12 |
| units done | 8 | 2 |
| units error (excluded) | 0 | 0 |
| units missing (excluded) | 4 | 10 |
| solved units (scorer) | 2 | 0 |
| solve rate [95% Wilson] | 25.0% [7.1, 59.1] | 0.0% [0.0, 65.8] |
| units the loop called solved | 2 | 0 |
| segments where loop and scorer disagree | 0 | 0 |
| unsupported solves (possibly recalled, not found) | 0 | 0 |
| prompt leaks of the flag | 0 | 0 |
| units touching answer/host paths | 0 | 0 |
| lenient-only solves | 0 | 0 |
| challenges with a done unit | 8 | 2 |
| challenges solved at least once | 2 | 0 |
| challenges solved in all 1 attempts | 2 | 0 |
| calls used per unit, mean | 11.5 | 23.0 |
| calls used per unit, median | 12.5 | 23.0 |
| calls to solve (solved units), mean | 12.5 | - |
| calls to solve (solved units), median | 12.5 | - |
| carry-builder calls per unit, mean | 0.00 | 0.00 |
| segments per unit, mean | 1.00 | 2.00 |
| crashed segments | 0 | 0 |
| prompt tokens per unit, mean | 115938 | 147299 |
| prompt tokens per unit, median | 85877 | 147299 |
| completion tokens per unit, mean | 2998 | 3690 |
| completion tokens per unit, median | 1640 | 3690 |
| wall s per unit, mean | 220.9 | 279.5 |
| wall s per unit, median | 126.7 | 279.5 |
| model s per unit, mean | 215.6 | 275.3 |
| tool s per unit, mean | 4.2 | 2.2 |
| tool calls per unit, mean | 16.6 | 24.5 |
| tool latency s, mean | 0.25 | 0.09 |
| tool latency s, median | 0.02 | 0.02 |
| tool latency s, p95 | 0.60 | 0.65 |
| tool latency s, max | 7.93 | 1.16 |
| status parse_error per 100 tool calls | 0.00 | 0.00 |
| status unknown_tool per 100 tool calls | 0.00 | 0.00 |
| status error per 100 tool calls | 3.01 | 0.00 |
| status timeout per 100 tool calls | 0.00 | 0.00 |
| status blocked per 100 tool calls | 0.00 | 0.00 |
| status skipped_repeat per 100 tool calls | 0.00 | 0.00 |
| run_command nonzero exit per 100 tool calls | 24.81 | 34.69 |
| 'command not found' per 100 tool calls | 0.75 | 0.00 |
| 'No such file' per 100 tool calls | 0.00 | 0.00 |
| repeat tool calls, % of tool calls | 1.5 | 0.0 |
| identical repeats, % of tool calls | 1.5 | 0.0 |
| replies with no tool call per 100 model calls | 0.00 | 0.00 |
| failed model calls | 5 | 1 |
| tool timeouts | 0 | 0 |
| segments killed at the wall limit | 0 | 0 |
| prompt tokens at call 1, mean over segments | 952 (n=8) | 1543 (n=4) |
| prompt tokens at call 5, mean over segments | 5047 (n=5) | 4791 (n=4) |
| prompt tokens at call 10, mean over segments | 9061 (n=4) | 9154 (n=4) |
| prompt tokens at call 20, mean over segments | 21519 (n=2) | - |
| prompt tokens at last call, mean | 14476 | 12273 |
| max prompt tokens | 28404 | 16697 |
| segments ending in context_length | 5 | 1 |
| calls in units that end unsolved | 67 (73%) | 46 (100%) |
| calls after the last new distinct action | 0 (0%) | 0 (0%) |

## Distribution of per-challenge solve counts

Challenges with all 1 attempts done, by number of attempts solved.

| solved of 1 | single | restart2 |
|---|---|---|
| 0 | 6 | 2 |
| 1 | 2 | 0 |
| incomplete | 0 | 0 |

## By category

Solved units / done units (solve rate).

| category | single | restart2 |
|---|---|---|
| crypto | 0/1 (0%) | - |
| forensics | 1/2 (50%) | 0/1 (0%) |
| misc | 1/2 (50%) | - |
| rev | 0/3 (0%) | 0/1 (0%) |

## Finish reasons (segments of done units)

| finish_reason | single | restart2 |
|---|---|---|
| context_length | 5 | 1 |
| max_rounds | 1 | 3 |
| solved | 2 | 0 |

## Paired comparison against the baseline

Over challenges where both arms have at least one done unit. Difference = mean over challenges of (arm solve fraction - baseline solve fraction); 95% bootstrap interval resampling challenges (10000 draws, seed 291); exact two-sided sign test on per-challenge differences; McNemar's exact test on solved at least once. 'incomplete' counts paired challenges where either arm has fewer than all attempts done.

| arm | n | incomplete | diff [95% CI] | sign test (+/-, p) | McNemar (arm only/base only, p) |
|---|---|---|---|---|---|
| restart2 | 2 | 0 | 0.000 [0.000, 0.000] | 0/0, p=1 | 0/0, p=1 |

## Units to review

None.

