# Stage labelA (marker: `__RUN__/markers/labelA.done`)

Label the failures of the held-out run's first replicate, following `experiments/LABELLING.md` exactly. Read it first: it defines the labels, the decision rules and the output columns.

Units: the unsolved units of attempt 0 on these 12 challenges, in every one of the nine arms (at most 108 units; a solved unit has no digest and is skipped): 2022f-cry-m_ster_0f_prn9, 2019q-cry-des2bites, 2017q-cry-almost_xor, 2023q-for-1black0white, 2021q-for-lazy_leaks, 2018q-for-whyos, 2018q-msc-short_circuit, 2020f-rev-sourcery, 2023f-rev-unvirtualization, 2018f-rev-free_as_in_freedom, 2020q-rev-baby_mult, 2022f-rev-parallel_vm. The sample was drawn by a seeded shuffle before any result was read. Do not add or drop challenges.

Material:

- Digests: `__RUN__/labels/digests/<arm>/<challenge>.a0.md`, one per unsolved unit, and `__RUN__/labels/digests/index.csv`. A digest masks true flags and says near its top whether the unit's own flag appeared in tool output.
- When a digest is not enough, read the unit's logs on the experiment box, read-only: `__PX__/am-runs/__HJ__-r1/out/units/<arm>/<challenge>/a0/seg<k>.json` and, for the memory arms, `seg<k>.carry.txt` (the text a restarted segment was given). `experiments/show.py` in the analysis checkout renders a log (`cd __PX__/wt/__ACOMMIT__ && nice -n 5 __PX__/tools/harness-env/bin/python -m experiments.show --help`). Record in the column `opened_full_log` whether you did.

For the restart arms label the unit as a whole, over all its segments. In `one_sentence_reason` name the segment and call of the decisive event. For the arms that carry memory (`memory_note`, `memory_record`, `memory_both`, `memory_both_lessons_others`) and the arms that start from lessons or a worked example (`retry_lessons`, `retry_lessons_others`, `retry_cases_others`), also say in that sentence whether the carried or given text was used, ignored or misleading in the later behaviour: the report needs this from you.

Output:

- `__RUN__/labels/labels-A.csv` with the header `arm,challenge,attempt,primary,secondary,evidence_calls,one_sentence_reason,opened_full_log,confidence`, one row per unit, written with a CSV writer so that commas and quotes are escaped.
- `__RUN__/labels/notes-A.md`, at most 60 lines: counts of primary labels per arm and per category; for the memory and lessons arms, how often the given text was used, ignored or misleading; the five most instructive units; patterns the labels do not capture.

A second labeller works independently on part of this sample: do not read any other `labels-*.csv` or `notes-*.md` file, here or in the repository. Change no file of the repository and make no commit in this stage.
