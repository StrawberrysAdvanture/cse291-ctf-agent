# Memory contrasts over challenges

Per-challenge means over finished units; differences in percentage points for `solved` and `surfaced`, in model calls for `calls_used`; 95% bootstrap interval over challenges (10000 draws, seed 291); exact two-sided sign test.

`surfaced`: the true flag, or its inner part of at least 6 characters, appeared in some tool output of the unit as plain text, or as hex or base64 of its UTF-8 bytes; a solved unit always counts as surfaced.

## Arms

| arm | challenges | units | solved units | units with the flag in tool output | mean calls |
|---|---|---|---|---|---|
| memory_both | 59 | 295 | 9 | 11 | 29.4 |
| memory_both_lessons_others | 59 | 295 | 7 | 11 | 29.5 |
| memory_note | 59 | 295 | 8 | 11 | 29.4 |
| memory_record | 59 | 295 | 9 | 10 | 29.3 |
| retry | 59 | 295 | 12 | 12 | 29.0 |
| retry_cases_others | 59 | 295 | 15 | 15 | 29.0 |
| retry_lessons | 59 | 295 | 9 | 10 | 29.4 |
| retry_lessons_others | 59 | 295 | 12 | 13 | 29.3 |
| single | 59 | 295 | 9 | 10 | 29.0 |

## Outcome: solved

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 59 | -0.3 | [-1.5, +0.5] | 1 / 1 | 1.000 |
| note effect: (note + both)/2 - (retry + record)/2 | 59 | -0.7 | [-1.9, +0.0] | 0 / 2 | 0.500 |
| interaction: (both - record) - (note - retry) | 59 | +1.4 | [+0.0, +3.1] | 3 / 0 | 0.250 |
| memory_both - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_both_lessons_others - single | 59 | -0.7 | [-2.4, +0.7] | 1 / 2 | 1.000 |
| memory_note - single | 59 | -0.3 | [-1.4, +0.7] | 1 / 2 | 1.000 |
| memory_record - single | 59 | +0.0 | [-1.0, +1.0] | 1 / 1 | 1.000 |
| retry - single | 59 | +1.0 | [+0.0, +2.7] | 2 / 0 | 0.500 |
| retry_cases_others - single | 59 | +2.0 | [+0.0, +5.8] | 2 / 0 | 0.500 |
| retry_lessons - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_lessons_others - single | 59 | +1.0 | [-0.7, +3.4] | 2 / 1 | 1.000 |
| memory_both - retry | 59 | -1.0 | [-2.7, +0.0] | 0 / 2 | 0.500 |
| memory_both_lessons_others - retry | 59 | -1.7 | [-4.1, +0.0] | 0 / 3 | 0.250 |
| memory_note - retry | 59 | -1.4 | [-3.1, +0.0] | 0 / 3 | 0.250 |
| memory_record - retry | 59 | -1.0 | [-2.7, +0.0] | 0 / 2 | 0.500 |
| retry_cases_others - retry | 59 | +1.0 | [-2.0, +5.1] | 1 / 1 | 1.000 |
| retry_lessons - retry | 59 | -1.0 | [-2.7, +0.0] | 0 / 2 | 0.500 |
| retry_lessons_others - retry | 59 | +0.0 | [-1.0, +1.0] | 1 / 1 | 1.000 |
| memory_both_lessons_others - memory_both | 59 | -0.7 | [-2.4, +0.7] | 1 / 2 | 1.000 |

## Outcome: surfaced

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 59 | -0.3 | [-1.0, +0.0] | 0 / 1 | 1.000 |
| note effect: (note + both)/2 - (retry + record)/2 | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| interaction: (both - record) - (note - retry) | 59 | +0.7 | [+0.0, +2.0] | 1 / 0 | 1.000 |
| memory_both - single | 59 | +0.3 | [+0.0, +1.0] | 1 / 0 | 1.000 |
| memory_both_lessons_others - single | 59 | +0.3 | [+0.0, +1.0] | 1 / 0 | 1.000 |
| memory_note - single | 59 | +0.3 | [+0.0, +1.0] | 1 / 0 | 1.000 |
| memory_record - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry - single | 59 | +0.7 | [+0.0, +2.0] | 1 / 0 | 1.000 |
| retry_cases_others - single | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| retry_lessons - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_lessons_others - single | 59 | +1.0 | [+0.0, +3.1] | 1 / 0 | 1.000 |
| memory_both - retry | 59 | -0.3 | [-1.0, +0.0] | 0 / 1 | 1.000 |
| memory_both_lessons_others - retry | 59 | -0.3 | [-1.0, +0.0] | 0 / 1 | 1.000 |
| memory_note - retry | 59 | -0.3 | [-1.0, +0.0] | 0 / 1 | 1.000 |
| memory_record - retry | 59 | -0.7 | [-2.0, +0.0] | 0 / 1 | 1.000 |
| retry_cases_others - retry | 59 | +1.0 | [-2.0, +5.1] | 1 / 1 | 1.000 |
| retry_lessons - retry | 59 | -0.7 | [-2.0, +0.0] | 0 / 1 | 1.000 |
| retry_lessons_others - retry | 59 | +0.3 | [+0.0, +1.0] | 1 / 0 | 1.000 |
| memory_both_lessons_others - memory_both | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |

## Outcome: calls_used

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 59 | +0.12 | [-0.04, +0.33] | 5 / 2 | 0.453 |
| note effect: (note + both)/2 - (retry + record)/2 | 59 | +0.25 | [+0.00, +0.61] | 6 / 1 | 0.125 |
| interaction: (both - record) - (note - retry) | 59 | -0.33 | [-0.82, +0.01] | 2 / 5 | 0.453 |
| memory_both - single | 59 | +0.35 | [+0.13, +0.67] | 17 / 0 | 0.000 |
| memory_both_lessons_others - single | 59 | +0.41 | [+0.01, +0.94] | 16 / 2 | 0.001 |
| memory_note - single | 59 | +0.40 | [+0.09, +0.80] | 16 / 2 | 0.001 |
| memory_record - single | 59 | +0.26 | [+0.12, +0.44] | 17 / 1 | 0.000 |
| retry - single | 59 | -0.02 | [-0.36, +0.24] | 14 / 3 | 0.013 |
| retry_cases_others - single | 59 | -0.08 | [-0.84, +0.39] | 16 / 2 | 0.001 |
| retry_lessons - single | 59 | +0.32 | [+0.14, +0.53] | 17 / 0 | 0.000 |
| retry_lessons_others - single | 59 | +0.24 | [-0.06, +0.56] | 16 / 1 | 0.000 |
| memory_both - retry | 59 | +0.37 | [+0.01, +0.89] | 5 / 0 | 0.062 |
| memory_both_lessons_others - retry | 59 | +0.43 | [-0.01, +1.07] | 5 / 1 | 0.219 |
| memory_note - retry | 59 | +0.42 | [-0.00, +0.98] | 5 / 1 | 0.219 |
| memory_record - retry | 59 | +0.28 | [-0.00, +0.65] | 5 / 1 | 0.219 |
| retry_cases_others - retry | 59 | -0.06 | [-0.98, +0.62] | 5 / 2 | 0.453 |
| retry_lessons - retry | 59 | +0.34 | [+0.01, +0.75] | 5 / 0 | 0.062 |
| retry_lessons_others - retry | 59 | +0.26 | [+0.01, +0.64] | 5 / 0 | 0.062 |
| memory_both_lessons_others - memory_both | 59 | +0.06 | [-0.25, +0.52] | 1 / 3 | 0.625 |
