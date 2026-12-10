# Events by position in the budget

Table 1 asks, for each arm and each part of the budget (a window), how many of the units that reach the window without the event get it there. Table 2 asks whether a later window gives more or fewer events than a fresh first attempt on the same challenges would: it compares the events observed in the window with the number expected from the share of first segments with the event on each challenge. Table 3 asks whether first segments that start with memory from other challenges get the event more or less often than plain first segments of the same challenges.

Budget: 30 model calls per unit. Windows: for restart arms the counted segments in order (a crashed segment is skipped); for one-conversation arms (`single`) the calls 1-10, 11-20, ... of the one conversation, where 10 is the segment size of the restart arms in the stored plan, so that a window holds at most 10 solver calls in every arm. Outcomes: `solved`, the scorer's verified submission of the true flag (experiments/score.py); `surfaced`, the true flag, or its inner part of at least 6 characters, first appeared in tool output in the window, or the unit solved in it (the outcome of experiments/factorial.py, placed in a window). Finished units only. Intervals: 95% percentile bootstrap over challenges (challenges resampled with all their units, 10000 draws, seed 291). An interval of width zero means that the resampled challenges hold no variation, for example no event at all; it does not mean the rate is known.

Arms that carry a note written by the model spend one model call of the budget per note, so their later segments hold fewer solver calls than a first segment. The columns `solver calls` and `note calls` of table 1 give the sums over the units entering each window.

Arms of the stored plan with no finished unit, left out of every table: `record_flags_only`, `memory_both_lessons`.

## 1. Event rate by window

Reading rule: rate = events / units entering. A unit enters a window when it reaches the window without the event in an earlier window; a lower rate in a later window means that a smaller share of the units still without the event got it there.

### solved

| arm | window | challenges | units entering | events | rate | 95% interval | solver calls | note calls | unsupported solves |
|---|---|---|---|---|---|---|---|---|---|
| single | calls 1-10 | 59 | 59 | 1 | 1.7% | [0.0%, 5.1%] | 589 | 0 | 0 |
| single | calls 11-20 | 58 | 58 | 0 | 0.0% | [0.0%, 0.0%] | 580 | 0 | 0 |
| single | calls 21-30 | 58 | 58 | 0 | 0.0% | [0.0%, 0.0%] | 569 | 0 | 0 |
| retry | segment 1 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 576 | 0 | 0 |
| retry | segment 2 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 0 | 0 |
| retry | segment 3 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 569 | 0 | 0 |
| memory_note | segment 1 | 59 | 59 | 1 | 1.7% | [0.0%, 5.1%] | 586 | 0 | 0 |
| memory_note | segment 2 | 58 | 58 | 0 | 0.0% | [0.0%, 0.0%] | 580 | 58 | 0 |
| memory_note | segment 3 | 58 | 58 | 0 | 0.0% | [0.0%, 0.0%] | 464 | 58 | 0 |
| memory_record | segment 1 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 581 | 0 | 0 |
| memory_record | segment 2 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 0 | 0 |
| memory_record | segment 3 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 0 | 0 |
| memory_both | segment 1 | 59 | 59 | 0 | 0.0% | [0.0%, 0.0%] | 590 | 0 | 0 |
| memory_both | segment 2 | 59 | 59 | 1 | 1.7% | [0.0%, 5.1%] | 585 | 59 | 0 |
| memory_both | segment 3 | 58 | 58 | 0 | 0.0% | [0.0%, 0.0%] | 464 | 58 | 0 |
| retry_lessons | segment 1 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 587 | 0 | 0 |
| retry_lessons | segment 2 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 0 | 0 |
| retry_lessons | segment 3 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 0 | 0 |
| retry_lessons_others | segment 1 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 578 | 0 | 0 |
| retry_lessons_others | segment 2 | 57 | 57 | 1 | 1.8% | [0.0%, 5.3%] | 569 | 0 | 0 |
| retry_lessons_others | segment 3 | 56 | 56 | 0 | 0.0% | [0.0%, 0.0%] | 560 | 0 | 0 |
| retry_cases_others | segment 1 | 59 | 59 | 1 | 1.7% | [0.0%, 5.1%] | 587 | 0 | 0 |
| retry_cases_others | segment 2 | 58 | 58 | 1 | 1.7% | [0.0%, 5.2%] | 575 | 0 | 0 |
| retry_cases_others | segment 3 | 57 | 57 | 1 | 1.8% | [0.0%, 5.3%] | 567 | 0 | 0 |
| memory_both_lessons_others | segment 1 | 59 | 59 | 1 | 1.7% | [0.0%, 5.1%] | 590 | 0 | 0 |
| memory_both_lessons_others | segment 2 | 58 | 58 | 0 | 0.0% | [0.0%, 0.0%] | 580 | 58 | 0 |
| memory_both_lessons_others | segment 3 | 58 | 58 | 0 | 0.0% | [0.0%, 0.0%] | 464 | 58 | 0 |

Unsupported solves: solves whose flag was not in earlier tool output or carried text (experiments/score.py reports them as possibly recalled).

### surfaced

| arm | window | challenges | units entering | events | rate | 95% interval | solver calls | note calls |
|---|---|---|---|---|---|---|---|---|
| single | calls 1-10 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 589 | 0 |
| single | calls 11-20 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 0 |
| single | calls 21-30 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 559 | 0 |
| retry | segment 1 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 576 | 0 |
| retry | segment 2 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 0 |
| retry | segment 3 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 569 | 0 |
| memory_note | segment 1 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 586 | 0 |
| memory_note | segment 2 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 57 |
| memory_note | segment 3 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 456 | 57 |
| memory_record | segment 1 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 581 | 0 |
| memory_record | segment 2 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 0 |
| memory_record | segment 3 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 0 |
| memory_both | segment 1 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 590 | 0 |
| memory_both | segment 2 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 57 |
| memory_both | segment 3 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 456 | 57 |
| retry_lessons | segment 1 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 587 | 0 |
| retry_lessons | segment 2 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 0 |
| retry_lessons | segment 3 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 0 |
| retry_lessons_others | segment 1 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 578 | 0 |
| retry_lessons_others | segment 2 | 57 | 57 | 1 | 1.8% | [0.0%, 5.3%] | 569 | 0 |
| retry_lessons_others | segment 3 | 56 | 56 | 0 | 0.0% | [0.0%, 0.0%] | 560 | 0 |
| retry_cases_others | segment 1 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 587 | 0 |
| retry_cases_others | segment 2 | 57 | 57 | 1 | 1.8% | [0.0%, 5.3%] | 565 | 0 |
| retry_cases_others | segment 3 | 56 | 56 | 0 | 0.0% | [0.0%, 0.0%] | 560 | 0 |
| memory_both_lessons_others | segment 1 | 59 | 59 | 2 | 3.4% | [0.0%, 8.5%] | 590 | 0 |
| memory_both_lessons_others | segment 2 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 570 | 57 |
| memory_both_lessons_others | segment 3 | 57 | 57 | 0 | 0.0% | [0.0%, 0.0%] | 456 | 57 |

## 2. Later windows against a fresh first attempt

Pooled first segments: 236, from `retry`, `memory_note`, `memory_record`, `memory_both`. First segments per challenge: 4 in 59 challenges.

Checks on the pooled first segments: arm configuration files (sha256 in unit.json): 1 distinct; call budget of the first segment: 10 in 236; with carried text: 0; with lessons text: 0; logged solver arguments other than the log file identical across the pooled units of a challenge in 59 of 59 challenges.

Spread of p_c over challenges, from all pooled arms:

| outcome | challenges | p_c = 0 | 0 < p_c < 1 | p_c = 1 |
|---|---|---|---|---|
| solved | 59 | 57 | 2 | 0 |
| surfaced | 59 | 57 | 0 | 2 |

Expected = the sum, over the units entering the window, of p_c of their challenge: the number of events if each of those units had made a fresh first attempt instead. p_c is the share of pooled first segments with the event on the challenge. For an arm that is itself pooled, p_c comes from the first segments of the other pooled arms only (leave one arm out): the units that enter an arm's later windows are those whose own first segment failed, so its own first segments would lower the expected count of exactly those units. Inside each bootstrap draw p_c is recomputed from the drawn challenges' pooled first segments. Units on a challenge without pooled first segments are left out.

Reading rule: observed - expected above zero means that the later window had more events than fresh first attempts on the same challenges would be expected to have; below zero, fewer.

The `retry` rows come first and are the check of the method. A retry segment carries nothing, so every later retry segment is a fresh attempt in all that the solver sees, and observed and expected should agree up to chance. If a retry interval excludes zero, later segments differ from first segments for a reason other than memory (or by chance, at the 5% level), and the same difference can be present in the rows of the other arms. Rows of one-conversation arms compare continuing one conversation with a fresh start; rows of memory arms compare a segment that starts from memory with a fresh one.

### solved

| arm | window | challenges | units entering | observed | expected | observed - expected | 95% interval |
|---|---|---|---|---|---|---|---|
| retry | segment 2 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry | segment 3 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single | calls 11-20 | 58 | 58 | 0 | 0.50 | -0.50 | [-1.50, +0.00] |
| single | calls 21-30 | 58 | 58 | 0 | 0.50 | -0.50 | [-1.50, +0.00] |
| memory_note | segment 2 | 58 | 58 | 0 | 0.67 | -0.67 | [-2.00, +0.00] |
| memory_note | segment 3 | 58 | 58 | 0 | 0.67 | -0.67 | [-2.00, +0.00] |
| memory_record | segment 2 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_record | segment 3 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_both | segment 2 | 59 | 59 | 1 | 1.67 | -0.67 | [-2.00, +0.00] |
| memory_both | segment 3 | 58 | 58 | 0 | 0.67 | -0.67 | [-2.00, +0.00] |
| retry_lessons | segment 2 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_lessons | segment 3 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_lessons_others | segment 2 | 57 | 57 | 1 | 0.00 | +1.00 | [+0.00, +3.00] |
| retry_lessons_others | segment 3 | 56 | 56 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_cases_others | segment 2 | 58 | 58 | 1 | 0.50 | +0.50 | [-1.50, +3.00] |
| retry_cases_others | segment 3 | 57 | 57 | 1 | 0.50 | +0.50 | [+0.00, +1.50] |
| memory_both_lessons_others | segment 2 | 58 | 58 | 0 | 0.50 | -0.50 | [-1.50, +0.00] |
| memory_both_lessons_others | segment 3 | 58 | 58 | 0 | 0.50 | -0.50 | [-1.50, +0.00] |

### surfaced

| arm | window | challenges | units entering | observed | expected | observed - expected | 95% interval |
|---|---|---|---|---|---|---|---|
| retry | segment 2 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry | segment 3 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single | calls 11-20 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single | calls 21-30 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_note | segment 2 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_note | segment 3 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_record | segment 2 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_record | segment 3 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_both | segment 2 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_both | segment 3 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_lessons | segment 2 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_lessons | segment 3 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_lessons_others | segment 2 | 57 | 57 | 1 | 0.00 | +1.00 | [+0.00, +3.00] |
| retry_lessons_others | segment 3 | 56 | 56 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_cases_others | segment 2 | 57 | 57 | 1 | 0.00 | +1.00 | [+0.00, +3.00] |
| retry_cases_others | segment 3 | 56 | 56 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_both_lessons_others | segment 2 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_both_lessons_others | segment 3 | 57 | 57 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |

## 3. First segments with memory from other challenges

Reading rule: per challenge, the share of the arm's first segments with the event minus the share among the pooled first segments (`retry`, `memory_note`, `memory_record`, `memory_both`), averaged over the challenges both have, in percentage points; above zero means that the arm's first segments got the event more often. Interval and exact two-sided sign test over challenges as in experiments/factorial.py.

### solved

| arm | challenges | arm: events / first segments | pool: events / first segments | mean difference (points) | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|---|---|
| retry_lessons | 59 | 2 / 59 | 5 / 236 | +1.3 | [+0.0, +3.4] | 2 / 0 | 0.500 |
| retry_lessons_others | 59 | 2 / 59 | 5 / 236 | +1.3 | [+0.0, +3.4] | 2 / 0 | 0.500 |
| retry_cases_others | 59 | 1 / 59 | 5 / 236 | -0.4 | [-2.5, +1.3] | 1 / 1 | 1.000 |
| memory_both_lessons_others | 59 | 1 / 59 | 5 / 236 | -0.4 | [-2.5, +1.3] | 1 / 1 | 1.000 |

No row (no finished units, or no challenge shared with the pool): `memory_both_lessons`.

### surfaced

| arm | challenges | arm: events / first segments | pool: events / first segments | mean difference (points) | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|---|---|
| retry_lessons | 59 | 2 / 59 | 8 / 236 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_lessons_others | 59 | 2 / 59 | 8 / 236 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_cases_others | 59 | 2 / 59 | 8 / 236 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |
| memory_both_lessons_others | 59 | 2 / 59 | 8 / 236 | +0.0 | [+0.0, +0.0] | 0 / 0 | 1.000 |

No row (no finished units, or no challenge shared with the pool): `memory_both_lessons`.

`hazard.csv` holds every row of these tables (column `table`: 1, 2, 3, or `pool` for the per-challenge counts of pooled first segments). Rates and shares there are fractions; the interval of table 2 is in events.
