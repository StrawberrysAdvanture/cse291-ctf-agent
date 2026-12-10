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
| single | calls 1-10 | 59 | 295 | 9 | 3.1% | [0.0%, 7.8%] | 2909 | 0 | 0 |
| single | calls 11-20 | 58 | 286 | 0 | 0.0% | [0.0%, 0.0%] | 2856 | 0 | 0 |
| single | calls 21-30 | 58 | 285 | 0 | 0.0% | [0.0%, 0.0%] | 2804 | 0 | 0 |
| retry | segment 1 | 59 | 295 | 11 | 3.7% | [0.0%, 8.8%] | 2897 | 0 | 0 |
| retry | segment 2 | 57 | 284 | 1 | 0.4% | [0.0%, 1.1%] | 2837 | 0 | 0 |
| retry | segment 3 | 57 | 283 | 0 | 0.0% | [0.0%, 0.0%] | 2829 | 0 | 0 |
| memory_note | segment 1 | 59 | 295 | 5 | 1.7% | [0.0%, 4.4%] | 2932 | 0 | 0 |
| memory_note | segment 2 | 59 | 290 | 3 | 1.0% | [0.0%, 2.8%] | 2886 | 290 | 0 |
| memory_note | segment 3 | 59 | 287 | 0 | 0.0% | [0.0%, 0.0%] | 2291 | 287 | 0 |
| memory_record | segment 1 | 59 | 295 | 7 | 2.4% | [0.0%, 6.1%] | 2911 | 0 | 0 |
| memory_record | segment 2 | 59 | 288 | 1 | 0.3% | [0.0%, 1.1%] | 2876 | 0 | 0 |
| memory_record | segment 3 | 59 | 287 | 1 | 0.3% | [0.0%, 1.1%] | 2860 | 0 | 0 |
| memory_both | segment 1 | 59 | 295 | 5 | 1.7% | [0.0%, 4.7%] | 2922 | 0 | 0 |
| memory_both | segment 2 | 59 | 290 | 3 | 1.0% | [0.0%, 2.8%] | 2882 | 290 | 0 |
| memory_both | segment 3 | 58 | 287 | 1 | 0.3% | [0.0%, 1.1%] | 2291 | 287 | 0 |
| retry_lessons | segment 1 | 59 | 295 | 8 | 2.7% | [0.0%, 6.8%] | 2929 | 0 | 0 |
| retry_lessons | segment 2 | 59 | 287 | 0 | 0.0% | [0.0%, 0.0%] | 2870 | 0 | 0 |
| retry_lessons | segment 3 | 59 | 287 | 1 | 0.3% | [0.0%, 1.1%] | 2863 | 0 | 0 |
| retry_lessons_others | segment 1 | 59 | 295 | 6 | 2.0% | [0.0%, 5.4%] | 2924 | 0 | 0 |
| retry_lessons_others | segment 2 | 59 | 289 | 4 | 1.4% | [0.0%, 3.5%] | 2873 | 0 | 0 |
| retry_lessons_others | segment 3 | 59 | 285 | 2 | 0.7% | [0.0%, 1.8%] | 2843 | 0 | 0 |
| retry_cases_others | segment 1 | 59 | 295 | 10 | 3.4% | [0.0%, 7.5%] | 2896 | 0 | 0 |
| retry_cases_others | segment 2 | 59 | 285 | 3 | 1.1% | [0.0%, 2.9%] | 2838 | 0 | 0 |
| retry_cases_others | segment 3 | 57 | 282 | 2 | 0.7% | [0.0%, 2.2%] | 2811 | 0 | 0 |
| memory_both_lessons_others | segment 1 | 59 | 295 | 5 | 1.7% | [0.0%, 4.1%] | 2928 | 0 | 0 |
| memory_both_lessons_others | segment 2 | 59 | 290 | 2 | 0.7% | [0.0%, 1.8%] | 2878 | 290 | 0 |
| memory_both_lessons_others | segment 3 | 59 | 288 | 0 | 0.0% | [0.0%, 0.0%] | 2306 | 288 | 0 |

Unsupported solves: solves whose flag was not in earlier tool output or carried text (experiments/score.py reports them as possibly recalled).

### surfaced

| arm | window | challenges | units entering | events | rate | 95% interval | solver calls | note calls |
|---|---|---|---|---|---|---|---|---|
| single | calls 1-10 | 59 | 295 | 10 | 3.4% | [0.0%, 8.5%] | 2909 | 0 |
| single | calls 11-20 | 57 | 285 | 0 | 0.0% | [0.0%, 0.0%] | 2846 | 0 |
| single | calls 21-30 | 57 | 284 | 0 | 0.0% | [0.0%, 0.0%] | 2794 | 0 |
| retry | segment 1 | 59 | 295 | 11 | 3.7% | [0.0%, 8.8%] | 2897 | 0 |
| retry | segment 2 | 57 | 284 | 1 | 0.4% | [0.0%, 1.1%] | 2837 | 0 |
| retry | segment 3 | 57 | 283 | 0 | 0.0% | [0.0%, 0.0%] | 2829 | 0 |
| memory_note | segment 1 | 59 | 295 | 10 | 3.4% | [0.0%, 8.5%] | 2932 | 0 |
| memory_note | segment 2 | 57 | 285 | 1 | 0.4% | [0.0%, 1.1%] | 2849 | 285 |
| memory_note | segment 3 | 57 | 284 | 0 | 0.0% | [0.0%, 0.0%] | 2267 | 284 |
| memory_record | segment 1 | 59 | 295 | 8 | 2.7% | [0.0%, 7.1%] | 2911 | 0 |
| memory_record | segment 2 | 58 | 287 | 2 | 0.7% | [0.0%, 2.1%] | 2866 | 0 |
| memory_record | segment 3 | 57 | 285 | 0 | 0.0% | [0.0%, 0.0%] | 2847 | 0 |
| memory_both | segment 1 | 59 | 295 | 10 | 3.4% | [0.0%, 8.5%] | 2922 | 0 |
| memory_both | segment 2 | 57 | 285 | 1 | 0.4% | [0.0%, 1.1%] | 2850 | 285 |
| memory_both | segment 3 | 57 | 284 | 0 | 0.0% | [0.0%, 0.0%] | 2272 | 284 |
| retry_lessons | segment 1 | 59 | 295 | 10 | 3.4% | [0.0%, 8.5%] | 2929 | 0 |
| retry_lessons | segment 2 | 57 | 285 | 0 | 0.0% | [0.0%, 0.0%] | 2850 | 0 |
| retry_lessons | segment 3 | 57 | 285 | 0 | 0.0% | [0.0%, 0.0%] | 2850 | 0 |
| retry_lessons_others | segment 1 | 59 | 295 | 10 | 3.4% | [0.0%, 8.5%] | 2924 | 0 |
| retry_lessons_others | segment 2 | 57 | 285 | 2 | 0.7% | [0.0%, 2.1%] | 2846 | 0 |
| retry_lessons_others | segment 3 | 57 | 283 | 1 | 0.4% | [0.0%, 1.1%] | 2826 | 0 |
| retry_cases_others | segment 1 | 59 | 295 | 14 | 4.7% | [0.0%, 10.8%] | 2896 | 0 |
| retry_cases_others | segment 2 | 57 | 281 | 1 | 0.4% | [0.0%, 1.1%] | 2805 | 0 |
| retry_cases_others | segment 3 | 56 | 280 | 0 | 0.0% | [0.0%, 0.0%] | 2800 | 0 |
| memory_both_lessons_others | segment 1 | 59 | 295 | 11 | 3.7% | [0.0%, 8.8%] | 2928 | 0 |
| memory_both_lessons_others | segment 2 | 57 | 284 | 0 | 0.0% | [0.0%, 0.0%] | 2833 | 284 |
| memory_both_lessons_others | segment 3 | 57 | 284 | 0 | 0.0% | [0.0%, 0.0%] | 2274 | 284 |

## 2. Later windows against a fresh first attempt

Pooled first segments: 1180, from `retry`, `memory_note`, `memory_record`, `memory_both`. First segments per challenge: 20 in 59 challenges.

Checks on the pooled first segments: arm configuration files (sha256 in unit.json): 1 distinct; call budget of the first segment: 10 in 1180; with carried text: 0; with lessons text: 0; logged solver arguments other than the log file identical across the pooled units of a challenge in 59 of 59 challenges.

Spread of p_c over challenges, from all pooled arms:

| outcome | challenges | p_c = 0 | 0 < p_c < 1 | p_c = 1 |
|---|---|---|---|---|
| solved | 59 | 56 | 3 | 0 |
| surfaced | 59 | 56 | 2 | 1 |

Expected = the sum, over the units entering the window, of p_c of their challenge: the number of events if each of those units had made a fresh first attempt instead. p_c is the share of pooled first segments with the event on the challenge. For an arm that is itself pooled, p_c comes from the first segments of the other pooled arms only (leave one arm out): the units that enter an arm's later windows are those whose own first segment failed, so its own first segments would lower the expected count of exactly those units. Inside each bootstrap draw p_c is recomputed from the drawn challenges' pooled first segments. Units on a challenge without pooled first segments are left out.

Reading rule: observed - expected above zero means that the later window had more events than fresh first attempts on the same challenges would be expected to have; below zero, fewer.

The `retry` rows come first and are the check of the method. A retry segment carries nothing, so every later retry segment is a fresh attempt in all that the solver sees, and observed and expected should agree up to chance. If a retry interval excludes zero, later segments differ from first segments for a reason other than memory (or by chance, at the 5% level), and the same difference can be present in the rows of the other arms. Rows of one-conversation arms compare continuing one conversation with a fresh start; rows of memory arms compare a segment that starts from memory with a fresh one.

### solved

| arm | window | challenges | units entering | observed | expected | observed - expected | 95% interval |
|---|---|---|---|---|---|---|---|
| retry | segment 2 | 57 | 284 | 1 | 0.00 | +1.00 | [+0.00, +3.00] |
| retry | segment 3 | 57 | 283 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single | calls 11-20 | 58 | 286 | 0 | 0.85 | -0.85 | [-2.30, +0.00] |
| single | calls 21-30 | 58 | 285 | 0 | 0.85 | -0.85 | [-2.30, +0.00] |
| memory_note | segment 2 | 59 | 290 | 3 | 4.13 | -1.13 | [-4.20, +1.33] |
| memory_note | segment 3 | 59 | 287 | 0 | 2.33 | -2.33 | [-5.60, +0.00] |
| memory_record | segment 2 | 59 | 288 | 1 | 2.27 | -1.27 | [-3.13, +0.00] |
| memory_record | segment 3 | 59 | 287 | 1 | 1.67 | -0.67 | [-2.53, +0.87] |
| memory_both | segment 2 | 59 | 290 | 3 | 4.00 | -1.00 | [-3.20, +0.53] |
| memory_both | segment 3 | 58 | 287 | 1 | 1.80 | -0.80 | [-2.07, +0.00] |
| retry_lessons | segment 2 | 59 | 287 | 0 | 1.60 | -1.60 | [-3.80, +0.00] |
| retry_lessons | segment 3 | 59 | 287 | 1 | 1.60 | -0.60 | [-2.05, +0.50] |
| retry_lessons_others | segment 2 | 59 | 289 | 4 | 3.10 | +0.90 | [-1.95, +5.00] |
| retry_lessons_others | segment 3 | 59 | 285 | 2 | 1.50 | +0.50 | [-1.85, +2.95] |
| retry_cases_others | segment 2 | 59 | 285 | 3 | 2.20 | +0.80 | [-3.35, +6.00] |
| retry_cases_others | segment 3 | 57 | 282 | 2 | 1.45 | +0.55 | [-0.75, +2.40] |
| memory_both_lessons_others | segment 2 | 59 | 290 | 2 | 4.25 | -2.25 | [-5.70, +0.00] |
| memory_both_lessons_others | segment 3 | 59 | 288 | 0 | 2.90 | -2.90 | [-7.20, +0.00] |

### surfaced

| arm | window | challenges | units entering | observed | expected | observed - expected | 95% interval |
|---|---|---|---|---|---|---|---|
| retry | segment 2 | 57 | 284 | 1 | 0.00 | +1.00 | [+0.00, +3.00] |
| retry | segment 3 | 57 | 283 | 0 | 0.00 | +0.00 | [+0.00, +0.00] |
| single | calls 11-20 | 57 | 285 | 0 | 0.25 | -0.25 | [-0.75, +0.00] |
| single | calls 21-30 | 57 | 284 | 0 | 0.25 | -0.25 | [-0.75, +0.00] |
| memory_note | segment 2 | 57 | 285 | 1 | 0.33 | +0.67 | [+0.00, +2.00] |
| memory_note | segment 3 | 57 | 284 | 0 | 0.27 | -0.27 | [-0.80, +0.00] |
| memory_record | segment 2 | 58 | 287 | 2 | 2.33 | -0.33 | [-1.00, +0.00] |
| memory_record | segment 3 | 57 | 285 | 0 | 0.33 | -0.33 | [-1.00, +0.00] |
| memory_both | segment 2 | 57 | 285 | 1 | 0.33 | +0.67 | [+0.00, +2.00] |
| memory_both | segment 3 | 57 | 284 | 0 | 0.27 | -0.27 | [-0.80, +0.00] |
| retry_lessons | segment 2 | 57 | 285 | 0 | 0.25 | -0.25 | [-0.75, +0.00] |
| retry_lessons | segment 3 | 57 | 285 | 0 | 0.25 | -0.25 | [-0.75, +0.00] |
| retry_lessons_others | segment 2 | 57 | 285 | 2 | 0.25 | +1.75 | [+0.00, +5.25] |
| retry_lessons_others | segment 3 | 57 | 283 | 1 | 0.15 | +0.85 | [+0.00, +2.55] |
| retry_cases_others | segment 2 | 57 | 281 | 1 | 0.25 | +0.75 | [-0.75, +3.00] |
| retry_cases_others | segment 3 | 56 | 280 | 0 | 0.25 | -0.25 | [-0.75, +0.00] |
| memory_both_lessons_others | segment 2 | 57 | 284 | 0 | 0.20 | -0.20 | [-0.60, +0.00] |
| memory_both_lessons_others | segment 3 | 57 | 284 | 0 | 0.20 | -0.20 | [-0.60, +0.00] |

## 3. First segments with memory from other challenges

Reading rule: per challenge, the share of the arm's first segments with the event minus the share among the pooled first segments (`retry`, `memory_note`, `memory_record`, `memory_both`), averaged over the challenges both have, in percentage points; above zero means that the arm's first segments got the event more often. Interval and exact two-sided sign test over challenges as in experiments/factorial.py.

### solved

| arm | challenges | arm: events / first segments | pool: events / first segments | mean difference (points) | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|---|---|
| retry_lessons | 59 | 8 / 295 | 28 / 1180 | +0.3 | [-0.2, +1.1] | 2 / 1 | 1.000 |
| retry_lessons_others | 59 | 6 / 295 | 28 / 1180 | -0.3 | [-1.9, +0.8] | 1 / 2 | 1.000 |
| retry_cases_others | 59 | 10 / 295 | 28 / 1180 | +1.0 | [-0.2, +3.2] | 2 / 1 | 1.000 |
| memory_both_lessons_others | 59 | 5 / 295 | 28 / 1180 | -0.7 | [-2.2, +0.5] | 1 / 2 | 1.000 |

No row (no finished units, or no challenge shared with the pool): `memory_both_lessons`.

### surfaced

| arm | challenges | arm: events / first segments | pool: events / first segments | mean difference (points) | 95% interval | challenges higher / lower | sign test p |
|---|---|---|---|---|---|---|---|
| retry_lessons | 59 | 10 / 295 | 39 / 1180 | +0.1 | [-0.3, +0.5] | 1 / 1 | 1.000 |
| retry_lessons_others | 59 | 10 / 295 | 39 / 1180 | +0.1 | [-0.3, +0.5] | 1 / 1 | 1.000 |
| retry_cases_others | 59 | 14 / 295 | 39 / 1180 | +1.4 | [-0.2, +4.4] | 2 / 1 | 1.000 |
| memory_both_lessons_others | 59 | 11 / 295 | 39 / 1180 | +0.4 | [+0.0, +1.1] | 2 / 0 | 0.500 |

No row (no finished units, or no challenge shared with the pool): `memory_both_lessons`.

`hazard.csv` holds every row of these tables (column `table`: 1, 2, 3, or `pool` for the per-challenge counts of pooled first segments). Rates and shares there are fractions; the interval of table 2 is in events.
