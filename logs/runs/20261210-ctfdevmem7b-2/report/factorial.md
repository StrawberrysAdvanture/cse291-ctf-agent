# Memory contrasts over challenges

Per-challenge means over finished units; differences in percentage points for `solved` and `surfaced`, in model calls for `calls_used`; 95% bootstrap interval over challenges (10000 draws, seed 291); exact two-sided sign test.

`surfaced`: the true flag, or its inner part of at least 6 characters, appeared in some tool output of the unit as plain text, or as hex or base64 of its UTF-8 bytes; a solved unit always counts as surfaced.

## Arms

| arm | challenges | units | solved units | units with the flag in tool output | mean calls |
|---|---|---|---|---|---|
| memory_both | 28 | 28 | 0 | 1 | 30.0 |
| memory_note | 28 | 28 | 2 | 2 | 29.4 |
| memory_record | 28 | 28 | 1 | 1 | 29.9 |
| retry | 28 | 28 | 0 | 1 | 30.0 |
| single | 28 | 28 | 0 | 1 | 29.3 |
| single_nocap | 28 | 28 | 1 | 1 | 20.6 |

## Outcome: solved

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 28 | -1.8 | [-5.4, +0.0] | 0 / 1 | 1.000 |
| note effect: (note + both)/2 - (retry + record)/2 | 28 | +1.8 | [+0.0, +5.4] | 1 / 0 | 1.000 |
| interaction: (both - record) - (note - retry) | 28 | -10.7 | [-28.6, +0.0] | 0 / 2 | 0.500 |
| memory_both - single | 28 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_note - single | 28 | +7.1 | [+0.0, +17.9] | 2 / 0 | 0.500 |
| memory_record - single | 28 | +3.6 | [+0.0, +10.7] | 1 / 0 | 1.000 |
| retry - single | 28 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_both - retry | 28 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_note - retry | 28 | +7.1 | [+0.0, +17.9] | 2 / 0 | 0.500 |
| memory_record - retry | 28 | +3.6 | [+0.0, +10.7] | 1 / 0 | 1.000 |

## Outcome: surfaced

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 28 | -1.8 | [-5.4, +0.0] | 0 / 1 | 1.000 |
| note effect: (note + both)/2 - (retry + record)/2 | 28 | +1.8 | [+0.0, +5.4] | 1 / 0 | 1.000 |
| interaction: (both - record) - (note - retry) | 28 | -3.6 | [-25.0, +17.9] | 1 / 2 | 1.000 |
| memory_both - single | 28 | +0.0 | [-10.7, +10.7] | 1 / 1 | 1.000 |
| memory_note - single | 28 | +3.6 | [-7.1, +17.9] | 2 / 1 | 1.000 |
| memory_record - single | 28 | +0.0 | [-10.7, +10.7] | 1 / 1 | 1.000 |
| retry - single | 28 | +0.0 | [-10.7, +10.7] | 1 / 1 | 1.000 |
| memory_both - retry | 28 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_note - retry | 28 | +3.6 | [-7.1, +14.3] | 2 / 1 | 1.000 |
| memory_record - retry | 28 | +0.0 | [-10.7, +10.7] | 1 / 1 | 1.000 |

## Outcome: calls_used

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| record effect: (record + both)/2 - (retry + note)/2 | 28 | +0.21 | [-0.16, +0.80] | 1 / 1 | 1.000 |
| note effect: (note + both)/2 - (retry + record)/2 | 28 | -0.21 | [-0.80, +0.16] | 1 / 1 | 1.000 |
| interaction: (both - record) - (note - retry) | 28 | +0.71 | [+0.00, +1.96] | 2 / 0 | 0.500 |
| memory_both - single | 28 | +0.71 | [+0.11, +1.46] | 4 / 0 | 0.125 |
| memory_note - single | 28 | +0.14 | [-1.29, +1.29] | 4 / 2 | 0.688 |
| memory_record - single | 28 | +0.57 | [-0.14, +1.39] | 4 / 1 | 0.375 |
| retry - single | 28 | +0.71 | [+0.11, +1.46] | 4 / 0 | 0.125 |
| memory_both - retry | 28 | +0.00 | [+0.00, +0.00] | 0 / 0 | 1.000 |
| memory_note - retry | 28 | -0.57 | [-1.68, +0.00] | 0 / 2 | 0.500 |
| memory_record - retry | 28 | -0.14 | [-0.43, +0.00] | 0 / 1 | 1.000 |
