# Memory contrasts over challenges

Per-challenge means over finished units; differences in percentage points for `solved` and `surfaced`, in model calls for `calls_used`; 95% bootstrap interval over challenges (10000 draws, seed 291); exact two-sided sign test.

`surfaced`: the true flag, or its inner part of at least 6 characters, appeared in some tool output of the unit as plain text, or as hex or base64 of its UTF-8 bytes; a solved unit always counts as surfaced.

## Arms

| arm | challenges | units | solved units | units with the flag in tool output | mean calls |
|---|---|---|---|---|---|
| memory_both | 59 | 236 | 7 | 9 | 29.4 |
| memory_both_lessons_others | 59 | 236 | 5 | 9 | 29.5 |
| memory_note | 59 | 236 | 6 | 9 | 29.5 |
| memory_record | 59 | 236 | 7 | 8 | 29.3 |
| retry | 59 | 236 | 10 | 10 | 29.0 |
| retry_cases_others | 59 | 236 | 12 | 12 | 29.0 |
| retry_lessons | 59 | 236 | 7 | 8 | 29.4 |
| retry_lessons_others | 59 | 236 | 10 | 11 | 29.3 |
| single | 59 | 236 | 7 | 8 | 29.0 |

## Outcome: solved

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 59 | -0.4 | [-1.9, +0.6] | 1 / 1 | 1.000 |
| note effect: (note + both)/2 - (retry + record)/2 | 59 | -0.8 | [-2.3, +0.0] | 0 / 2 | 0.500 |
| interaction: (both - record) - (note - retry) | 59 | +1.7 | [+0.0, +3.8] | 3 / 0 | 0.250 |
| memory_both - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_both_lessons_others - single | 59 | -0.8 | [-3.0, +0.8] | 1 / 2 | 1.000 |
| memory_note - single | 59 | -0.4 | [-1.7, +0.8] | 1 / 2 | 1.000 |
| memory_record - single | 59 | +0.0 | [-1.3, +1.3] | 1 / 1 | 1.000 |
| retry - single | 59 | +1.3 | [+0.0, +3.4] | 2 / 0 | 0.500 |
| retry_cases_others - single | 59 | +2.1 | [+0.0, +5.9] | 2 / 0 | 0.500 |
| retry_lessons - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_lessons_others - single | 59 | +1.3 | [-0.8, +4.2] | 2 / 1 | 1.000 |
| memory_both - retry | 59 | -1.3 | [-3.4, +0.0] | 0 / 2 | 0.500 |
| memory_both_lessons_others - retry | 59 | -2.1 | [-5.1, +0.0] | 0 / 3 | 0.250 |
| memory_note - retry | 59 | -1.7 | [-3.8, +0.0] | 0 / 3 | 0.250 |
| memory_record - retry | 59 | -1.3 | [-3.4, +0.0] | 0 / 2 | 0.500 |
| retry_cases_others - retry | 59 | +0.8 | [-2.5, +5.1] | 1 / 1 | 1.000 |
| retry_lessons - retry | 59 | -1.3 | [-3.4, +0.0] | 0 / 2 | 0.500 |
| retry_lessons_others - retry | 59 | +0.0 | [-1.3, +1.3] | 1 / 1 | 1.000 |
| memory_both_lessons_others - memory_both | 59 | -0.8 | [-3.0, +0.8] | 1 / 2 | 1.000 |

## Outcome: surfaced

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 59 | -0.4 | [-1.3, +0.0] | 0 / 1 | 1.000 |
| note effect: (note + both)/2 - (retry + record)/2 | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| interaction: (both - record) - (note - retry) | 59 | +0.8 | [+0.0, +2.5] | 1 / 0 | 1.000 |
| memory_both - single | 59 | +0.4 | [+0.0, +1.3] | 1 / 0 | 1.000 |
| memory_both_lessons_others - single | 59 | +0.4 | [+0.0, +1.3] | 1 / 0 | 1.000 |
| memory_note - single | 59 | +0.4 | [+0.0, +1.3] | 1 / 0 | 1.000 |
| memory_record - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry - single | 59 | +0.8 | [+0.0, +2.5] | 1 / 0 | 1.000 |
| retry_cases_others - single | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| retry_lessons - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_lessons_others - single | 59 | +1.3 | [+0.0, +3.8] | 1 / 0 | 1.000 |
| memory_both - retry | 59 | -0.4 | [-1.3, +0.0] | 0 / 1 | 1.000 |
| memory_both_lessons_others - retry | 59 | -0.4 | [-1.3, +0.0] | 0 / 1 | 1.000 |
| memory_note - retry | 59 | -0.4 | [-1.3, +0.0] | 0 / 1 | 1.000 |
| memory_record - retry | 59 | -0.8 | [-2.5, +0.0] | 0 / 1 | 1.000 |
| retry_cases_others - retry | 59 | +0.8 | [-2.5, +5.1] | 1 / 1 | 1.000 |
| retry_lessons - retry | 59 | -0.8 | [-2.5, +0.0] | 0 / 1 | 1.000 |
| retry_lessons_others - retry | 59 | +0.4 | [+0.0, +1.3] | 1 / 0 | 1.000 |
| memory_both_lessons_others - memory_both | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |

## Outcome: calls_used

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 59 | +0.09 | [-0.07, +0.31] | 5 / 1 | 0.219 |
| note effect: (note + both)/2 - (retry + record)/2 | 59 | +0.29 | [-0.00, +0.71] | 5 / 1 | 0.219 |
| interaction: (both - record) - (note - retry) | 59 | -0.52 | [-1.24, +0.00] | 1 / 5 | 0.219 |
| memory_both - single | 59 | +0.31 | [+0.13, +0.54] | 16 / 0 | 0.000 |
| memory_both_lessons_others - single | 59 | +0.46 | [-0.00, +1.06] | 15 / 2 | 0.002 |
| memory_note - single | 59 | +0.48 | [+0.09, +0.99] | 15 / 2 | 0.002 |
| memory_record - single | 59 | +0.29 | [+0.11, +0.52] | 15 / 1 | 0.001 |
| retry - single | 59 | -0.06 | [-0.50, +0.28] | 13 / 4 | 0.049 |
| retry_cases_others - single | 59 | +0.00 | [-0.72, +0.48] | 15 / 2 | 0.002 |
| retry_lessons - single | 59 | +0.36 | [+0.16, +0.61] | 16 / 0 | 0.000 |
| retry_lessons_others - single | 59 | +0.24 | [-0.11, +0.58] | 15 / 1 | 0.001 |
| memory_both - retry | 59 | +0.38 | [+0.01, +0.90] | 5 / 0 | 0.062 |
| memory_both_lessons_others - retry | 59 | +0.53 | [-0.01, +1.28] | 5 / 1 | 0.219 |
| memory_note - retry | 59 | +0.55 | [-0.00, +1.29] | 5 / 1 | 0.219 |
| memory_record - retry | 59 | +0.35 | [+0.01, +0.78] | 5 / 0 | 0.062 |
| retry_cases_others - retry | 59 | +0.06 | [-0.84, +0.84] | 5 / 2 | 0.453 |
| retry_lessons - retry | 59 | +0.42 | [+0.01, +0.94] | 5 / 0 | 0.062 |
| retry_lessons_others - retry | 59 | +0.30 | [+0.01, +0.71] | 5 / 0 | 0.062 |
| memory_both_lessons_others - memory_both | 59 | +0.15 | [-0.24, +0.67] | 2 / 2 | 1.000 |
