# Events by position in the budget

Table 1 asks, for each arm and each part of the budget (a window), how many of the units that reach the window without the event get it there. Table 2 asks whether a later window gives more or fewer events than a fresh first attempt on the same challenges would: it compares the events observed in the window with the number expected from the share of first segments with the event on each challenge. Table 3 asks whether first segments that start with memory from other challenges get the event more or less often than plain first segments of the same challenges.

Budget: 30 model calls per unit. Windows: for restart arms the counted segments in order (a crashed segment is skipped); for one-conversation arms (`single_team_harness`, `single_team_memory`) the calls 1-10, 11-20, ... of the one conversation, where 10 is the segment size of the restart arms in the stored plan, so that a window holds at most 10 solver calls in every arm. Outcomes: `solved`, the scorer's verified submission of the true flag (experiments/score.py); `surfaced`, the true flag, or its inner part of at least 6 characters, first appeared in tool output in the window, or the unit solved in it (the outcome of experiments/factorial.py, placed in a window). Finished units only. Intervals: 95% percentile bootstrap over challenges (challenges resampled with all their units, 10000 draws, seed 291). An interval of width zero means that the resampled challenges hold no variation, for example no event at all; it does not mean the rate is known.

Arms that carry a note written by the model spend one model call of the budget per note, so their later segments hold fewer solver calls than a first segment. The columns `solver calls` and `note calls` of table 1 give the sums over the units entering each window.

## 1. Event rate by window

Reading rule: rate = events / units entering. A unit enters a window when it reaches the window without the event in an earlier window; a lower rate in a later window means that a smaller share of the units still without the event got it there.

### solved

| arm | window | challenges | units entering | events | rate | 95% interval | solver calls | note calls | unsupported solves |
|---|---|---|---|---|---|---|---|---|---|
| retry | segment 1 | 59 | 177 | 2 | 1.1% | [0.0%, 3.4%] | 1759 | 0 | 0 |
| retry | segment 2 | 59 | 175 | 2 | 1.1% | [0.0%, 2.9%] | 1738 | 0 | 0 |
| retry | segment 3 | 58 | 173 | 2 | 1.2% | [0.0%, 3.5%] | 1723 | 0 | 0 |
| retry_pool | segment 1 | 59 | 177 | 10 | 5.6% | [1.1%, 11.9%] | 1716 | 0 | 0 |
| retry_pool | segment 2 | 57 | 167 | 1 | 0.6% | [0.0%, 1.9%] | 1666 | 0 | 0 |
| retry_pool | segment 3 | 56 | 166 | 0 | 0.0% | [0.0%, 0.0%] | 1660 | 0 | 0 |
| retry_pool_history | segment 1 | 59 | 177 | 8 | 4.5% | [0.6%, 10.2%] | 1718 | 0 | 0 |
| retry_pool_history | segment 2 | 57 | 169 | 3 | 1.8% | [0.0%, 4.8%] | 1676 | 0 | 0 |
| retry_pool_history | segment 3 | 56 | 166 | 1 | 0.6% | [0.0%, 1.9%] | 1652 | 0 | 0 |
| retry_skills | segment 1 | 59 | 177 | 5 | 2.8% | [0.0%, 7.3%] | 1739 | 0 | 0 |
| retry_skills | segment 2 | 58 | 172 | 1 | 0.6% | [0.0%, 1.8%] | 1715 | 0 | 0 |
| retry_skills | segment 3 | 57 | 171 | 0 | 0.0% | [0.0%, 0.0%] | 1710 | 0 | 0 |
| retry_team_notes | segment 1 | 59 | 177 | 6 | 3.4% | [0.0%, 8.5%] | 1742 | 0 | 0 |
| retry_team_notes | segment 2 | 57 | 171 | 0 | 0.0% | [0.0%, 0.0%] | 1710 | 0 | 0 |
| retry_team_notes | segment 3 | 57 | 171 | 0 | 0.0% | [0.0%, 0.0%] | 1710 | 0 | 0 |
| single_team_harness | calls 1-10 | 59 | 177 | 4 | 2.3% | [0.0%, 5.1%] | 1751 | 0 | 0 |
| single_team_harness | calls 11-20 | 59 | 171 | 1 | 0.6% | [0.0%, 1.8%] | 1670 | 0 | 0 |
| single_team_harness | calls 21-30 | 59 | 162 | 0 | 0.0% | [0.0%, 0.0%] | 1541 | 0 | 0 |
| single_team_memory | calls 1-10 | 59 | 177 | 4 | 2.3% | [0.0%, 6.2%] | 1753 | 0 | 0 |
| single_team_memory | calls 11-20 | 58 | 173 | 0 | 0.0% | [0.0%, 0.0%] | 1730 | 0 | 0 |
| single_team_memory | calls 21-30 | 58 | 173 | 0 | 0.0% | [0.0%, 0.0%] | 1730 | 0 | 0 |

Unsupported solves: solves whose flag was not in earlier tool output or carried text (experiments/score.py reports them as possibly recalled).

### surfaced

| arm | window | challenges | units entering | events | rate | 95% interval | solver calls | note calls |
|---|---|---|---|---|---|---|---|---|
| retry | segment 1 | 59 | 177 | 6 | 3.4% | [0.0%, 8.5%] | 1759 | 0 |
| retry | segment 2 | 57 | 171 | 0 | 0.0% | [0.0%, 0.0%] | 1710 | 0 |
| retry | segment 3 | 57 | 171 | 0 | 0.0% | [0.0%, 0.0%] | 1710 | 0 |
| retry_pool | segment 1 | 59 | 177 | 10 | 5.6% | [1.1%, 11.9%] | 1716 | 0 |
| retry_pool | segment 2 | 57 | 167 | 1 | 0.6% | [0.0%, 1.9%] | 1666 | 0 |
| retry_pool | segment 3 | 56 | 166 | 1 | 0.6% | [0.0%, 1.9%] | 1660 | 0 |
| retry_pool_history | segment 1 | 59 | 177 | 8 | 4.5% | [0.6%, 10.2%] | 1718 | 0 |
| retry_pool_history | segment 2 | 57 | 169 | 3 | 1.8% | [0.0%, 4.8%] | 1676 | 0 |
| retry_pool_history | segment 3 | 56 | 166 | 1 | 0.6% | [0.0%, 1.9%] | 1652 | 0 |
| retry_skills | segment 1 | 59 | 177 | 6 | 3.4% | [0.0%, 8.5%] | 1739 | 0 |
| retry_skills | segment 2 | 57 | 171 | 0 | 0.0% | [0.0%, 0.0%] | 1710 | 0 |
| retry_skills | segment 3 | 57 | 171 | 0 | 0.0% | [0.0%, 0.0%] | 1710 | 0 |
| retry_team_notes | segment 1 | 59 | 177 | 6 | 3.4% | [0.0%, 8.5%] | 1742 | 0 |
| retry_team_notes | segment 2 | 57 | 171 | 0 | 0.0% | [0.0%, 0.0%] | 1710 | 0 |
| retry_team_notes | segment 3 | 57 | 171 | 0 | 0.0% | [0.0%, 0.0%] | 1710 | 0 |
| single_team_harness | calls 1-10 | 59 | 177 | 6 | 3.4% | [0.0%, 7.9%] | 1751 | 0 |
| single_team_harness | calls 11-20 | 58 | 169 | 0 | 0.0% | [0.0%, 0.0%] | 1659 | 0 |
| single_team_harness | calls 21-30 | 58 | 161 | 0 | 0.0% | [0.0%, 0.0%] | 1531 | 0 |
| single_team_memory | calls 1-10 | 59 | 177 | 4 | 2.3% | [0.0%, 6.2%] | 1753 | 0 |
| single_team_memory | calls 11-20 | 58 | 173 | 0 | 0.0% | [0.0%, 0.0%] | 1730 | 0 |
| single_team_memory | calls 21-30 | 58 | 173 | 0 | 0.0% | [0.0%, 0.0%] | 1730 | 0 |

## 2. Later windows against a fresh first attempt

No finished units in `memory_note`, `memory_record`, `memory_both`; the pool is `retry`.

Pooled first segments: 177, from `retry`. First segments per challenge: 3 in 59 challenges.

Checks on the pooled first segments: arm configuration files (sha256 in unit.json): 1 distinct; call budget of the first segment: 10 in 177; with carried text: 0; with lessons text: 0; logged solver arguments other than the log file identical across the pooled units of a challenge in 59 of 59 challenges.

Spread of p_c over challenges, from all pooled arms:

| outcome | challenges | p_c = 0 | 0 < p_c < 1 | p_c = 1 |
|---|---|---|---|---|
| solved | 59 | 58 | 1 | 0 |
| surfaced | 59 | 57 | 0 | 2 |

Expected = the sum, over the units entering the window, of p_c of their challenge: the number of events if each of those units had made a fresh first attempt instead. p_c is the share of pooled first segments with the event on the challenge. For an arm that is itself pooled, p_c comes from the first segments of the other pooled arms only (leave one arm out): the units that enter an arm's later windows are those whose own first segment failed, so its own first segments would lower the expected count of exactly those units. Inside each bootstrap draw p_c is recomputed from the drawn challenges' pooled first segments. Units on a challenge without pooled first segments are left out.

Reading rule: observed - expected above zero means that the later window had more events than fresh first attempts on the same challenges would be expected to have; below zero, fewer.

The `retry` rows come first and are the check of the method. A retry segment carries nothing, so every later retry segment is a fresh attempt in all that the solver sees, and observed and expected should agree up to chance. If a retry interval excludes zero, later segments differ from first segments for a reason other than memory (or by chance, at the 5% level), and the same difference can be present in the rows of the other arms. Rows of one-conversation arms compare continuing one conversation with a fresh start; rows of memory arms compare a segment that starts from memory with a fresh one.

### solved

| arm | window | challenges | units entering | observed | expected | observed - expected | 95% interval |
|---|---|---|---|---|---|---|---|
| retry_pool | segment 2 | 57 | 167 | 1 | 0.00 | +1.00 | [+0.00, +3.00] |
| retry_pool | segment 3 | 56 | 166 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_pool_history | segment 2 | 57 | 169 | 3 | 1.33 | +1.67 | [-1.00, +6.00] |
| retry_pool_history | segment 3 | 56 | 166 | 1 | 0.67 | +0.33 | [+0.00, +1.00] |
| retry_skills | segment 2 | 58 | 172 | 1 | 0.00 | +1.00 | [+0.00, +3.00] |
| retry_skills | segment 3 | 57 | 171 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_team_notes | segment 2 | 57 | 171 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_team_notes | segment 3 | 57 | 171 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single_team_harness | calls 11-20 | 59 | 171 | 1 | 1.33 | -0.33 | [-1.00, +0.00] |
| single_team_harness | calls 21-30 | 59 | 162 | 0 | 0.67 | -0.67 | [-2.00, +0.00] |
| single_team_memory | calls 11-20 | 58 | 173 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single_team_memory | calls 21-30 | 58 | 173 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |

No unit entered these windows on a challenge with pooled first segments (left out): `retry` segment 2, `retry` segment 3.

### surfaced

| arm | window | challenges | units entering | observed | expected | observed - expected | 95% interval |
|---|---|---|---|---|---|---|---|
| retry_pool | segment 2 | 57 | 167 | 1 | 1.00 | +0.00 | [-3.00, +3.00] |
| retry_pool | segment 3 | 56 | 166 | 1 | 1.00 | +0.00 | [+0.00, +0.00] |
| retry_pool_history | segment 2 | 57 | 169 | 3 | 2.00 | +1.00 | [-3.00, +6.00] |
| retry_pool_history | segment 3 | 56 | 166 | 1 | 1.00 | +0.00 | [+0.00, +0.00] |
| retry_skills | segment 2 | 57 | 171 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_skills | segment 3 | 57 | 171 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_team_notes | segment 2 | 57 | 171 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| retry_team_notes | segment 3 | 57 | 171 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single_team_harness | calls 11-20 | 58 | 169 | 0 | 1.00 | -1.00 | [-3.00, +0.00] |
| single_team_harness | calls 21-30 | 58 | 161 | 0 | 1.00 | -1.00 | [-3.00, +0.00] |
| single_team_memory | calls 11-20 | 58 | 173 | 0 | 2.00 | -2.00 | [-6.00, +0.00] |
| single_team_memory | calls 21-30 | 58 | 173 | 0 | 2.00 | -2.00 | [-6.00, +0.00] |

No unit entered these windows on a challenge with pooled first segments (left out): `retry` segment 2, `retry` segment 3.

## 3. First segments with memory from other challenges

Reading rule: per challenge, the share of the arm's first segments with the event minus the share among the pooled first segments (`retry`), averaged over the challenges both have, in percentage points; above zero means that the arm's first segments got the event more often. Interval and exact two-sided sign test over challenges as in experiments/factorial.py.

### solved

No row (no finished units, or no challenge shared with the pool): `retry_lessons`, `retry_lessons_others`, `retry_cases_others`, `memory_both_lessons`, `memory_both_lessons_others`.

### surfaced

No row (no finished units, or no challenge shared with the pool): `retry_lessons`, `retry_lessons_others`, `retry_cases_others`, `memory_both_lessons`, `memory_both_lessons_others`.

`hazard.csv` holds every row of these tables (column `table`: 1, 2, 3, or `pool` for the per-challenge counts of pooled first segments). Rates and shares there are fractions; the interval of table 2 is in events.
