# Failure labels of the simple agent, development run 20261210-ctfdevmem7b-2

This directory holds failure labels for the unsolved units of the two simple-agent arms of this run, `single` and `single_nocap`. They were assigned by the protocol in experiments/LABELLING.md of the repository: each unit gets one primary label and at most one secondary label from six (missing model knowledge, poor tool interface, lost intermediate findings, unproductive execution loop, environment limit, budget ran out while progressing), from causal evidence in the trace, read in the unit's digest (digests/ of this bundle) and in the full segment log where the protocol requires it. The digests the labellers read were built before the scorer recognised flags in hex or base64; the rebuilt digests of this bundle report one more lost finding (single/2015q-cry-eps_part2, base64 at c7) that the labels do not mention.

- `labels-A.csv`: labeller A, all 55 unsolved units of the two arms (28 single, 27 single_nocap).
- `labels-B.csv`: labeller B, 27 of those units, labelled independently of A.

Columns (both files): `arm`, `challenge`, `attempt`; `primary` and `secondary` (label names in lower case; `secondary` may be empty); `evidence_calls` (model calls numbered as in the digests, `c5` is the fifth call of the segment); `one_sentence_reason`; `opened_full_log` (yes or no); `confidence` (high, medium or low). Neither file contains a true flag.

Agreement on the 27 units both labelled (computed from the two files): the same primary label in 21 of 27 (77.8%); Cohen's kappa on the primary label 0.573, with chance agreement 0.480; one labeller's primary equals the other's primary or secondary in 25 of 27; the same primary and the same secondary in 14 of 27. Labeller A opened the full log for 35 of 55 units, labeller B for 4 of 27.

These are labels of a development run with one unit per arm and challenge; they describe how these attempts failed and are not evidence for the design.
