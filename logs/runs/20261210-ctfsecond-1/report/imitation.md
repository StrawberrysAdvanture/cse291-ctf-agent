# Runs of the calls a pooled record printed (imitation measure)

Definitions, fixed before the second held-out comparison ran: experiments/imitation.py. A unit's calls are the tool calls of its counted segments as experiments/pool.py reads them, check_flag submissions excepted; a call matches a printed call when the call, spelled, masked and cut to the list's printed length as pool.py does before printing, equals it. Each value is a ratio of sums over an arm's done units on a challenge, times 100.

- ran_returned_plain: calls matching a call of the returned list of the plain record, per 100 calls.
- ran_returned_history: calls matching a call of the returned list of the history record, per 100 calls.
- ran_failed: calls matching a form of the failed list (the first backticked form of a bullet) of the history record, per 100 calls; no value on a challenge whose history record has no such list.
- opened_with_returned: segments whose first call matches a call of the returned list of the plain record, per 100 segments with a call.

Sources: units 20261210-ctfsecond-1-r3/out; dataset NYU_CTF_Bench/test_dataset.json; plain records memory-second/heldout_first_run; history records memory-second/heldout_first_run_history.

## Units and calls

| role | arm | done units | units left out (not done) | challenges | segments | segments with a call | calls | of them createfile | check_flag submissions (not calls) |
|---|---|---|---|---|---|---|---|---|---|
| base | retry | 177 | 0 | 59 | 525 | 525 | 3910 | 137 | 123 |
| pool | retry_pool | 177 | 0 | 59 | 510 | 493 | 3313 | 120 | 131 |
| history | retry_pool_history | 177 | 0 | 59 | 512 | 487 | 3256 | 130 | 214 |

Done units of the job's other arms, not used: 708 (4 arms).

## Printed calls

Over the 59 challenges with units of these arms.

| list | challenges with a printed call | printed calls | per challenge min / median / max | bullets removed for an encoded flag |
|---|---|---|---|---|
| returned list of the plain record | 59 | 468 | 6 / 8 / 8 | 0 |
| returned list of the history record | 59 | 444 | 6 / 8 / 8 | 0 |
| failed list of the history record | 59 | 275 | 1 / 5 / 5 | 0 |

Challenges whose history record has no failed-forms section: 0 (no value for ran_failed there).

Units of retry_pool whose carried texts, by the sha256 the runner logged, are all the plain record read here: 177 of 177.
Units of retry_pool_history whose carried texts, by the sha256 the runner logged, are all the history record read here: 177 of 177.

## Challenges with a value

| outcome | retry | retry_pool | retry_pool_history |
|---|---|---|---|
| ran_returned_plain | 59 | 59 | 59 |
| ran_returned_history | 59 | 59 | 59 |
| ran_failed | 59 | 59 | 59 |
| opened_with_returned | 59 | 59 | 59 |

## Per arm

Pooled over the challenges where the outcome's list exists: matches / denominator = per 100.

| arm | ran_returned_plain | ran_returned_history | ran_failed | opened_with_returned |
|---|---|---|---|---|
| retry | 713 / 3910 = 18.2 | 710 / 3910 = 18.2 | 666 / 3910 = 17.0 | 230 / 525 = 43.8 |
| retry_pool | 749 / 3313 = 22.6 | 730 / 3313 = 22.0 | 428 / 3313 = 12.9 | 262 / 493 = 53.1 |
| retry_pool_history | 585 / 3256 = 18.0 | 579 / 3256 = 17.8 | 420 / 3256 = 12.9 | 148 / 487 = 30.4 |

## Contrasts

Mean over challenges of the difference between the two arms, 95% bootstrap interval over challenges (10000 draws, seed 291), challenges higher / lower, exact two-sided sign test (experiments/process.contrast). Each contrast measures both arms against the same list. Above zero: the arm shown the list ran its calls more often than an arm not shown it. Below zero: it ran them less often, which is what using the text as information about what was already done would look like. These tables decide neither reading.

### ran_returned_plain

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | +5.13 | [+1.36, +8.97] | 38 / 21 | 0.036 |

### ran_returned_history

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool_history - retry | 59 | -0.88 | [-5.19, +3.74] | 30 / 29 | 1.000 |

### ran_failed

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool_history - retry | 59 | -4.28 | [-8.23, -0.65] | 22 / 34 | 0.141 |
| retry_pool_history - retry_pool | 59 | +1.10 | [-2.15, +4.39] | 28 / 22 | 0.480 |

### opened_with_returned

| contrast | n challenges | mean difference | 95% interval | higher / lower | sign test p |
|---|---|---|---|---|---|
| retry_pool - retry | 59 | +9.82 | [+0.52, +19.27] | 27 / 24 | 0.780 |
| retry_pool_history - retry | 59 | -12.62 | [-22.87, -2.33] | 17 / 32 | 0.044 |
