# Memory contrasts over challenges

Per-challenge means over finished units; differences in percentage points for `solved` and `surfaced`, in model calls for `calls_used`; 95% bootstrap interval over challenges (10000 draws, seed 291); exact two-sided sign test.

`surfaced`: the true flag, or its inner part of at least 6 characters, appeared in some tool output of the unit as plain text, or as hex or base64 of its UTF-8 bytes; a solved unit always counts as surfaced.

## Arms

| arm | challenges | units | solved units | units with the flag in tool output | mean calls |
|---|---|---|---|---|---|
| retry | 59 | 177 | 6 | 6 | 29.5 |
| retry_pool | 59 | 177 | 11 | 12 | 28.5 |
| retry_pool_history | 59 | 177 | 12 | 12 | 28.5 |
| retry_skills | 59 | 177 | 6 | 6 | 29.2 |
| retry_team_notes | 59 | 177 | 6 | 6 | 29.2 |
| single_team_harness | 59 | 177 | 5 | 6 | 28.0 |
| single_team_memory | 59 | 177 | 4 | 4 | 29.5 |

## Outcome: solved

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | +2.8 | [-1.1, +8.5] | 2 / 1 | 1.000 |
| retry_pool_history - retry | 59 | +3.4 | [+0.0, +8.5] | 2 / 0 | 0.500 |
| retry_skills - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_team_notes - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_pool_history - retry_pool | 59 | +0.6 | [+0.0, +1.7] | 1 / 0 | 1.000 |
| single_team_memory - single_team_harness | 59 | -0.6 | [-2.3, +1.1] | 1 / 2 | 1.000 |

## Outcome: surfaced

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | +3.4 | [+0.0, +8.5] | 2 / 0 | 0.500 |
| retry_pool_history - retry | 59 | +3.4 | [+0.0, +8.5] | 2 / 0 | 0.500 |
| retry_skills - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_team_notes - retry | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_pool_history - retry_pool | 59 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| single_team_memory - single_team_harness | 59 | -1.1 | [-2.8, +0.0] | 0 / 2 | 0.500 |

## Outcome: calls_used

| contrast | n challenges | mean difference | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | -1.01 | [-2.29, -0.08] | 0 / 4 | 0.125 |
| retry_pool_history - retry | 59 | -0.98 | [-2.36, +0.10] | 1 / 3 | 0.625 |
| retry_skills - retry | 59 | -0.32 | [-0.88, +0.00] | 0 / 2 | 0.500 |
| retry_team_notes - retry | 59 | -0.33 | [-0.94, +0.00] | 0 / 2 | 0.500 |
| retry_pool_history - retry_pool | 59 | +0.02 | [-0.57, +0.58] | 2 / 2 | 1.000 |
| single_team_memory - single_team_harness | 59 | +1.42 | [+0.63, +2.20] | 27 / 1 | 0.000 |
