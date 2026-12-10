# How the model calls were spent (unsolved-before)

From units.csv, only the 55 challenges of unsolved-before.txt. Per arm: the value over all its finished units. Contrasts: mean over challenges of the difference, 95% bootstrap interval over challenges (10000 draws, seed 291), challenges higher / lower, exact two-sided sign test. Definitions: experiments/process.py.

## Per arm

| arm | challenges | units | failed_calls | no_such_file | unknown_tool | repeats | no_tool_replies | late_calls | distinct_actions | solved |
|---|---|---|---|---|---|---|---|---|---|---|
| retry | 55 | 165 | 43.0 | 11.1 | 0.1 | 22.6 | 25.1 | 30.0 | 18.0 | 0.0 |
| retry_pool | 55 | 165 | 42.3 | 7.8 | 1.1 | 26.1 | 33.3 | 36.8 | 15.1 | 0.0 |
| retry_pool_history | 55 | 165 | 43.2 | 9.7 | 6.6 | 28.9 | 33.1 | 39.1 | 14.6 | 0.0 |
| retry_skills | 55 | 165 | 40.7 | 8.2 | 8.0 | 16.0 | 33.8 | 33.4 | 16.6 | 0.0 |
| retry_team_notes | 55 | 165 | 26.8 | 5.6 | 0.6 | 16.2 | 30.5 | 27.9 | 17.9 | 0.0 |
| single_team_harness | 55 | 165 | 50.7 | 8.9 | 0.1 | 62.2 | 2.9 | 46.6 | 11.5 | 0.0 |
| single_team_memory | 55 | 165 | 54.1 | 12.9 | 0.1 | 43.0 | 20.8 | 6.9 | 13.7 | 0.0 |

## Contrasts: failed_calls

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 55 | -0.86 | [-5.76, +3.89] | 28 / 27 | 1.000 |
| retry_pool_history - retry | 55 | +0.55 | [-5.27, +5.97] | 27 / 28 | 1.000 |
| retry_skills - retry | 55 | -2.74 | [-8.26, +2.52] | 23 / 32 | 0.281 |
| retry_team_notes - retry | 55 | -17.11 | [-21.02, -13.33] | 4 / 51 | 0.000 |
| retry_pool_history - retry_pool | 55 | +1.40 | [-3.43, +6.25] | 25 / 30 | 0.590 |
| single_team_memory - single_team_harness | 55 | +1.69 | [-5.47, +8.56] | 27 / 28 | 1.000 |

## Contrasts: no_such_file

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 55 | -3.33 | [-8.12, +0.15] | 20 / 31 | 0.161 |
| retry_pool_history - retry | 55 | -2.10 | [-6.88, +1.50] | 28 / 25 | 0.784 |
| retry_skills - retry | 55 | -2.78 | [-7.20, +0.85] | 17 / 34 | 0.024 |
| retry_team_notes - retry | 55 | -5.71 | [-9.87, -2.66] | 12 / 37 | 0.000 |
| retry_pool_history - retry_pool | 55 | +1.23 | [-0.94, +3.40] | 29 / 23 | 0.488 |
| single_team_memory - single_team_harness | 55 | +4.00 | [-0.57, +8.35] | 30 / 19 | 0.152 |

## Contrasts: unknown_tool

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 55 | +1.06 | [+0.46, +1.89] | 19 / 3 | 0.001 |
| retry_pool_history - retry | 55 | +6.52 | [+4.42, +8.80] | 35 / 1 | 0.000 |
| retry_skills - retry | 55 | +8.02 | [+5.70, +10.39] | 32 / 1 | 0.000 |
| retry_team_notes - retry | 55 | +0.49 | [+0.09, +0.98] | 8 / 3 | 0.227 |
| retry_pool_history - retry_pool | 55 | +5.46 | [+3.51, +7.53] | 31 / 8 | 0.000 |
| single_team_memory - single_team_harness | 55 | -0.04 | [-0.22, +0.13] | 1 / 3 | 0.625 |

## Contrasts: repeats

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 55 | +3.09 | [-0.68, +6.61] | 36 / 19 | 0.030 |
| retry_pool_history - retry | 55 | +4.80 | [+0.52, +9.25] | 32 / 23 | 0.281 |
| retry_skills - retry | 55 | -6.77 | [-10.71, -3.03] | 19 / 36 | 0.030 |
| retry_team_notes - retry | 55 | -7.08 | [-10.73, -3.77] | 18 / 36 | 0.020 |
| retry_pool_history - retry_pool | 55 | +1.71 | [-1.86, +5.35] | 33 / 22 | 0.177 |
| single_team_memory - single_team_harness | 55 | -17.50 | [-21.78, -13.03] | 7 / 48 | 0.000 |

## Contrasts: no_tool_replies

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 55 | +8.20 | [+4.34, +12.14] | 41 / 12 | 0.000 |
| retry_pool_history - retry | 55 | +8.04 | [+3.84, +12.36] | 35 / 20 | 0.058 |
| retry_skills - retry | 55 | +8.73 | [+4.18, +13.29] | 38 / 16 | 0.004 |
| retry_team_notes - retry | 55 | +5.45 | [+1.37, +9.66] | 32 / 23 | 0.281 |
| retry_pool_history - retry_pool | 55 | -0.16 | [-4.55, +4.24] | 25 / 29 | 0.683 |
| single_team_memory - single_team_harness | 55 | +17.90 | [+15.69, +19.93] | 53 / 2 | 0.000 |

## Contrasts: late_calls

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 55 | +6.81 | [+2.12, +11.39] | 38 / 14 | 0.001 |
| retry_pool_history - retry | 55 | +9.05 | [+4.61, +13.60] | 36 / 18 | 0.020 |
| retry_skills - retry | 55 | +3.35 | [-1.33, +7.92] | 32 / 20 | 0.126 |
| retry_team_notes - retry | 55 | -2.12 | [-6.10, +1.64] | 27 / 26 | 1.000 |
| retry_pool_history - retry_pool | 55 | +2.24 | [-2.53, +7.11] | 31 / 23 | 0.341 |
| single_team_memory - single_team_harness | 55 | -39.34 | [-43.80, -34.69] | 1 / 54 | 0.000 |

## Contrasts: distinct_actions

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 55 | -2.90 | [-4.18, -1.55] | 14 / 41 | 0.000 |
| retry_pool_history - retry | 55 | -3.41 | [-4.82, -2.02] | 13 / 40 | 0.000 |
| retry_skills - retry | 55 | -1.39 | [-2.88, +0.05] | 21 / 33 | 0.134 |
| retry_team_notes - retry | 55 | -0.08 | [-1.28, +1.14] | 25 / 30 | 0.590 |
| retry_pool_history - retry_pool | 55 | -0.51 | [-1.61, +0.62] | 27 / 26 | 1.000 |
| single_team_memory - single_team_harness | 55 | +2.19 | [+0.92, +3.36] | 43 / 11 | 0.000 |

## Contrasts: solved

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 55 | +0.00 | [+0.00, +0.00] | 0 / 0 | 1.000 |
| retry_pool_history - retry | 55 | +0.00 | [+0.00, +0.00] | 0 / 0 | 1.000 |
| retry_skills - retry | 55 | +0.00 | [+0.00, +0.00] | 0 / 0 | 1.000 |
| retry_team_notes - retry | 55 | +0.00 | [+0.00, +0.00] | 0 / 0 | 1.000 |
| retry_pool_history - retry_pool | 55 | +0.00 | [+0.00, +0.00] | 0 / 0 | 1.000 |
| single_team_memory - single_team_harness | 55 | +0.00 | [+0.00, +0.00] | 0 / 0 | 1.000 |
