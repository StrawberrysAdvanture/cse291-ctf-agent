# Memory contrasts over challenges

Per-challenge means over finished units; differences in percentage points for `solved` and `surfaced`, in model calls for `calls_used`; 95% bootstrap interval over challenges (10000 draws, seed 291); exact two-sided sign test.

`surfaced`: the true flag, or its inner part of at least 6 characters, appeared in some tool output of the unit as plain text, or as hex or base64 of its UTF-8 bytes; a solved unit always counts as surfaced.

## Arms

| arm | challenges | units | solved units | units with the flag in tool output | mean calls |
|---|---|---|---|---|---|
| memory_both | 59 | 177 | 5 | 6 | 29.4 |
| memory_both_lessons_others | 59 | 177 | 5 | 7 | 29.3 |
| memory_note | 59 | 177 | 4 | 7 | 29.6 |
| memory_record | 59 | 177 | 6 | 6 | 29.2 |
| retry | 59 | 177 | 7 | 7 | 29.0 |
| retry_cases_others | 59 | 177 | 9 | 9 | 29.1 |
| retry_lessons | 59 | 177 | 5 | 6 | 29.5 |
| retry_lessons_others | 59 | 177 | 9 | 9 | 29.1 |
| single | 59 | 177 | 5 | 6 | 29.0 |

## Outcome: solved

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 59 | -0.0 | [-1.4, +1.1] | 2 / 1 | 1.000 |
| note effect: (note + both)/2 - (retry + record)/2 | 59 | -1.1 | [-3.1, +0.0] | 0 / 2 | 0.500 |
| interaction: (both - record) - (note - retry) | 59 | +1.1 | [+0.0, +2.8] | 2 / 0 | 0.500 |
| memory_both - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_both_lessons_others - single | 59 | -0.0 | [-1.7, +1.7] | 1 / 1 | 1.000 |
| memory_note - single | 59 | -0.6 | [-2.3, +1.1] | 1 / 2 | 1.000 |
| memory_record - single | 59 | +0.6 | [+0.0, +1.7] | 1 / 0 | 1.000 |
| retry - single | 59 | +1.1 | [+0.0, +2.8] | 2 / 0 | 0.500 |
| retry_cases_others - single | 59 | +2.3 | [+0.0, +6.2] | 2 / 0 | 0.500 |
| retry_lessons - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_lessons_others - single | 59 | +2.3 | [+0.0, +6.2] | 2 / 0 | 0.500 |
| memory_both - retry | 59 | -1.1 | [-2.8, +0.0] | 0 / 2 | 0.500 |
| memory_both_lessons_others - retry | 59 | -1.1 | [-2.8, +0.0] | 0 / 2 | 0.500 |
| memory_note - retry | 59 | -1.7 | [-4.5, +0.0] | 0 / 2 | 0.500 |
| memory_record - retry | 59 | -0.6 | [-1.7, +0.0] | 0 / 1 | 1.000 |
| retry_cases_others - retry | 59 | +1.1 | [-1.7, +5.1] | 1 / 1 | 1.000 |
| retry_lessons - retry | 59 | -1.1 | [-2.8, +0.0] | 0 / 2 | 0.500 |
| retry_lessons_others - retry | 59 | +1.1 | [+0.0, +3.4] | 1 / 0 | 1.000 |
| memory_both_lessons_others - memory_both | 59 | -0.0 | [-1.7, +1.7] | 1 / 1 | 1.000 |

## Outcome: surfaced

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 59 | -0.6 | [-1.7, +0.0] | 0 / 1 | 1.000 |
| note effect: (note + both)/2 - (retry + record)/2 | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| interaction: (both - record) - (note - retry) | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_both - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_both_lessons_others - single | 59 | +0.6 | [+0.0, +1.7] | 1 / 0 | 1.000 |
| memory_note - single | 59 | +0.6 | [+0.0, +1.7] | 1 / 0 | 1.000 |
| memory_record - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry - single | 59 | +0.6 | [+0.0, +1.7] | 1 / 0 | 1.000 |
| retry_cases_others - single | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| retry_lessons - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_lessons_others - single | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| memory_both - retry | 59 | -0.6 | [-1.7, +0.0] | 0 / 1 | 1.000 |
| memory_both_lessons_others - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_note - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_record - retry | 59 | -0.6 | [-1.7, +0.0] | 0 / 1 | 1.000 |
| retry_cases_others - retry | 59 | +1.1 | [-1.7, +5.1] | 1 / 1 | 1.000 |
| retry_lessons - retry | 59 | -0.6 | [-1.7, +0.0] | 0 / 1 | 1.000 |
| retry_lessons_others - retry | 59 | +1.1 | [+0.0, +3.4] | 1 / 0 | 1.000 |
| memory_both_lessons_others - memory_both | 59 | +0.6 | [+0.0, +1.7] | 1 / 0 | 1.000 |

## Outcome: calls_used

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 59 | +0.07 | [-0.18, +0.33] | 5 / 1 | 0.219 |
| note effect: (note + both)/2 - (retry + record)/2 | 59 | +0.41 | [-0.01, +1.01] | 5 / 1 | 0.219 |
| interaction: (both - record) - (note - retry) | 59 | -0.41 | [-0.98, +0.01] | 1 / 5 | 0.219 |
| memory_both - single | 59 | +0.40 | [+0.16, +0.69] | 15 / 0 | 0.000 |
| memory_both_lessons_others - single | 59 | +0.29 | [-0.13, +0.73] | 14 / 2 | 0.004 |
| memory_note - single | 59 | +0.53 | [+0.10, +1.08] | 14 / 2 | 0.004 |
| memory_record - single | 59 | +0.20 | [-0.04, +0.46] | 13 / 2 | 0.007 |
| retry - single | 59 | -0.08 | [-0.61, +0.35] | 12 / 4 | 0.077 |
| retry_cases_others - single | 59 | +0.01 | [-0.62, +0.43] | 13 / 3 | 0.021 |
| retry_lessons - single | 59 | +0.41 | [+0.17, +0.71] | 15 / 0 | 0.000 |
| retry_lessons_others - single | 59 | +0.10 | [-0.31, +0.44] | 12 / 2 | 0.013 |
| memory_both - retry | 59 | +0.48 | [+0.02, +1.15] | 5 / 0 | 0.062 |
| memory_both_lessons_others - retry | 59 | +0.37 | [-0.04, +0.95] | 4 / 1 | 0.375 |
| memory_note - retry | 59 | +0.61 | [-0.01, +1.50] | 5 / 1 | 0.219 |
| memory_record - retry | 59 | +0.28 | [-0.00, +0.68] | 4 / 1 | 0.375 |
| retry_cases_others - retry | 59 | +0.08 | [-0.76, +0.80] | 5 / 2 | 0.453 |
| retry_lessons - retry | 59 | +0.49 | [+0.02, +1.08] | 5 / 0 | 0.062 |
| retry_lessons_others - retry | 59 | +0.18 | [-0.04, +0.53] | 4 / 1 | 0.375 |
| memory_both_lessons_others - memory_both | 59 | -0.11 | [-0.49, +0.25] | 1 / 3 | 0.625 |
