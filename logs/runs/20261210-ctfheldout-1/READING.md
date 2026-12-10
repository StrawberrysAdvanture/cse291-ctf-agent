# Reading of the held-out bundle `20261210-ctfheldout-1` (5 replicates)

This directory is the published record of the held-out comparison of branch `autoresearch`: the
team's model, Qwen2.5-7B-Instruct (AWQ weights), on 59 file-only NYU CTF Bench test challenges,
nine arms that differ in what a restarted attempt is given, 30 model calls per unit, 5 replicates.
This file reads the bundle for someone who has not seen the report (`logs/phase2-report.md`).
Every number names its file; file names are relative to this directory.

## The run and the bundle

- Job: `20261210-ctfheldout-1`, read through its view of the first 5 replicates,
  `20261210-ctfheldout-1-r5` (README.md). `REPLICATES` holds 5. The job ran from commit a6f46d8
  (COMMIT) and started at 2026-12-10T00:54:18Z (README.md); its `run.log` on the GPU box, which is
  not in the bundle, ends with `JOB_DONE` at 2026-12-10T10:10:32Z.
- Units: 295 done per arm, 0 error, 0 missing, 2,655 in all; a unit is one attempt of one arm on
  one challenge (README.md; memory/memory_summary.md).
- Budget: 30 model calls per unit; the restart arms run segments of 10 calls, each a new sandbox
  and a new conversation; the smallest segment is 5 calls; a segment may run 2400 s (README.md).
- Arms (README.md): `single` (one conversation of 30 calls); `retry` (restarts carry nothing);
  `memory_note`, `memory_record`, `memory_both` (a restart carries the model's note, a record built
  by code from tool output, or both); `retry_lessons`, `retry_lessons_others` and
  `retry_cases_others` (nothing carried; lessons or one worked example from other challenges in
  every first message); `memory_both_lessons_others` (record, note and other models' lessons).
- Code that built the bundle: `experiments/publish.sh` from the analysis checkout at commit bfdc250
  with two lines of the home-path check (in `experiments/sanitize.py` and `experiments/publish.sh`)
  corrected in place; the corrected lines are commit e4c7839 on branch `autoresearch-round2`.
  `COMMIT` names the job's commit, not the analysis code.
- Leak scan: `CHECK.txt` ends with `RESULT: clean`. It scanned 2592 files outside the trace
  archive and 14868 inside it at 2026-12-10T10:35:18Z, and counts 0 bundle files outside the
  archive that contain a true flag (CHECK.txt).
- Added after the scan. `report/secondary_contrasts.md`, `report/secondary_contrasts.csv` and
  `report/secondary_contrasts.vs-memory_both.md` were written into this directory after the
  bundle's own leak scan ran, by `experiments/secondary_contrasts.py`; `CHECK.txt` does not cover
  them and the table of contents in `README.md` does not list them. `labels/` (the failure labels)
  and this file were also added after the bundle was built, and `README.md` does not list them.
- `digests/`: `digests/index.csv` lists the 2565 unsolved units of all five replicates; this copy
  holds the 515 digest files of the first replicate only.

## Solves

| Arm | Solved units of 295 | Solve rate [95% Wilson] | Challenges solved at least once / in all 5 |
|---|---|---|---|
| single | 9 | 3.1% [1.6, 5.7] | 2 / 1 |
| retry | 12 | 4.1% [2.3, 7.0] | 3 / 2 |
| memory_note | 8 | 2.7% [1.4, 5.3] | 3 / 0 |
| memory_record | 9 | 3.1% [1.6, 5.7] | 2 / 1 |
| memory_both | 9 | 3.1% [1.6, 5.7] | 2 / 1 |
| retry_lessons | 9 | 3.1% [1.6, 5.7] | 2 / 1 |
| retry_lessons_others | 12 | 4.1% [2.3, 7.0] | 3 / 1 |
| retry_cases_others | 15 | 5.1% [3.1, 8.2] | 3 / 3 |
| memory_both_lessons_others | 7 | 2.4% [1.2, 4.8] | 3 / 0 |

Source: report/summary.md. The Wilson interval treats the 295 units of an arm as independent;
the attempts of one challenge are not (figures/figures.md, caption of `solve_rate.png`).

- The 90 solved units are on 4 challenges: 2023q-rev-baby_s_first 40, 2023q-rev-baby_s_third 38,
  2023q-rev-rebug_1 7 (retry, memory_note, retry_lessons_others, memory_both_lessons_others) and
  2021q-for-lazy_leaks 5 (retry_cases_others only) (report/per_challenge.csv). No arm solved a
  crypto or a misc challenge (report/summary.md, "By category").
- The scorer found 0 unsupported solves (flag never seen before it was submitted) and 0 solves whose
  flag was seen only encoded, in every arm; all 90 have the seen form `plain`
  (report/summary.md; report/units.csv, column `flag_seen_form`).

## Contrasts over challenges

report/factorial.md gives, over the 59 challenges, the mean difference of per-challenge means
with a 95% bootstrap interval (10,000 draws, seed 291) and a sign test, for solved units, units
with the flag in tool output (`surfaced`) and calls used.

- None of the 38 contrasts on solved and surfaced has an interval that excludes zero; none can be
  told apart from zero. On solved no sign test gives p below 0.250 (report/factorial.md).
- The 2x2 of record and note, on solved: record effect -0.3 [-1.5, +0.5], note effect -0.7
  [-1.9, +0.0], interaction +1.4 [+0.0, +3.1] points (report/factorial.md).
- Against retry, on solved: memory_note -1.4 [-3.1, +0.0], memory_record -1.0 [-2.7, +0.0],
  memory_both -1.0 [-2.7, +0.0], retry_lessons -1.0 [-2.7, +0.0], retry_lessons_others +0.0
  [-1.0, +1.0], retry_cases_others +1.0 [-2.0, +5.1], memory_both_lessons_others -1.7
  [-4.1, +0.0] points; memory_both_lessons_others - memory_both -0.7 [-2.4, +0.7]
  (report/factorial.md).
- retry - single on solved: +1.0 [+0.0, +2.7] points (report/factorial.md).
- Calls used: every contrast lies between -0.33 and +0.43 calls; nine intervals exclude zero, all
  positive; three lower bounds print as +0.00 or -0.00 and are given unrounded in
  report/factorial.csv.
- report/hazard.md compares later segments with fresh first attempts on the same challenges. Its
  method check, the retry rows, has one event (+1.00 [+0.00, +3.00] in segment 2), and every
  interval of its table 2 includes zero. In its table 3, first segments that start with lessons or
  a worked example are compared with plain first segments, and every interval includes zero.
- The first segments of retry, memory_note, memory_record and memory_both run under identical
  conditions (report/hazard.md, checks of table 2) and solved 11, 5, 7 and 5 of 295 units
  (report/hazard.md, table 1).

## How the arms used their calls and their memory

- Replies without a tool call: single 4092 of 8569 (47.8%); the restart arms 22.0%
  (retry_cases_others) to 32.2% (memory_both); retry 26.1% (report/toolless.md).
- Commands in later segments that an earlier segment had already run: retry 18.0% (594/3292); the
  four arms that carry a record or a note 25.9% to 34.1%; the three arms that carry nothing between
  segments but give lessons or an example 25.5% to 29.2% (memory/memory_summary.md, row 1a).
- Later submissions of an already rejected flag: retry 4.9% (6/123); memory_both 28.2% (33/117);
  memory_record 21.1% (20/95); memory_note 18.8% (22/117) (row 2). The record listed the rejected
  flags, and memory_record, memory_both and memory_both_lessons_others resubmitted 14 of 113, 19 of
  119 and 16 of 145 of them (row 7b).
- Carried text is 0.077 to 0.152 of the size of the transcript it replaces (row 5d); 15.3% to
  16.7% of later notes repeat the previous note word for word (row 6a').
- Later-segment solves with the flag in the carried text: memory_both 4 of 4,
  memory_both_lessons_others 2 of 2, memory_note 2 of 3, memory_record 0 of 2 (row 4b).
- Calls to tools that do not exist: 3.15, 4.40 and 4.43 per 100 tool calls in memory_record,
  memory_both and memory_both_lessons_others, 0.02 to 0.70 in the other arms (report/summary.md).

Contrasts for these shares. memory/memory_summary.md and report/toolless.md give no intervals.
`report/secondary_contrasts.md` gives each arm against retry over challenges, with the method of
report/factorial.md, computed after the run by `experiments/secondary_contrasts.py`; its per-arm
tables equal the bundle's own counts. Its findings:

- Work redone (`redone`, n = 57): every arm is above retry, from +7.93 [+3.97, +11.92]
  (memory_note) to +16.68 [+11.76, +21.53] (memory_record); the three arms that carry nothing
  between segments are above it as well (retry_lessons +8.89 [+5.36, +12.47], retry_cases_others
  +9.63 [+6.03, +13.12], retry_lessons_others +14.12 [+9.58, +18.73]), so a difference from retry
  cannot be credited to the carried text alone.
- Later segments with no new command (`no_new_command`, n = 57): the four carrying arms are above
  retry (memory_note +7.91 [+3.86, +12.11], memory_both +11.23 [+6.32, +16.32],
  memory_both_lessons_others +12.89 [+8.16, +17.89], memory_record +14.91 [+10.35, +19.47]);
  retry_lessons is below it, -4.39 [-8.42, -0.70]; the other two cannot be told apart from it.
- Rejected flags resubmitted (`resubmitted`, n 11 to 18): memory_both +21.04 [+8.79, +34.66] and
  memory_record +12.56 [+1.19, +25.55]; the other arms cannot be told apart from retry.
- Replies without a tool call (`no_tool_replies`, n = 59): single +21.24 [+17.76, +24.68]; the
  four carrying arms are above retry (memory_both_lessons_others +3.70 [+0.49, +7.00],
  memory_record +5.12 [+2.30, +8.07], memory_note +5.43 [+2.97, +7.93], memory_both +6.44
  [+3.54, +9.21]); the other three arms cannot be told apart from retry.
- Calls after the last new distinct action (`after_last_new`, n = 59). The held-out design of
  00:12 UTC names this outcome (worklog, section 8); that design entry was recorded one minute
  after the job started and before any held-out result was read. Its contrast was added after four
  replicates had been read (report Section 8.7). single +30.02 [+26.03, +33.74]; memory_record +3.26
  [+0.35, +6.26]; retry_cases_others -4.19 [-7.47, -0.75]; the others cannot be told apart from
  retry.
- `report/secondary_contrasts.vs-memory_both.md` is used only for the rows
  memory_both_lessons_others - memory_both, the pair fixed before the results.

## Failure labels (labels/)

- Labeller A labelled 107 unsolved units of the first replicate on 12 pre-drawn challenges, all
  with the full log opened; primary labels: missing model knowledge 49, unproductive execution
  loop 48, poor tool interface 10 (labels/notes-A.md, labels/labels-A.csv).
- Labeller B labelled 36 of them; the primary label agreed in 28 of 36, Cohen's kappa 0.656
  (labels/agreement.txt).
- In the labelled units the carried note misled in 10 of 12 units of memory_note, memory_both and
  memory_both_lessons_others each; the record was ignored in 7 and mixed in 5 of 12 memory_record
  units (labels/notes-A.md).

## What the bundle cannot show

- The solve counts are small and on few challenges, so only large differences could be detected;
  a null result here is not a finding of equivalence.
- Three of the four solved challenges have the flag verbatim in a listed file (the report's
  Section 3.5); they hold 83 of the 90 solved units (report/per_challenge.csv).
- One model and serving setup; file-only challenges; public flags that may be in training data.
