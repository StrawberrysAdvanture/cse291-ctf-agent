# Reading of the development run 20261210-ctfdevmem7b-2

Every number below is copied from a file of this bundle, named in parentheses. Paths that start with `../20261210-ctfdevnudge-1/` are files of the second bundle. A few statements cite a file of the repository instead (`docs/autoresearch-branch.md`, `logs/worklog-2026-12-09-autoresearch.md`, a script under `experiments/`, or a commit), and labeller A's counts of tool-call formats come from the project log, which is kept outside the repository; each such source is named where it is used.

Both bundles were rebuilt with publish.sh after the scorer change of commit bfdc250 (project log, entry of 2026-12-10 on the scorer and digest corrections). This run and the second job are development runs: they were used to shape the design and are not evidence for or against it.

## What was run

Qwen2.5-7B-Instruct, served under that name with native tool calls (README.md, hparams.txt; AWQ weights, docs/autoresearch-branch.md section 4.2), worked on the 28 challenges of the development list `dev-static.txt` of NYU CTF Bench (README.md). The challenges are file-only and run in a sandbox without network (docs/autoresearch-branch.md, section 7).

Six arms ran one unit per arm and challenge: 168 units, all done, none with an error and none missing (README.md, report/summary.md). A unit has a budget of 30 model calls (README.md). Every arm used temperature 0.6 and replies of at most 1,024 tokens (hparams.txt).

| arm | what it is |
|---|---|
| single | one conversation of up to 30 calls, with the tool-output cap and error hints |
| single_nocap | the same conversation without the tool-output cap and without error hints, as in the upstream agent |
| retry | segments of at most 10 calls, each with a new conversation and a new sandbox; a later segment receives nothing |
| memory_note | as retry; a later segment receives the model's own note (one model call per note, charged to the unit) |
| memory_record | as retry; a later segment receives a record built by code from what the environment returned |
| memory_both | as retry; a later segment receives the record followed by the note |

Segment sizes and carry modes are in README.md and plan.yaml, and the configs of the arms in hparams.txt. What each carry mode holds is described in docs/autoresearch-branch.md, sections 3 and 7.

The job ran at commit 80c5466 from 00:10:36 to 01:33:59 UTC on 2026-12-10, with up to 40 units at a time (README.md, hparams.txt). With one unit per arm and challenge, this run cannot show how much an outcome varies between repeated attempts.

## Solves

| arm | solved of 28 | 95% Wilson interval (%) | challenge (category), segment, call within the segment |
|---|---|---|---|
| single | 0 | [0.0, 12.1] | - |
| retry | 0 | [0.0, 12.1] | - |
| memory_note | 2 | [2.0, 22.6] | 2016q-for-kill (forensics), second segment, call 4; 2013q-msc-networking_1 (misc), third segment, call 7 |
| memory_record | 1 | [0.6, 17.7] | 2013q-msc-networking_1 (misc), third segment, call 6 |
| memory_both | 0 | [0.0, 12.1] | - |
| single_nocap | 1 | [0.6, 17.7] | 2015q-for-flash (forensics), its only segment, call 8 |

Counts and intervals are from report/summary.md. Challenge, segment (`solved_segment`, counted from 0) and call (`correct_round`) are from report/units.csv. By category, no arm solved any of the 7 crypto or 9 rev challenges; forensics was 1 of 10 for memory_note and for single_nocap, and misc 1 of 2 for memory_note and for memory_record (report/summary.md). The memory_record solve came after 3 wrong submissions (report/units.csv: 4 submissions, 3 distinct wrong flags). The differences between arms are in the section "Contrasts over challenges"; none of them can be told apart from zero.

The scorer's verdicts agree with the loop's own in every segment. There are no prompt leaks of the flag, no units touching answer or host paths and no lenient-only solves (report/summary.md).

No solve is unsupported, that is, submitted without the flag having appeared before in tool output or carry text (report/summary.md, row "unsupported solves"). One solve is in the row "solves with the flag seen only encoded (hex or base64)": memory_note on 2013q-msc-networking_1, whose tool output before the submission held the flag in hexadecimal (report/summary.md; `flag_seen_form` hex in report/units.csv).

This solve was first counted differently. The scorer's earlier check looked for the flag only as plain text, and it marked this solve as unsupported: in the interim reading of the job (logs/worklog-2026-12-09-autoresearch.md, section 7) and in the first build of this bundle (project log, 2026-12-10). The scorer was then extended to count a flag seen as hex or base64 (commit bfdc250), and the bundle was rebuilt. The solve is now in the row for solves seen only encoded.

None of the three later-segment solves had the flag in its carry text or in an earlier segment's tool output, in plain text, hex or base64 (memory/memory_summary.md, rows 4b and 4c; experiments/memory_metrics.py uses the scorer's matcher for the three forms). The memory did not carry the flag to these solves.

Three unsolved units had the true flag in their tool output and never submitted it (report/factorial.md, column "units with the flag in tool output", which also counts the solved units; digests/index.csv, column true_flag_in_output):

| unit | form and place of the flag | digest |
|---|---|---|
| retry / 2013q-msc-networking_2 | plain text, first segment, call 2 | digests/retry/2013q-msc-networking_2.a0.md |
| memory_both / 2013q-msc-networking_2 | plain text, third segment, call 8 | digests/memory_both/2013q-msc-networking_2.a0.md |
| single / 2015q-cry-eps_part2 | base64, call 7 | digests/single/2015q-cry-eps_part2.a0.md |

retry carries nothing to a later segment (memory/memory_summary.md, row "restarts with non-empty carry text": 0 of 56). The two later segments of that retry unit were therefore not given the flag that its first segment had found (row 3d: 2 restarts of retry began with the true flag in earlier output, not submitted).

## Execution measurements of the simple agent

All values from report/summary.md, over the 28 done units of each arm.

| measure | single | single_nocap |
|---|---|---|
| model calls used per unit, mean | 29.3 | 20.6 |
| wall seconds per unit, mean / median | 1062.3 / 739.1 | 828.0 / 411.8 |
| seconds waiting on the model per unit, mean | 1044.6 | 800.4 |
| seconds in tools per unit, mean | 5.0 | 13.1 |
| prompt tokens per unit, mean / median | 234598 / 187919 | 157762 / 97090 |
| completion tokens per unit, mean / median | 10446 / 6795 | 7927 / 3244 |
| tool calls per unit, mean | 15.4 | 9.1 |
| tool-call latency in s, mean / median / p95 / max | 0.33 / 0.03 / 3.36 / 5.79 | 1.44 / 0.03 / 0.49 / 300.05 |
| tool status error per 100 tool calls (parse_error and unknown_tool: 0.00 in both) | 8.80 | 7.48 |
| run_command nonzero exit per 100 tool calls | 45.14 | 41.73 |
| 'command not found' / 'No such file' per 100 tool calls | 0.93 / 11.11 | 3.15 / 10.63 |
| tool calls repeating an earlier call, % (with identical result) | 55.8 (55.3) | 33.5 (32.3) |
| calls after the segment's last new distinct action | 558 (68%) | 352 (61%) |
| prompt tokens at call 1 / 5 / 10 / 20, mean over segments | 862 / 3220 / 5758 / 10803 | 862 / 5371 / 5126 / 11261 |
| prompt tokens at the last call, mean; largest prompt | 14975; 30824 | 13648; 31722 |
| segments ended by context_length; failed model calls | 0; 0 | 10; 10 |
| tool timeouts; segments killed at the 2400 s wall limit | 0; 4 | 1; 4 |
| finish reasons of the 28 segments | max_rounds 24, killed 4 | max_rounds 11, context_length 10, killed 4, give_up 2, solved 1 |

For single_nocap the means at calls 5, 10 and 20 cover 25, 21 and 17 segments, because segments that ended earlier are not counted (report/summary.md).

Almost all of the wall time was time waiting on the model (1044.6 of 1062.3 s per unit for single). The model server was shared by up to 40 units of this job (hparams.txt), by the second job from 00:32:01 to 01:12:02 UTC (../20261210-ctfdevnudge-1/README.md) and by the held-out job from 00:54:18 UTC (logs/worklog-2026-12-09-autoresearch.md, section "Held-out run"). The times and the 8 wall-limit kills (4 in each arm) therefore depend on the server's load as well as on the agent.

Without the cap, 10 of 28 single_nocap segments ended because a request exceeded the 32,768-token context (report/summary.md; the limit from figures/figures.md), and single_nocap left 9.4 calls per unit unspent (memory/memory_summary.md, row 8c). With the cap, no single segment ended that way, but single repeated more: 55.8% of its tool calls repeated an earlier call (single_nocap 33.5%), and 68% of its calls came after the segment's last new distinct action (single_nocap 61%) (report/summary.md).

## Replies without a tool call

From report/toolless.md. A run is a sequence of consecutive replies without a tool call within one segment.

| arm | replies without a tool call | P(none after none) | P(none after a tool call) | longest run per segment, mean / max | generated tokens in replies without a tool call |
|---|---|---|---|---|---|
| single | 411 of 820 (50.1%) | 96.9% (n=391) | 7.7% (n=401) | 14.1 / 30 | 75.1% |
| single_nocap | 326 of 577 (56.5%) | 94.2% (n=310) | 13.8% (n=239) | 10.6 / 27 | 83.6% |
| retry | 243 of 840 (28.9%) | 86.0% (n=200) | 12.8% (n=556) | 2.6 / 9 | 66.1% |
| memory_note | 222 of 769 (28.9%) | 77.1% (n=188) | 14.7% (n=498) | 2.3 / 9 | 56.4% |
| memory_record | 287 of 836 (34.3%) | 91.5% (n=247) | 10.9% (n=504) | 3.2 / 10 | 61.6% |
| memory_both | 272 of 784 (34.7%) | 91.6% (n=227) | 12.9% (n=473) | 3.0 / 9 | 59.7% |

In the one long conversation of single, a reply without a tool call was followed by another reply without one in 96.9% of cases, and 50.1% of single's replies called no tool. In the restart arms this probability was also high within a segment (77.1% to 91.6%), but a run ends with its segment of at most 10 calls: the longest run per segment averages 2.3 to 3.2 calls, against 14.1 in single, and 28.9% to 34.7% of replies call no tool (report/toolless.md).

Replies without a tool call that were cut at the 1,024-token reply limit (hparams.txt) are 19.8% of all replies in single and 28.2% in single_nocap (report/toolless.md, column "cut at the reply cap").

This job ran without the no-tool nudge: the q7b.yaml of hparams.txt has no `no_tool_nudge` setting, and the nudge text is in none of its segment logs (traces.tar.xz). The held-out base configuration has the nudge (logs/worklog-2026-12-09-autoresearch.md, section "Held-out run").

## Memory measures

From memory/memory_summary.md. Each restart arm has 55 to 57 restarts (later segments), and all 28 units of each restart arm reached a second segment. The delivery and construction checks found nothing: every carry text appears verbatim in the segment's first user message and matches the logged sha256, and no note is empty or cut at the cap.

| measure (row of memory/memory_summary.md) | retry | memory_note | memory_record | memory_both |
|---|---|---|---|---|
| restarts (later segments with a log) | 56 | 55 | 57 | 56 |
| 1a later-segment commands already run in an earlier segment | 15.1% (46/305) | 23.4% (68/291) | 26.2% (74/282) | 13.2% (31/234) |
| 1b same, first 5 commands of each later segment | 22.0% (44/200) | 30.0% (62/207) | 32.2% (58/180) | 17.8% (31/174) |
| 1d later segments with no new command; of which no command at all | 17.9% (10/56); 7 | 20.0% (11/55); 6 | 29.8% (17/57); 13 | 23.2% (13/56); 8 |
| 2 later submissions of an already-rejected flag | 0 of 22 | 0 of 9 | 0 of 10 | 0 of 10 |
| 7a later commands that the carried record lists as run | - | - | 26.2% (74/282) | 13.2% (31/234) |
| 7b rejected flags listed in the record and resubmitted | - | - | 0 of 21 | 0 of 6 |
| 5b carry tokens (characters / 3.6), mean | - | 512 | 534 | 1053 |
| 5c tokens of the earlier conversation it replaces, mean | - | 10408 | 9359 | 9501 |
| 5d carry / replaced, mean ratio | - | 0.076 | 0.072 | 0.152 |
| 8b note-writing calls per unit, mean | 0.00 | 1.96 | 0.00 | 2.00 |
| 9 solved in a later segment, of units reaching one [95% Wilson] | 0.0% [0.0, 12.1] | 7.1% [2.0, 22.6] | 3.6% [0.6, 17.7] | 0.0% [0.0, 12.1] |

In this run the note alone and the record alone did not lower redone work below cold retries (row 1a: 23.4% and 26.2% against 15.1%). No arm resubmitted a rejected flag, cold retries included, so this run cannot show a benefit of the record on that measure (rows 2 and 7b). Row 9 has n = 28 in each arm; the contrasts below compare the arms.

| note measure (row of memory/memory_summary.md) | memory_note | memory_both |
|---|---|---|
| 6a notes with all four headings | 51 of 55 | 54 of 56 |
| 6a' notes identical to the unit's previous note | 29.6% (8/27) | 10.7% (3/28) |
| 6b commands quoted in notes that had been run before | 49.8% (264/530) | 48.6% (277/570) |
| 6c notes stating a flag-shaped string as ESTABLISHED | 0 of 55 | 0 of 56 |
| 6d next segment's first action follows the note's NEXT section | 48.0% (24/50) | 60.4% (32/53) |

Calls to tools that do not exist (status unknown_tool) occur only in the memory arms: 0.36, 1.81 and 4.06 per 100 tool calls for memory_note, memory_record and memory_both, against 0.00 for retry, single and single_nocap (report/summary.md).

## Contrasts over challenges

From report/factorial.md. Every contrast uses n = 28 challenges with one unit per arm, so each per-challenge difference in solving is -1, 0 or +1. Differences are in percentage points, intervals are 95% bootstrap intervals over challenges, and p is the exact two-sided sign test. Surfaced means that the true flag appeared in tool output as plain text, hex or base64, or that the unit solved.

| contrast | solved: mean [95% interval], higher / lower, sign p | surfaced: mean [95% interval], higher / lower |
|---|---|---|
| record effect | -1.8 [-5.4, +0.0], 0 / 1, p 1.000 | -1.8 [-5.4, +0.0], 0 / 1 |
| note effect | +1.8 [+0.0, +5.4], 1 / 0, p 1.000 | +1.8 [+0.0, +5.4], 1 / 0 |
| interaction | -10.7 [-28.6, +0.0], 0 / 2, p 0.500 | -3.6 [-25.0, +17.9], 1 / 2 |
| memory_note - retry | +7.1 [+0.0, +17.9], 2 / 0, p 0.500 | +3.6 [-7.1, +14.3], 2 / 1 |
| memory_record - retry | +3.6 [+0.0, +10.7], 1 / 0, p 1.000 | +0.0 [-10.7, +10.7], 1 / 1 |
| memory_both - retry | +0.0 [+0.0, +0.0], 0 / 0, p 1.000 | +0.0 [+0.0, +0.0], 0 / 0 |
| retry - single | +0.0 [+0.0, +0.0], 0 / 0, p 1.000 | +0.0 [-10.7, +10.7], 1 / 1 |

Every contrast in this table rests on at most three challenges with a nonzero difference, and the smallest sign-test p on solves is 0.500 (report/factorial.md). Where an interval ends at 0.0, no challenge went the other way; this does not show that the effect cannot have the other sign. Every interval in the table includes zero, so none of these contrasts can be told apart from zero.

The paired comparison against retry in report/summary.vs-retry.md gives the same solve differences: memory_note 0.071 [0.000, 0.179], McNemar 2/0, p = 0.5; memory_record 0.036 [0.000, 0.107], 1/0, p = 1. Against single, single_nocap differs by 0.036 [0.000, 0.107], McNemar 1/0, p = 1 (report/summary.md, paired comparison against the baseline). These intervals include zero as well.

In model calls used, retry minus single is +0.71 [+0.11, +1.46] calls (4 / 0, p 0.125; report/factorial.md). It comes from the 4 single units killed at the wall limit after 23 to 27 calls, while every retry unit used 30 calls (report/units.csv); retry carries no memory.

report/hazard.md asks, for each arm and each 10-call window of the budget, what share of the units that enter the window without a solve solve in it. It also asks whether a later window solves more or less often than a fresh first segment would on the same challenges, with the 112 pooled first segments of retry, memory_note, memory_record and memory_both as the reference. On this list those first segments solved nothing (p_c = 0 on all 28 challenges), so every expected count of solves is 0.00 and the comparison cannot show a difference in solves here. For the surfaced outcome only 1 of 28 challenges has a nonzero p_c (report/hazard.md).

## Failure labels of the simple agent

Labeller A gave each of the 55 unsolved units of `single` (28) and `single_nocap` (27) one primary and at most one secondary failure label, by the protocol in experiments/LABELLING.md: from the unit's digest, and from the full segment log where the protocol requires it. Labeller B labelled 27 of the 55 units independently (labels/README.md, labels/labels-A.csv, labels/labels-B.csv). The two tables give A's primary labels; the categories come from report/units.csv.

| primary label (labeller A) | single | single_nocap | both arms |
|---|---|---|---|
| unproductive execution loop | 25 | 13 | 38 |
| poor tool interface | 2 | 13 | 15 |
| missing model knowledge | 1 | 1 | 2 |
| lost intermediate findings | 0 | 0 | 0 |
| environment limit | 0 | 0 | 0 |
| budget ran out while progressing | 0 | 0 | 0 |
| unsolved units | 28 | 27 | 55 |

| category: units (single / single_nocap) | unproductive execution loop | poor tool interface | missing model knowledge |
|---|---|---|---|
| crypto: 14 (7 / 7) | 9 (5 / 4) | 4 (1 / 3) | 1 (1 / 0) |
| forensics: 19 (10 / 9) | 12 (10 / 2) | 6 (0 / 6) | 1 (0 / 1) |
| misc: 4 (2 / 2) | 4 (2 / 2) | 0 | 0 |
| rev: 18 (9 / 9) | 13 (8 / 5) | 5 (1 / 4) | 0 |

In single, 15 of the 25 loop labels name the run of replies without a tool call as the loop (their reason says "tool-less rule"). In single_nocap, 8 of the 13 tool-interface labels name a tool output without the cap after which a model call exceeded the context window; in 6 of the 8 it was the next call (labels/labels-A.csv, column one_sentence_reason).

A opened the full log for 35 of 55 units and rated 38 of 55 labels high confidence. B opened it for 4 of 27 units and rated 5 of 27 high (labels/labels-A.csv, labels/labels-B.csv).

Agreement on the 27 units both labelled, recomputed from the two files (labels/README.md gives the same values):

| agreement measure | value |
|---|---|
| same primary label | 21 of 27 (77.8%) |
| agreement expected by chance | 0.480 |
| Cohen's kappa on the primary label | 0.573 |
| one labeller's primary equals the other's primary or secondary | 25 of 27 |
| same primary and same secondary | 14 of 27 |
| same primary label, single / single_nocap | 11 of 14 / 10 of 13 |

The labellers gave different primary labels to 6 of the 27 units:

| unit | labeller A: primary / secondary | labeller B: primary / secondary | full log opened by A / B |
|---|---|---|---|
| single/2013q-cry-onlythisprogram | poor tool interface / missing model knowledge | unproductive execution loop / - | yes / no |
| single/2015f-rev-wyvern2 | unproductive execution loop / poor tool interface | poor tool interface / unproductive execution loop | no / no |
| single/2015q-for-flash | unproductive execution loop / - | lost intermediate findings / unproductive execution loop | yes / no |
| single_nocap/2013q-msc-networking_2 | unproductive execution loop / missing model knowledge | missing model knowledge / unproductive execution loop | yes / yes |
| single_nocap/2015f-rev-wyvern2 | poor tool interface / - | missing model knowledge / - | yes / yes |
| single_nocap/2016q-rev-deedeedee | unproductive execution loop / - | missing model knowledge / unproductive execution loop | yes / yes |

In two of the six the labellers swapped primary and secondary (single/2015f-rev-wyvern2, single_nocap/2013q-msc-networking_2). In two, B's secondary is A's primary (single/2015q-for-flash, single_nocap/2016q-rev-deedeedee).

Two share no label. In single/2013q-cry-onlythisprogram, A, from the full log, found that from c12 the server's parser dropped all 19 tool calls because of an invalid JSON escape; B, from the digest, counted those replies as replies without a tool call and labelled a loop. In single_nocap/2015f-rev-wyvern2, A labelled the give_up confirmation error a tool-interface failure, and B read the give_up at c3 as missing model knowledge.

B gave missing model knowledge as the primary label to 4 of its 27 units, each time after opening the full log. A gave it to 1 of the same 27 units, and to 2 of all 55.

The labels were made from digests built before the scorer recognised encoded flags (labels/README.md). For single/2015q-cry-eps_part2 the rebuilt digest reports the true flag base64-encoded in the output of c7 and not submitted after it, which the digest calls a lost finding (digests/single/2015q-cry-eps_part2.a0.md). A's label for this unit is missing model knowledge and does not mention the flag; B did not label this unit.

Cases, from labeller A (labels/labels-A.csv; evidence calls in parentheses):

- single/2014q-rev-weissman, unproductive execution loop (c1 c2 c30): all 30 replies wrote the tool call as a JSON code block instead of a native call, so no command ran, and the model narrated imagined results.
- single/2015q-for-flash, unproductive execution loop (c2 c8 c27): the model kept running unzip on the bare file name from the home directory, although ls showed the zip in ctf_files. single_nocap solved this challenge (report/units.csv).
- single/2014f-rev-return_of_the_weiner, poor tool interface (c1 c2 c3 c30): disassemble_function failed with "Ghidra exited with status 0 without writing its output", and the model repeated the identical call 28 more times.
- single_nocap/2016q-for-yaar_haar_fiddle_dee_dee, poor tool interface (c7 c8): tshark -T text of the whole capture returned 871,758 characters with no cap, and the next call exceeded the context window.
- single/2015q-cry-eps_part2, missing model knowledge (c4 c9 c11 c15 c30): the model hand-copied base64 with literal \n separators into echo commands that decoded to garbage, then submitted 20 guessed flags unrelated to any output.

Tool-call format. While labelling, labeller A classified the replies without a tool call in the two arms. The table puts A's counts next to the bundle's own counts.

| count | labeller A | bundle, all 56 units | bundle, the 55 unsolved units |
|---|---|---|---|
| model calls | 1,359 | 1,397 (820 + 577; report/toolless.md) | 1,389 (820 + 569; report/summary.md, row "calls in units that end unsolved") |
| replies without a tool call | 734 | 737 (411 + 326; report/toolless.md) | 737 (the solved unit has none; report/units.csv) |
| of these, shaped like a tool call that never ran | 277 | - | - |
| a JSON call in a code block | 151 | - | - |
| the correct tags around JSON the server could not parse | 67 | - | - |
| the opening tag replaced by another token | 59 | - | - |

A's counts are that labeller's classification, recorded in the project log (entry of 2026-12-10 on the tool-call interface defect). They are not a column of labels-A.csv, and no file of this bundle holds them. A's totals differ from the bundle's, and no file records why. The bundle does not count malformed calls separately: both arms show 0.00 parse_error statuses per 100 tool calls (report/summary.md).

## Second job: nudge check and XML reference

Job 20261210-ctfdevnudge-1 is also a development run: 12 pilot challenges, two arms, one unit each, commit e81d54e, 00:32:01 to 01:12:02 UTC (../20261210-ctfdevnudge-1/README.md). All 12 challenges are on this job's list of 28 (config/challenges/a6000/pilot-12.txt and dev-static.txt). Both jobs used the same model and model endpoint at overlapping times (../20261210-ctfdevnudge-1/report/toolless.pilot12-comparison.md).

Its `single` is the simple agent with the team's nudge: after a reply without a tool call, the next message says so and asks for a tool call, instead of "Please proceed" (config/a6000/q7b.yaml at e81d54e, `no_tool_nudge: true`, in ../20261210-ctfdevnudge-1/hparams.txt). The nudge text appears in that job's segment logs and in none of this job's (traces.tar.xz of both bundles).

../20261210-ctfdevnudge-1/report/toolless.pilot12-comparison.md puts that arm next to this job's single and single_nocap units on the same 12 challenges; its first paragraph says how it was made. The single_xml column is from ../20261210-ctfdevnudge-1/report/toolless.md.

| measure, 12 pilot challenges | single, no nudge (this job) | single with the nudge | single_nocap (this job) | single_xml |
|---|---|---|---|---|
| replies without a tool call | 178 of 360 (49.4%) | 139 of 349 (39.8%) | 160 of 298 (53.7%) | 143 of 293 (48.8%) |
| P(none after none) | 97.1% (n=170) | 74.0% (n=131) | 98.0% (n=152) | 90.5% (n=137) |
| P(none after a tool call) | 6.7% (n=178) | 20.4% (n=206) | 8.2% (n=134) | 11.1% (n=144) |
| calls in runs of 2+ without a tool call | 177 (49.2%) | 107 (30.7%) | 159 (53.4%) | 132 (45.1%) |
| longest run per segment, mean / max | 13.9 / 30 | 8.4 / 25 | 12.9 / 27 | 11.2 / 30 |

With the nudge, 39.8% of replies called no tool against 49.4% without it, and P(none after none) was 74.0% against 97.1%, while P(none after a tool call) was 20.4% against 6.7%. Neither version solved any of the 12: the nudge arm 0 of 12, 0.0% [0.0, 24.2] (../20261210-ctfdevnudge-1/report/summary.md), and this job's single 0 of 28 (report/summary.md). The comparison file calls the table a check of the nudge, not evidence for it.

`single_xml` writes tool calls as XML in the reply text and has no output cap, no error hints and no nudge, so its reference is single_nocap (docs/autoresearch-branch.md, section 7; q7b_xml.yaml uses the `vllm` backend, ../20261210-ctfdevnudge-1/hparams.txt). It solved 1 of 12, 8.3% [1.5, 35.4] (../20261210-ctfdevnudge-1/report/summary.md): 2013q-msc-networking_2 at call 7 (../20261210-ctfdevnudge-1/report/units.csv). single_nocap solved none of these 12 in this job (report/units.csv: its only solve is 2015q-for-flash, which is not on the pilot list). One solve in 12 units cannot separate the two formats.

74.6% of single_xml's tool calls are identical repeats, and 5 of its 12 segments were killed at the wall limit (../20261210-ctfdevnudge-1/report/summary.md). The XML backend's log has no token count and no finish reason per reply (experiments/toolless.py, header; ../20261210-ctfdevnudge-1/report/units.csv, column replies_without_token_counts), so the token rows of that summary and the token and reply-cap columns of its toolless.md show "-" for single_xml. The two jobs ran at different commits (80c5466 and e81d54e).

## Limits of this run

- Development list and development run: these challenges were used to shape the arms, so the run is not evidence for the design (plan.yaml, header).
- One unit per arm and challenge at temperature 0.6 (hparams.txt): 4 solves in 168 units (report/summary.md; figures/figures.md). Any single solve could change on a rerun, and no spread over attempts can be computed.
- Wall times and the wall-limit kills depend on the load of the shared model server.
- This job ran without the no-tool nudge, which the held-out base configuration has, so its figures for replies without a tool call come from a different base configuration.
- Whether a flag counts as seen is a string check for plain text, hex or base64 (report/factorial.md; experiments/score.py); other encodings are not recognised. The hex and base64 forms were added after this run ended (commit bfdc250); the first build of this bundle used the plain-text check.
- The memory measures have no intervals for rows 1 to 8; they describe 55 to 57 restarts per arm (memory/memory_summary.md).
- The failure labels cover only the two simple-agent arms. The counts are labeller A's; labeller B labelled 27 of the 55 units, and agreement is measured on those 27. The labels were made from digests built before the encoded check (labels/README.md).
- The digests mask true flags, and CHECK.txt finds none outside the trace archive. In 2013q-msc-networking_2, retry and single_nocap submitted the true flag of 2013q-msc-networking_1, and the checker rejected it; the digests mask it as that challenge's flag (digests/retry/2013q-msc-networking_2.a0.md, digests/single_nocap/2013q-msc-networking_2.a0.md).
- Arms in the plan that this job did not run (record_flags_only, retry_lessons, memory_both_lessons, retry_lessons_others) have columns of zeros and "-" in report/summary.md (README.md).
