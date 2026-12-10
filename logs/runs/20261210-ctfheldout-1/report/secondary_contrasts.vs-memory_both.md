# Secondary outcomes without a contrast in the bundle: each arm against `memory_both`, over challenges

The methods draft names five secondary outcomes; report/factorial.md gives contrasts for two (flag in tool output, calls used); this file gives the other three (work redone in later segments, rejected flags resubmitted, replies without a tool call), computed after the run by secondary_contrasts.py from `memory/memory_transfers.csv` and `report/units.csv` with the bundle's own contrast method (experiments/factorial.py, experiments/process.py). The bundle gives these three as per-arm shares without intervals (memory/memory_summary.md, report/toolless.md). The last table adds the calls after the last new distinct action (after_last_new), which the design written before the launch names as a secondary outcome and the bundle gives per arm only (report/summary.md).

Method: for every arm and challenge an outcome is a ratio of sums over the arm's restarts (memory_transfers.csv) or its units with status done (report/units.csv) on that challenge (all attempts pooled), times 100; a challenge has no value for an arm when the denominator is zero. A contrast is the mean over the challenges where both arms have a value (n) of (arm - base), in percentage points, with a 95% percentile bootstrap interval (challenges resampled, 10000 draws, seed 291), the challenges where the arm is higher / lower, and the exact two-sided sign test (ties dropped). A difference whose interval includes zero cannot be told apart from zero.

Input: 4589 restart rows (one per later segment with a log), 4589 used in the contrasts, 59 challenges. Units file `memory/memory_units.csv`: 2655 units; restart rows of units not done (excluded from the contrasts): 0.
Arms without restart rows, left out of the four restart outcomes: single.
Report units file `report/units.csv`: 2655 units, 2655 with status done, used for no_tool_replies and after_last_new.

## Per arm

Pooled over every restart row of the file, as memory/memory_summary.md counts them: share (numerator/denominator).

| arm | restarts | restarts in contrasts | redone | redone_first5 | no_new_command | resubmitted |
|---|---|---|---|---|---|---|
| memory_both | 577 | 577 | 29.2% (738/2529) | 33.0% (658/1993) | 22.2% (128/577) | 28.2% (33/117) |
| memory_both_lessons_others | 578 | 578 | 28.8% (738/2566) | 32.5% (634/1952) | 24.4% (141/578) | 10.6% (19/179) |
| memory_note | 577 | 577 | 25.9% (722/2792) | 29.1% (612/2103) | 19.1% (110/577) | 18.8% (22/117) |
| memory_record | 575 | 575 | 34.1% (953/2792) | 39.9% (801/2006) | 26.3% (151/575) | 21.1% (20/95) |
| retry | 567 | 567 | 18.0% (594/3292) | 23.5% (531/2255) | 11.3% (64/567) | 4.9% (6/123) |
| retry_cases_others | 567 | 567 | 26.2% (929/3548) | 36.0% (872/2425) | 9.9% (56/567) | 5.2% (9/173) |
| retry_lessons | 574 | 574 | 25.5% (932/3657) | 33.6% (832/2474) | 7.3% (42/574) | 11.9% (13/109) |
| retry_lessons_others | 574 | 574 | 29.2% (989/3384) | 38.8% (919/2366) | 12.9% (74/574) | 3.5% (4/113) |

Replies without a tool call, pooled over each arm's units with status done in report/units.csv: share (no_tool_call_replies / (calls_used - carry_calls)). Calls after the last new distinct action, pooled the same way: share (calls_after_last_new_action / (calls_used - carry_calls)).

| arm | done units | no_tool_replies | after_last_new |
|---|---|---|---|
| memory_both | 295 | 32.2% (2607/8095) | 33.2% (2689/8095) |
| memory_both_lessons_others | 295 | 29.3% (2378/8112) | 32.2% (2609/8112) |
| memory_note | 295 | 31.2% (2527/8109) | 33.0% (2678/8109) |
| memory_record | 295 | 30.7% (2658/8647) | 33.5% (2897/8647) |
| retry | 295 | 26.1% (2234/8563) | 30.9% (2649/8563) |
| retry_cases_others | 295 | 22.0% (1878/8545) | 26.1% (2226/8545) |
| retry_lessons | 295 | 23.2% (2012/8662) | 27.0% (2339/8662) |
| retry_lessons_others | 295 | 25.8% (2227/8640) | 28.0% (2419/8640) |
| single | 295 | 47.8% (4092/8569) | 61.1% (5239/8569) |

## Contrasts: redone

run_command calls in later segments whose command (whitespace collapsed, exact match) ran in an earlier segment of the same unit, per 100 run_command calls in later segments (memory_summary.md row 1a).
Challenges with a value (nonzero denominator), of 59: memory_both 59, memory_both_lessons_others 59, memory_note 59, memory_record 59, retry 57, retry_cases_others 59, retry_lessons 59, retry_lessons_others 59.

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| memory_both_lessons_others - memory_both | 59 | -1.84 | [-6.38, +2.63] | 27 / 32 | 0.603 |
| memory_note - memory_both | 59 | -3.79 | [-8.32, +0.79] | 25 / 34 | 0.298 |
| memory_record - memory_both | 59 | +4.99 | [+0.41, +9.58] | 36 / 22 | 0.087 |
| retry - memory_both | 57 | -12.22 | [-17.32, -7.17] | 17 / 40 | 0.003 |
| retry_cases_others - memory_both | 59 | -2.40 | [-6.59, +2.02] | 27 / 32 | 0.603 |
| retry_lessons - memory_both | 59 | -2.48 | [-7.33, +2.35] | 28 / 31 | 0.795 |
| retry_lessons_others - memory_both | 59 | +1.99 | [-3.38, +7.18] | 32 / 27 | 0.603 |

## Contrasts: redone_first5

the same over the first 5 run_command calls of each later segment (row 1b).
Challenges with a value (nonzero denominator), of 59: memory_both 59, memory_both_lessons_others 59, memory_note 59, memory_record 59, retry 57, retry_cases_others 59, retry_lessons 59, retry_lessons_others 59.

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| memory_both_lessons_others - memory_both | 59 | -1.72 | [-6.21, +2.75] | 28 / 29 | 1.000 |
| memory_note - memory_both | 59 | -4.31 | [-8.67, +0.16] | 26 / 33 | 0.435 |
| memory_record - memory_both | 59 | +6.81 | [+2.05, +11.50] | 40 / 19 | 0.009 |
| retry - memory_both | 57 | -10.70 | [-16.19, -5.15] | 17 / 40 | 0.003 |
| retry_cases_others - memory_both | 59 | +3.49 | [-1.11, +8.32] | 33 / 25 | 0.358 |
| retry_lessons - memory_both | 59 | +1.35 | [-3.59, +6.24] | 34 / 25 | 0.298 |
| retry_lessons_others - memory_both | 59 | +6.42 | [+0.69, +11.96] | 40 / 19 | 0.009 |

## Contrasts: no_new_command

later segments that ran no command not run in an earlier segment of the same unit, including segments that ran no command at all, per 100 later segments (row 1d).
Challenges with a value (nonzero denominator), of 59: memory_both 59, memory_both_lessons_others 59, memory_note 59, memory_record 59, retry 57, retry_cases_others 59, retry_lessons 59, retry_lessons_others 59.

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| memory_both_lessons_others - memory_both | 59 | +2.97 | [-2.29, +8.05] | 27 / 16 | 0.126 |
| memory_note - memory_both | 59 | -2.78 | [-8.31, +2.63] | 22 / 25 | 0.771 |
| memory_record - memory_both | 59 | +4.69 | [-0.17, +9.49] | 28 / 14 | 0.044 |
| retry - memory_both | 57 | -11.23 | [-16.32, -6.32] | 6 / 34 | 0.000 |
| retry_cases_others - memory_both | 59 | -11.95 | [-16.44, -7.37] | 8 / 37 | 0.000 |
| retry_lessons - memory_both | 59 | -12.54 | [-18.64, -5.93] | 7 / 43 | 0.000 |
| retry_lessons_others - memory_both | 59 | -8.81 | [-13.64, -3.98] | 10 / 32 | 0.001 |

## Contrasts: resubmitted

check_flag calls in later segments whose exact flag string an earlier segment of the same unit submitted and the checker rejected, per 100 check_flag calls in later segments (row 2).
Challenges with a value (nonzero denominator), of 59: memory_both 17, memory_both_lessons_others 22, memory_note 22, memory_record 20, retry 27, retry_cases_others 30, retry_lessons 21, retry_lessons_others 24.

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| memory_both_lessons_others - memory_both | 13 | -13.84 | [-22.67, -5.89] | 0 / 8 | 0.008 |
| memory_note - memory_both | 11 | +8.24 | [-12.40, +31.68] | 4 / 3 | 1.000 |
| memory_record - memory_both | 9 | -6.39 | [-30.03, +16.36] | 3 / 3 | 1.000 |
| retry - memory_both | 11 | -21.04 | [-34.66, -8.79] | 0 / 7 | 0.016 |
| retry_cases_others - memory_both | 15 | -16.14 | [-24.19, -8.54] | 0 / 9 | 0.004 |
| retry_lessons - memory_both | 13 | -13.32 | [-19.88, -7.09] | 0 / 9 | 0.004 |
| retry_lessons_others - memory_both | 13 | -14.10 | [-26.18, -4.58] | 0 / 6 | 0.031 |

## Contrasts: no_tool_replies

replies without a tool call per 100 model calls of the solver: report/units.csv no_tool_call_replies / (calls_used - carry_calls), the calls that wrote notes taken out, over an arm's units with status done (experiments/process.py no_tool_replies; report/toolless.md 'without a tool call' / 'replies').
Challenges with a value (nonzero denominator), of 59: memory_both 59, memory_both_lessons_others 59, memory_note 59, memory_record 59, retry 59, retry_cases_others 59, retry_lessons 59, retry_lessons_others 59, single 59.

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| memory_both_lessons_others - memory_both | 59 | -2.73 | [-5.40, -0.04] | 24 / 33 | 0.289 |
| memory_note - memory_both | 59 | -1.01 | [-3.60, +1.58] | 25 / 33 | 0.358 |
| memory_record - memory_both | 59 | -1.32 | [-4.16, +1.50] | 27 / 31 | 0.694 |
| retry - memory_both | 59 | -6.44 | [-9.21, -3.54] | 14 / 45 | 0.000 |
| retry_cases_others - memory_both | 59 | -10.03 | [-12.92, -6.99] | 10 / 49 | 0.000 |
| retry_lessons - memory_both | 59 | -8.67 | [-11.28, -6.07] | 11 / 48 | 0.000 |
| retry_lessons_others - memory_both | 59 | -6.14 | [-9.78, -2.39] | 16 / 43 | 0.001 |
| single - memory_both | 59 | +14.81 | [+10.99, +18.55] | 50 / 9 | 0.000 |

## Contrasts: after_last_new

model calls after the last new distinct action per 100 model calls: report/units.csv calls_after_last_new_action / (calls_used - carry_calls) over an arm's units with status done, the calls that wrote notes taken out, as the row 'calls after the last new distinct action' of report/summary.md pools it (an action is a tool name with its arguments; experiments/metrics.py).
Challenges with a value (nonzero denominator), of 59: memory_both 59, memory_both_lessons_others 59, memory_note 59, memory_record 59, retry 59, retry_cases_others 59, retry_lessons 59, retry_lessons_others 59, single 59.

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| memory_both_lessons_others - memory_both | 59 | -0.74 | [-3.61, +2.12] | 26 / 32 | 0.512 |
| memory_note - memory_both | 59 | -0.03 | [-3.39, +3.32] | 33 / 25 | 0.358 |
| memory_record - memory_both | 59 | +0.47 | [-2.61, +3.53] | 28 / 31 | 0.795 |
| retry - memory_both | 59 | -2.79 | [-5.75, +0.31] | 21 / 38 | 0.036 |
| retry_cases_others - memory_both | 59 | -6.98 | [-10.23, -3.68] | 14 / 45 | 0.000 |
| retry_lessons - memory_both | 59 | -5.75 | [-8.81, -2.54] | 18 / 41 | 0.004 |
| retry_lessons_others - memory_both | 59 | -4.74 | [-8.07, -1.31] | 17 / 42 | 0.002 |
| single - memory_both | 59 | +27.23 | [+23.38, +30.97] | 56 / 3 | 0.000 |
