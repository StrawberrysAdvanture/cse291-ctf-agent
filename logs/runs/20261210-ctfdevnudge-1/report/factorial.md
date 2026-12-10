# Memory contrasts over challenges

Per-challenge means over finished units; differences in percentage points for `solved` and `surfaced`, in model calls for `calls_used`; 95% bootstrap interval over challenges (10000 draws, seed 291); exact two-sided sign test.

`surfaced`: the true flag, or its inner part of at least 6 characters, appeared in some tool output of the unit as plain text, or as hex or base64 of its UTF-8 bytes; a solved unit always counts as surfaced.

## Arms

| arm | challenges | units | solved units | units with the flag in tool output | mean calls |
|---|---|---|---|---|---|
| single | 12 | 12 | 0 | 0 | 29.1 |
| single_xml | 12 | 12 | 1 | 1 | 24.4 |

## Outcome: solved

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|

## Outcome: surfaced

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|

## Outcome: calls_used

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
