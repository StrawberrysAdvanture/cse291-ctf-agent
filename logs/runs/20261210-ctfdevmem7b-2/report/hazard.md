# Events by position in the budget

Table 1 asks, for each arm and each part of the budget (a window), how many of the units that reach the window without the event get it there. Table 2 asks whether a later window gives more or fewer events than a fresh first attempt on the same challenges would: it compares the events observed in the window with the number expected from the share of first segments with the event on each challenge. Table 3 asks whether first segments that start with memory from other challenges get the event more or less often than plain first segments of the same challenges.

Budget: 30 model calls per unit. Windows: for restart arms the counted segments in order (a crashed segment is skipped); for one-conversation arms (`single`, `single_nocap`) the calls 1-10, 11-20, ... of the one conversation, where 10 is the segment size of the restart arms in the stored plan, so that a window holds at most 10 solver calls in every arm. Outcomes: `solved`, the scorer's verified submission of the true flag (experiments/score.py); `surfaced`, the true flag, or its inner part of at least 6 characters, first appeared in tool output in the window, or the unit solved in it (the outcome of experiments/factorial.py, placed in a window). Finished units only. Intervals: 95% percentile bootstrap over challenges (challenges resampled with all their units, 10000 draws, seed 291). An interval of width zero means that the resampled challenges hold no variation, for example no event at all; it does not mean the rate is known.

Arms that carry a note written by the model spend one model call of the budget per note, so their later segments hold fewer solver calls than a first segment. The columns `solver calls` and `note calls` of table 1 give the sums over the units entering each window.

Arms of the stored plan with no finished unit, left out of every table: `record_flags_only`, `retry_lessons`, `memory_both_lessons`, `retry_lessons_others`.

## 1. Event rate by window

Reading rule: rate = events / units entering. A unit enters a window when it reaches the window without the event in an earlier window; a lower rate in a later window means that a smaller share of the units still without the event got it there.

### solved

| arm | window | challenges | units entering | events | rate | 95% interval | solver calls | note calls | unsupported solves |
|---|---|---|---|---|---|---|---|---|---|
| single | calls 1-10 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 0 | 0 |
| single | calls 11-20 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 0 | 0 |
| single | calls 21-30 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 260 | 0 | 0 |
| retry | segment 1 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 0 | 0 |
| retry | segment 2 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 0 | 0 |
| retry | segment 3 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 0 | 0 |
| memory_note | segment 1 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 0 | 0 |
| memory_note | segment 2 | 28 | 28 | 1 | 3.6% | [0.0%, 10.7%] | 274 | 28 | 0 |
| memory_note | segment 3 | 27 | 27 | 1 | 3.7% | [0.0%, 11.1%] | 215 | 27 | 0 |
| memory_record | segment 1 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 0 | 0 |
| memory_record | segment 2 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 274 | 0 | 0 |
| memory_record | segment 3 | 28 | 28 | 1 | 3.6% | [0.0%, 10.7%] | 276 | 0 | 0 |
| memory_record | segment 4 | 1 | 1 | 0 | 0.0% | [0.0%, 0.0%] | 6 | 0 | 0 |
| memory_both | segment 1 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 0 | 0 |
| memory_both | segment 2 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 28 | 0 |
| memory_both | segment 3 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 224 | 28 | 0 |
| single_nocap | calls 1-10 | 28 | 28 | 1 | 3.6% | [0.0%, 10.7%] | 242 | 0 | 0 |
| single_nocap | calls 11-20 | 21 | 21 | 0 | 0.0% | [0.0%, 0.0%] | 186 | 0 | 0 |
| single_nocap | calls 21-30 | 17 | 17 | 0 | 0.0% | [0.0%, 0.0%] | 149 | 0 | 0 |

Unsupported solves: solves whose flag was not in earlier tool output or carried text (experiments/score.py reports them as possibly recalled).

### surfaced

| arm | window | challenges | units entering | events | rate | 95% interval | solver calls | note calls |
|---|---|---|---|---|---|---|---|---|
| single | calls 1-10 | 28 | 28 | 1 | 3.6% | [0.0%, 10.7%] | 280 | 0 |
| single | calls 11-20 | 27 | 27 | 0 | 0.0% | [0.0%, 0.0%] | 270 | 0 |
| single | calls 21-30 | 27 | 27 | 0 | 0.0% | [0.0%, 0.0%] | 250 | 0 |
| retry | segment 1 | 28 | 28 | 1 | 3.6% | [0.0%, 10.7%] | 280 | 0 |
| retry | segment 2 | 27 | 27 | 0 | 0.0% | [0.0%, 0.0%] | 270 | 0 |
| retry | segment 3 | 27 | 27 | 0 | 0.0% | [0.0%, 0.0%] | 270 | 0 |
| memory_note | segment 1 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 0 |
| memory_note | segment 2 | 28 | 28 | 1 | 3.6% | [0.0%, 10.7%] | 274 | 28 |
| memory_note | segment 3 | 27 | 27 | 1 | 3.7% | [0.0%, 11.1%] | 215 | 27 |
| memory_record | segment 1 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 0 |
| memory_record | segment 2 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 274 | 0 |
| memory_record | segment 3 | 28 | 28 | 1 | 3.6% | [0.0%, 10.7%] | 276 | 0 |
| memory_record | segment 4 | 1 | 1 | 0 | 0.0% | [0.0%, 0.0%] | 6 | 0 |
| memory_both | segment 1 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 0 |
| memory_both | segment 2 | 28 | 28 | 0 | 0.0% | [0.0%, 0.0%] | 280 | 28 |
| memory_both | segment 3 | 28 | 28 | 1 | 3.6% | [0.0%, 10.7%] | 224 | 28 |
| single_nocap | calls 1-10 | 28 | 28 | 1 | 3.6% | [0.0%, 10.7%] | 242 | 0 |
| single_nocap | calls 11-20 | 21 | 21 | 0 | 0.0% | [0.0%, 0.0%] | 186 | 0 |
| single_nocap | calls 21-30 | 17 | 17 | 0 | 0.0% | [0.0%, 0.0%] | 149 | 0 |

## 2. Later windows against a fresh first attempt

Pooled first segments: 112, from `retry`, `memory_note`, `memory_record`, `memory_both`. First segments per challenge: 4 in 28 challenges.

Checks on the pooled first segments: arm configuration files (sha256 in unit.json): 1 distinct; call budget of the first segment: 10 in 112; with carried text: 0; with lessons text: 0; logged solver arguments other than the log file identical across the pooled units of a challenge in 28 of 28 challenges.

Spread of p_c over challenges, from all pooled arms:

| outcome | challenges | p_c = 0 | 0 < p_c < 1 | p_c = 1 |
|---|---|---|---|---|
| solved | 28 | 28 | 0 | 0 |
| surfaced | 28 | 27 | 1 | 0 |

Expected = the sum, over the units entering the window, of p_c of their challenge: the number of events if each of those units had made a fresh first attempt instead. p_c is the share of pooled first segments with the event on the challenge. For an arm that is itself pooled, p_c comes from the first segments of the other pooled arms only (leave one arm out): the units that enter an arm's later windows are those whose own first segment failed, so its own first segments would lower the expected count of exactly those units. Inside each bootstrap draw p_c is recomputed from the drawn challenges' pooled first segments. Units on a challenge without pooled first segments are left out.

Reading rule: observed - expected above zero means that the later window had more events than fresh first attempts on the same challenges would be expected to have; below zero, fewer.

The `retry` rows come first and are the check of the method. A retry segment carries nothing, so every later retry segment is a fresh attempt in all that the solver sees, and observed and expected should agree up to chance. If a retry interval excludes zero, later segments differ from first segments for a reason other than memory (or by chance, at the 5% level), and the same difference can be present in the rows of the other arms. Rows of one-conversation arms compare continuing one conversation with a fresh start; rows of memory arms compare a segment that starts from memory with a fresh one.

### solved

| arm | window | challenges | units entering | observed | expected | observed - expected | 95% interval |
|---|---|---|---|---|---|---|---|
| retry | segment 2 | 28 | 28 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry | segment 3 | 28 | 28 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single | calls 11-20 | 28 | 28 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single | calls 21-30 | 28 | 28 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_note | segment 2 | 28 | 28 | 1 | 0.00 | +1.00 | [+0.00, +3.00] |
| memory_note | segment 3 | 27 | 27 | 1 | 0.00 | +1.00 | [+0.00, +3.00] |
| memory_record | segment 2 | 28 | 28 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_record | segment 3 | 28 | 28 | 1 | 0.00 | +1.00 | [+0.00, +3.00] |
| memory_record | segment 4 | 1 | 1 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_both | segment 2 | 28 | 28 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_both | segment 3 | 28 | 28 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single_nocap | calls 11-20 | 21 | 21 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single_nocap | calls 21-30 | 17 | 17 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |

### surfaced

| arm | window | challenges | units entering | observed | expected | observed - expected | 95% interval |
|---|---|---|---|---|---|---|---|
| retry | segment 2 | 27 | 27 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry | segment 3 | 27 | 27 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single | calls 11-20 | 27 | 27 | 0 | 0.25 | -0.25 | [-0.75, +0.00] |
| single | calls 21-30 | 27 | 27 | 0 | 0.25 | -0.25 | [-0.75, +0.00] |
| memory_note | segment 2 | 28 | 28 | 1 | 0.33 | +0.67 | [-1.00, +3.00] |
| memory_note | segment 3 | 27 | 27 | 1 | 0.33 | +0.67 | [-1.00, +3.00] |
| memory_record | segment 2 | 28 | 28 | 0 | 0.33 | -0.33 | [-1.00, +0.00] |
| memory_record | segment 3 | 28 | 28 | 1 | 0.33 | +0.67 | [-1.00, +3.00] |
| memory_record | segment 4 | 1 | 1 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| memory_both | segment 2 | 28 | 28 | 0 | 0.33 | -0.33 | [-1.00, +0.00] |
| memory_both | segment 3 | 28 | 28 | 1 | 0.33 | +0.67 | [+0.00, +2.00] |
| single_nocap | calls 11-20 | 21 | 21 | 0 | 0.25 | -0.25 | [-0.75, +0.00] |
| single_nocap | calls 21-30 | 17 | 17 | 0 | 0.25 | -0.25 | [-0.75, +0.00] |

## 3. First segments with memory from other challenges

Reading rule: per challenge, the share of the arm's first segments with the event minus the share among the pooled first segments (`retry`, `memory_note`, `memory_record`, `memory_both`), averaged over the challenges both have, in percentage points; above zero means that the arm's first segments got the event more often. Interval and exact two-sided sign test over challenges as in experiments/factorial.py.

### solved

No row (no finished units, or no challenge shared with the pool): `retry_lessons`, `retry_lessons_others`, `retry_cases_others`, `memory_both_lessons`, `memory_both_lessons_others`.

### surfaced

No row (no finished units, or no challenge shared with the pool): `retry_lessons`, `retry_lessons_others`, `retry_cases_others`, `memory_both_lessons`, `memory_both_lessons_others`.

`hazard.csv` holds every row of these tables (column `table`: 1, 2, 3, or `pool` for the per-challenge counts of pooled first segments). Rates and shares there are fractions; the interval of table 2 is in events.
