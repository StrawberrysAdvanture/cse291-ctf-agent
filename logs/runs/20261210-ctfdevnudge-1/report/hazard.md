# Events by position in the budget

Table 1 asks, for each arm and each part of the budget (a window), how many of the units that reach the window without the event get it there. Table 2 asks whether a later window gives more or fewer events than a fresh first attempt on the same challenges would: it compares the events observed in the window with the number expected from the share of first segments with the event on each challenge. Table 3 asks whether first segments that start with memory from other challenges get the event more or less often than plain first segments of the same challenges.

Budget: 30 model calls per unit. Windows: for restart arms the counted segments in order (a crashed segment is skipped); for one-conversation arms (`single`, `single_xml`) the calls 1-10, 11-20, ... of the one conversation, where 10 is the segment size of the restart arms in the stored plan, so that a window holds at most 10 solver calls in every arm. Outcomes: `solved`, the scorer's verified submission of the true flag (experiments/score.py); `surfaced`, the true flag, or its inner part of at least 6 characters, first appeared in tool output in the window, or the unit solved in it (the outcome of experiments/factorial.py, placed in a window). Finished units only. Intervals: 95% percentile bootstrap over challenges (challenges resampled with all their units, 10000 draws, seed 291). An interval of width zero means that the resampled challenges hold no variation, for example no event at all; it does not mean the rate is known.

Arms that carry a note written by the model spend one model call of the budget per note, so their later segments hold fewer solver calls than a first segment. The columns `solver calls` and `note calls` of table 1 give the sums over the units entering each window.

Arms of the stored plan with no finished unit, left out of every table: `retry`, `memory_note`, `memory_record`, `memory_both`, `record_flags_only`, `single_nocap`, `retry_lessons`, `memory_both_lessons`, `retry_lessons_others`, `retry_cases_others`, `memory_both_lessons_others`.

## 1. Event rate by window

Reading rule: rate = events / units entering. A unit enters a window when it reaches the window without the event in an earlier window; a lower rate in a later window means that a smaller share of the units still without the event got it there.

### solved

| arm | window | challenges | units entering | events | rate | 95% interval | solver calls | note calls | unsupported solves |
|---|---|---|---|---|---|---|---|---|---|
| single | calls 1-10 | 12 | 12 | 0 | 0.0% | [0.0%, 0.0%] | 120 | 0 | 0 |
| single | calls 11-20 | 12 | 12 | 0 | 0.0% | [0.0%, 0.0%] | 120 | 0 | 0 |
| single | calls 21-30 | 12 | 12 | 0 | 0.0% | [0.0%, 0.0%] | 109 | 0 | 0 |
| single_xml | calls 1-10 | 12 | 12 | 1 | 8.3% | [0.0%, 25.0%] | 117 | 0 | 0 |
| single_xml | calls 11-20 | 11 | 11 | 0 | 0.0% | [0.0%, 0.0%] | 108 | 0 | 0 |
| single_xml | calls 21-30 | 9 | 9 | 0 | 0.0% | [0.0%, 0.0%] | 68 | 0 | 0 |

Unsupported solves: solves whose flag was not in earlier tool output or carried text (experiments/score.py reports them as possibly recalled).

### surfaced

| arm | window | challenges | units entering | events | rate | 95% interval | solver calls | note calls |
|---|---|---|---|---|---|---|---|---|
| single | calls 1-10 | 12 | 12 | 0 | 0.0% | [0.0%, 0.0%] | 120 | 0 |
| single | calls 11-20 | 12 | 12 | 0 | 0.0% | [0.0%, 0.0%] | 120 | 0 |
| single | calls 21-30 | 12 | 12 | 0 | 0.0% | [0.0%, 0.0%] | 109 | 0 |
| single_xml | calls 1-10 | 12 | 12 | 1 | 8.3% | [0.0%, 25.0%] | 117 | 0 |
| single_xml | calls 11-20 | 11 | 11 | 0 | 0.0% | [0.0%, 0.0%] | 108 | 0 |
| single_xml | calls 21-30 | 9 | 9 | 0 | 0.0% | [0.0%, 0.0%] | 68 | 0 |

## 2. Later windows against a fresh first attempt

No finished units in `retry`, `memory_note`, `memory_record`, `memory_both`: there is no estimate of a fresh first attempt and no table.

## 3. First segments with memory from other challenges

Reading rule: per challenge, the share of the arm's first segments with the event minus the share among the pooled first segments (none), averaged over the challenges both have, in percentage points; above zero means that the arm's first segments got the event more often. Interval and exact two-sided sign test over challenges as in experiments/factorial.py.

### solved

No row (no finished units, or no challenge shared with the pool): `retry_lessons`, `retry_lessons_others`, `retry_cases_others`, `memory_both_lessons`, `memory_both_lessons_others`.

### surfaced

No row (no finished units, or no challenge shared with the pool): `retry_lessons`, `retry_lessons_others`, `retry_cases_others`, `memory_both_lessons`, `memory_both_lessons_others`.

`hazard.csv` holds every row of these tables (column `table`: 1, 2, 3, or `pool` for the per-challenge counts of pooled first segments). Rates and shares there are fractions; the interval of table 2 is in events.
