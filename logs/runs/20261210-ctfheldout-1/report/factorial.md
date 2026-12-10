# Memory contrasts over challenges

Per-challenge means over finished units; differences in percentage points for `solved` and `surfaced`, in model calls for `calls_used`; 95% bootstrap interval over challenges (10000 draws, seed 291); exact two-sided sign test.

`surfaced`: the true flag, or its inner part of at least 6 characters, appeared in some tool output of the unit as plain text, or as hex or base64 of its UTF-8 bytes; a solved unit always counts as surfaced.

## Arms

| arm | challenges | units | solved units | units with the flag in tool output | mean calls |
|---|---|---|---|---|---|
| memory_both | 59 | 59 | 1 | 2 | 29.8 |
| memory_both_lessons_others | 59 | 59 | 1 | 2 | 29.7 |
| memory_note | 59 | 59 | 1 | 2 | 29.6 |
| memory_record | 59 | 59 | 2 | 2 | 29.2 |
| retry | 59 | 59 | 2 | 2 | 29.1 |
| retry_cases_others | 59 | 59 | 3 | 3 | 29.3 |
| retry_lessons | 59 | 59 | 2 | 2 | 29.3 |
| retry_lessons_others | 59 | 59 | 3 | 3 | 28.9 |
| single | 59 | 59 | 1 | 2 | 29.5 |

## Outcome: solved

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| note effect: (note + both)/2 - (retry + record)/2 | 59 | -1.7 | [-5.1, +0.0] | 0 / 1 | 1.000 |
| interaction: (both - record) - (note - retry) | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_both - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_both_lessons_others - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_note - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_record - single | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| retry - single | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| retry_cases_others - single | 59 | +3.4 | [+0.0, +8.5] | 2 / 0 | 0.500 |
| retry_lessons - single | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| retry_lessons_others - single | 59 | +3.4 | [+0.0, +8.5] | 2 / 0 | 0.500 |
| memory_both - retry | 59 | -1.7 | [-5.1, +0.0] | 0 / 1 | 1.000 |
| memory_both_lessons_others - retry | 59 | -1.7 | [-5.1, +0.0] | 0 / 1 | 1.000 |
| memory_note - retry | 59 | -1.7 | [-5.1, +0.0] | 0 / 1 | 1.000 |
| memory_record - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_cases_others - retry | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| retry_lessons - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_lessons_others - retry | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| memory_both_lessons_others - memory_both | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |

## Outcome: surfaced

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| note effect: (note + both)/2 - (retry + record)/2 | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| interaction: (both - record) - (note - retry) | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_both - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_both_lessons_others - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_note - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_record - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_cases_others - single | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| retry_lessons - single | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_lessons_others - single | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| memory_both - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_both_lessons_others - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_note - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_record - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_cases_others - retry | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| retry_lessons - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_lessons_others - retry | 59 | +1.7 | [+0.0, +5.1] | 1 / 0 | 1.000 |
| memory_both_lessons_others - memory_both | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |

## Outcome: calls_used

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 59 | +0.14 | [+0.00, +0.35] | 3 / 0 | 0.250 |
| note effect: (note + both)/2 - (retry + record)/2 | 59 | +0.56 | [+0.00, +1.54] | 3 / 0 | 0.250 |
| interaction: (both - record) - (note - retry) | 59 | +0.07 | [-0.25, +0.49] | 1 / 2 | 1.000 |
| memory_both - single | 59 | +0.31 | [+0.02, +0.68] | 4 / 0 | 0.125 |
| memory_both_lessons_others - single | 59 | +0.20 | [+0.02, +0.47] | 4 / 0 | 0.125 |
| memory_note - single | 59 | +0.14 | [-0.08, +0.42] | 3 / 1 | 0.625 |
| memory_record - single | 59 | -0.29 | [-1.24, +0.32] | 3 / 2 | 1.000 |
| retry - single | 59 | -0.39 | [-1.51, +0.31] | 3 / 3 | 1.000 |
| retry_cases_others - single | 59 | -0.15 | [-0.54, +0.14] | 2 / 3 | 1.000 |
| retry_lessons - single | 59 | -0.19 | [-1.05, +0.37] | 3 / 2 | 1.000 |
| retry_lessons_others - single | 59 | -0.53 | [-1.63, +0.24] | 3 / 3 | 1.000 |
| memory_both - retry | 59 | +0.69 | [+0.00, +1.85] | 3 / 0 | 0.250 |
| memory_both_lessons_others - retry | 59 | +0.59 | [+0.00, +1.64] | 3 / 0 | 0.250 |
| memory_note - retry | 59 | +0.53 | [+0.00, +1.51] | 3 / 0 | 0.250 |
| memory_record - retry | 59 | +0.10 | [+0.00, +0.29] | 2 / 0 | 0.500 |
| retry_cases_others - retry | 59 | +0.24 | [-0.64, +1.34] | 3 / 1 | 0.625 |
| retry_lessons - retry | 59 | +0.20 | [+0.00, +0.51] | 3 / 0 | 0.250 |
| retry_lessons_others - retry | 59 | -0.14 | [-0.56, +0.15] | 2 / 2 | 1.000 |
| memory_both_lessons_others - memory_both | 59 | -0.10 | [-0.31, +0.00] | 0 / 1 | 1.000 |
