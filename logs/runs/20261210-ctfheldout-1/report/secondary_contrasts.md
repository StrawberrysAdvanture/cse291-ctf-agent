# Secondary outcomes without a contrast in the bundle: each arm against `retry`, over challenges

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
| memory_both - retry | 57 | +12.22 | [+7.17, +17.32] | 40 / 17 | 0.003 |
| memory_both_lessons_others - retry | 57 | +10.34 | [+5.85, +14.84] | 41 / 16 | 0.001 |
| memory_note - retry | 57 | +7.93 | [+3.97, +11.92] | 46 / 11 | 0.000 |
| memory_record - retry | 57 | +16.68 | [+11.76, +21.53] | 47 / 8 | 0.000 |
| retry_cases_others - retry | 57 | +9.63 | [+6.03, +13.12] | 45 / 12 | 0.000 |
| retry_lessons - retry | 57 | +8.89 | [+5.36, +12.47] | 40 / 17 | 0.003 |
| retry_lessons_others - retry | 57 | +14.12 | [+9.58, +18.73] | 44 / 13 | 0.000 |

## Contrasts: redone_first5

the same over the first 5 run_command calls of each later segment (row 1b).
Challenges with a value (nonzero denominator), of 59: memory_both 59, memory_both_lessons_others 59, memory_note 59, memory_record 59, retry 57, retry_cases_others 59, retry_lessons 59, retry_lessons_others 59.

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| memory_both - retry | 57 | +10.70 | [+5.15, +16.19] | 40 / 17 | 0.003 |
| memory_both_lessons_others - retry | 57 | +8.95 | [+3.79, +13.94] | 38 / 19 | 0.016 |
| memory_note - retry | 57 | +5.97 | [+1.61, +10.20] | 41 / 16 | 0.001 |
| memory_record - retry | 57 | +17.14 | [+11.57, +22.55] | 46 / 8 | 0.000 |
| retry_cases_others - retry | 57 | +14.22 | [+10.00, +18.36] | 46 / 11 | 0.000 |
| retry_lessons - retry | 57 | +11.18 | [+7.00, +15.40] | 41 / 16 | 0.001 |
| retry_lessons_others - retry | 57 | +17.21 | [+12.05, +22.30] | 44 / 13 | 0.000 |

## Contrasts: no_new_command

later segments that ran no command not run in an earlier segment of the same unit, including segments that ran no command at all, per 100 later segments (row 1d).
Challenges with a value (nonzero denominator), of 59: memory_both 59, memory_both_lessons_others 59, memory_note 59, memory_record 59, retry 57, retry_cases_others 59, retry_lessons 59, retry_lessons_others 59.

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| memory_both - retry | 57 | +11.23 | [+6.32, +16.32] | 34 / 6 | 0.000 |
| memory_both_lessons_others - retry | 57 | +12.89 | [+8.16, +17.89] | 34 / 8 | 0.000 |
| memory_note - retry | 57 | +7.91 | [+3.86, +12.11] | 29 / 9 | 0.002 |
| memory_record - retry | 57 | +14.91 | [+10.35, +19.47] | 39 / 3 | 0.000 |
| retry_cases_others - retry | 57 | -1.58 | [-5.96, +2.63] | 16 / 19 | 0.736 |
| retry_lessons - retry | 57 | -4.39 | [-8.42, -0.70] | 9 / 20 | 0.061 |
| retry_lessons_others - retry | 57 | +1.67 | [-2.19, +5.96] | 20 / 15 | 0.500 |

## Contrasts: resubmitted

check_flag calls in later segments whose exact flag string an earlier segment of the same unit submitted and the checker rejected, per 100 check_flag calls in later segments (row 2).
Challenges with a value (nonzero denominator), of 59: memory_both 17, memory_both_lessons_others 22, memory_note 22, memory_record 20, retry 27, retry_cases_others 30, retry_lessons 21, retry_lessons_others 24.

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| memory_both - retry | 11 | +21.04 | [+8.79, +34.66] | 7 / 0 | 0.016 |
| memory_both_lessons_others - retry | 13 | -3.48 | [-21.92, +9.83] | 3 / 2 | 1.000 |
| memory_note - retry | 15 | +15.41 | [-5.58, +36.15] | 7 / 1 | 0.070 |
| memory_record - retry | 14 | +12.56 | [+1.19, +25.55] | 4 / 1 | 0.375 |
| retry_cases_others - retry | 18 | -1.94 | [-15.62, +8.08] | 3 / 2 | 1.000 |
| retry_lessons - retry | 15 | +0.79 | [-17.33, +16.02] | 4 / 2 | 0.688 |
| retry_lessons_others - retry | 14 | -4.14 | [-20.98, +7.14] | 2 / 2 | 1.000 |

## Contrasts: no_tool_replies

replies without a tool call per 100 model calls of the solver: report/units.csv no_tool_call_replies / (calls_used - carry_calls), the calls that wrote notes taken out, over an arm's units with status done (experiments/process.py no_tool_replies; report/toolless.md 'without a tool call' / 'replies').
Challenges with a value (nonzero denominator), of 59: memory_both 59, memory_both_lessons_others 59, memory_note 59, memory_record 59, retry 59, retry_cases_others 59, retry_lessons 59, retry_lessons_others 59, single 59.

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| memory_both - retry | 59 | +6.44 | [+3.54, +9.21] | 45 / 14 | 0.000 |
| memory_both_lessons_others - retry | 59 | +3.70 | [+0.49, +7.00] | 33 / 26 | 0.435 |
| memory_note - retry | 59 | +5.43 | [+2.97, +7.93] | 40 / 19 | 0.009 |
| memory_record - retry | 59 | +5.12 | [+2.30, +8.07] | 38 / 20 | 0.025 |
| retry_cases_others - retry | 59 | -3.59 | [-7.00, +0.06] | 19 / 40 | 0.009 |
| retry_lessons - retry | 59 | -2.23 | [-5.41, +0.95] | 25 / 33 | 0.358 |
| retry_lessons_others - retry | 59 | +0.30 | [-3.62, +4.48] | 23 / 35 | 0.148 |
| single - retry | 59 | +21.24 | [+17.76, +24.68] | 54 / 4 | 0.000 |

## Contrasts: after_last_new

model calls after the last new distinct action per 100 model calls: report/units.csv calls_after_last_new_action / (calls_used - carry_calls) over an arm's units with status done, the calls that wrote notes taken out, as the row 'calls after the last new distinct action' of report/summary.md pools it (an action is a tool name with its arguments; experiments/metrics.py).
Challenges with a value (nonzero denominator), of 59: memory_both 59, memory_both_lessons_others 59, memory_note 59, memory_record 59, retry 59, retry_cases_others 59, retry_lessons 59, retry_lessons_others 59, single 59.

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| memory_both - retry | 59 | +2.79 | [-0.31, +5.75] | 38 / 21 | 0.036 |
| memory_both_lessons_others - retry | 59 | +2.04 | [-1.24, +5.39] | 35 / 24 | 0.193 |
| memory_note - retry | 59 | +2.76 | [-0.11, +5.69] | 34 / 25 | 0.298 |
| memory_record - retry | 59 | +3.26 | [+0.35, +6.26] | 35 / 24 | 0.193 |
| retry_cases_others - retry | 59 | -4.19 | [-7.47, -0.75] | 22 / 36 | 0.087 |
| retry_lessons - retry | 59 | -2.96 | [-6.09, +0.17] | 22 / 35 | 0.111 |
| retry_lessons_others - retry | 59 | -1.95 | [-5.36, +1.72] | 20 / 38 | 0.025 |
| single - retry | 59 | +30.02 | [+26.03, +33.74] | 55 / 3 | 0.000 |
