# How the model calls were spent

From units.csv. Per arm: the value over all its finished units. Contrasts: mean over challenges of the difference, 95% bootstrap interval over challenges (10000 draws, seed 291), challenges higher / lower, exact two-sided sign test. Definitions: experiments/process.py.

## Per arm

| arm | challenges | units | failed_calls | no_such_file | unknown_tool | repeats | no_tool_replies | late_calls | distinct_actions | solved |
|---|---|---|---|---|---|---|---|---|---|---|
| retry | 59 | 177 | 42.4 | 11.1 | 0.1 | 22.9 | 25.1 | 30.2 | 17.6 | 3.4 |
| retry_pool | 59 | 177 | 41.8 | 7.6 | 1.1 | 25.9 | 33.2 | 36.7 | 14.4 | 6.2 |
| retry_pool_history | 59 | 177 | 42.8 | 9.6 | 6.5 | 28.6 | 33.5 | 39.2 | 13.8 | 6.8 |
| retry_skills | 59 | 177 | 40.8 | 8.0 | 8.0 | 15.8 | 33.3 | 33.2 | 16.3 | 3.4 |
| retry_team_notes | 59 | 177 | 26.1 | 5.5 | 0.6 | 15.9 | 30.5 | 27.5 | 17.4 | 3.4 |
| single_team_harness | 59 | 177 | 50.2 | 9.1 | 0.1 | 61.8 | 2.8 | 46.6 | 11.4 | 2.8 |
| single_team_memory | 59 | 177 | 53.6 | 12.7 | 0.0 | 43.1 | 20.6 | 7.1 | 13.5 | 2.3 |

## Contrasts: failed_calls

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | -2.03 | [-6.79, +2.59] | 28 / 31 | 0.795 |
| retry_pool_history - retry | 59 | -0.85 | [-6.41, +4.44] | 27 / 32 | 0.603 |
| retry_skills - retry | 59 | -1.89 | [-7.01, +3.04] | 27 / 32 | 0.603 |
| retry_team_notes - retry | 59 | -17.33 | [-21.02, -13.70] | 4 / 55 | 0.000 |
| retry_pool_history - retry_pool | 59 | +1.19 | [-3.31, +5.83] | 26 / 31 | 0.597 |
| single_team_memory - single_team_harness | 59 | +1.85 | [-5.09, +8.73] | 30 / 29 | 1.000 |

## Contrasts: no_such_file

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | -3.71 | [-8.11, -0.36] | 20 / 33 | 0.098 |
| retry_pool_history - retry | 59 | -2.56 | [-7.06, +0.88] | 28 / 27 | 1.000 |
| retry_skills - retry | 59 | -3.01 | [-7.21, +0.43] | 18 / 36 | 0.020 |
| retry_team_notes - retry | 59 | -5.82 | [-9.68, -2.90] | 12 / 39 | 0.000 |
| retry_pool_history - retry_pool | 59 | +1.15 | [-0.92, +3.15] | 29 / 23 | 0.488 |
| single_team_memory - single_team_harness | 59 | +3.28 | [-1.10, +7.50] | 31 / 21 | 0.212 |

## Contrasts: unknown_tool

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | +1.14 | [+0.55, +1.93] | 21 / 3 | 0.000 |
| retry_pool_history - retry | 59 | +6.16 | [+4.18, +8.32] | 36 / 1 | 0.000 |
| retry_skills - retry | 59 | +8.05 | [+5.85, +10.31] | 34 / 1 | 0.000 |
| retry_team_notes - retry | 59 | +0.46 | [+0.08, +0.91] | 8 / 3 | 0.227 |
| retry_pool_history - retry_pool | 59 | +5.02 | [+3.12, +7.00] | 31 / 10 | 0.001 |
| single_team_memory - single_team_harness | 59 | -0.08 | [-0.26, +0.10] | 1 / 4 | 0.375 |

## Contrasts: repeats

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | +1.81 | [-2.03, +5.38] | 36 / 23 | 0.117 |
| retry_pool_history - retry | 59 | +3.13 | [-1.28, +7.55] | 32 / 27 | 0.603 |
| retry_skills - retry | 59 | -7.23 | [-10.91, -3.64] | 19 / 40 | 0.009 |
| retry_team_notes - retry | 59 | -7.94 | [-11.47, -4.66] | 18 / 40 | 0.005 |
| retry_pool_history - retry_pool | 59 | +1.32 | [-2.13, +4.86] | 34 / 23 | 0.185 |
| single_team_memory - single_team_harness | 59 | -17.61 | [-21.81, -13.24] | 8 / 51 | 0.000 |

## Contrasts: no_tool_replies

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | +6.93 | [+2.74, +11.00] | 43 / 14 | 0.000 |
| retry_pool_history - retry | 59 | +8.07 | [+3.98, +12.37] | 38 / 21 | 0.036 |
| retry_skills - retry | 59 | +7.18 | [+2.57, +11.83] | 39 / 19 | 0.012 |
| retry_team_notes - retry | 59 | +4.66 | [+0.53, +8.74] | 33 / 26 | 0.435 |
| retry_pool_history - retry_pool | 59 | +1.15 | [-3.58, +6.17] | 27 / 30 | 0.791 |
| single_team_memory - single_team_harness | 59 | +17.62 | [+15.52, +19.60] | 57 / 2 | 0.000 |

## Contrasts: late_calls

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | +5.18 | [+0.40, +9.85] | 39 / 17 | 0.005 |
| retry_pool_history - retry | 59 | +7.93 | [+3.38, +12.84] | 37 / 21 | 0.048 |
| retry_skills - retry | 59 | +2.13 | [-2.37, +6.61] | 32 / 24 | 0.350 |
| retry_team_notes - retry | 59 | -3.60 | [-7.71, +0.19] | 28 / 29 | 1.000 |
| retry_pool_history - retry_pool | 59 | +2.75 | [-2.41, +8.27] | 32 / 25 | 0.427 |
| single_team_memory - single_team_harness | 59 | -39.35 | [-43.65, -34.92] | 1 / 58 | 0.000 |

## Contrasts: distinct_actions

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | -3.23 | [-4.52, -1.92] | 14 / 45 | 0.000 |
| retry_pool_history - retry | 59 | -3.79 | [-5.23, -2.41] | 13 / 44 | 0.000 |
| retry_skills - retry | 59 | -1.33 | [-2.78, +0.05] | 23 / 35 | 0.148 |
| retry_team_notes - retry | 59 | -0.16 | [-1.31, +0.99] | 27 / 32 | 0.603 |
| retry_pool_history - retry_pool | 59 | -0.56 | [-1.62, +0.51] | 29 / 28 | 1.000 |
| single_team_memory - single_team_harness | 59 | +2.08 | [+0.81, +3.24] | 45 / 13 | 0.000 |

## Contrasts: solved

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | +2.82 | [-1.13, +8.47] | 2 / 1 | 1.000 |
| retry_pool_history - retry | 59 | +3.39 | [+0.00, +8.47] | 2 / 0 | 0.500 |
| retry_skills - retry | 59 | +0.00 | [+0.00, +0.00] | 0 / 0 | 1.000 |
| retry_team_notes - retry | 59 | +0.00 | [+0.00, +0.00] | 0 / 0 | 1.000 |
| retry_pool_history - retry_pool | 59 | +0.56 | [+0.00, +1.69] | 1 / 0 | 1.000 |
| single_team_memory - single_team_harness | 59 | -0.56 | [-2.26, +1.13] | 1 / 2 | 1.000 |
