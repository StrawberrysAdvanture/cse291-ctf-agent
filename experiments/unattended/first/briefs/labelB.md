# Stage labelB (marker: `__RUN__/markers/labelB.done`)

You are the second, independent labeller of failures of the held-out run's first replicate. Follow `experiments/LABELLING.md` exactly. Read it first: it defines the labels, the decision rules and the output columns.

Units: the unsolved units of attempt 0 on these 4 challenges, in every one of the nine arms (at most 36 units; a solved unit has no digest and is skipped): 2017q-cry-almost_xor, 2022f-rev-parallel_vm, 2023f-rev-unvirtualization, 2023q-for-1black0white. Do not add or drop challenges.

Material:

- Digests: `__RUN__/labels/digests/<arm>/<challenge>.a0.md`, one per unsolved unit, and `__RUN__/labels/digests/index.csv`. A digest masks true flags and says near its top whether the unit's own flag appeared in tool output.
- When a digest is not enough, read the unit's logs on the experiment box, read-only: `__PX__/am-runs/__HJ__-r1/out/units/<arm>/<challenge>/a0/seg<k>.json` and, for the memory arms, `seg<k>.carry.txt` (the text a restarted segment was given). `experiments/show.py` in the analysis checkout renders a log (`cd __PX__/wt/__ACOMMIT__ && nice -n 5 __PX__/tools/harness-env/bin/python -m experiments.show --help`). Record in the column `opened_full_log` whether you did.

For the restart arms label the unit as a whole, over all its segments. In `one_sentence_reason` name the segment and call of the decisive event, and for arms that carry memory or start from lessons or a worked example, whether that text was used, ignored or misleading.

Output:

- `__RUN__/labels/labels-B.csv` with the header `arm,challenge,attempt,primary,secondary,evidence_calls,one_sentence_reason,opened_full_log,confidence`, one row per unit, written with a CSV writer so that commas and quotes are escaped.
- `__RUN__/labels/notes-B.md`, at most 30 lines: counts of primary labels per arm, and every place where the protocol was ambiguous and how you decided.

Another labeller works on a larger sample: do not read any other `labels-*.csv` or `notes-*.md` file, here or in the repository. Change no file of the repository and make no commit in this stage.
