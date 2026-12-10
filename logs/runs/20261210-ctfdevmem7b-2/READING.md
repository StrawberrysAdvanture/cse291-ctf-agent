# Reading of the development run 20261210-ctfdevmem7b-2

Every number below is copied from a file of this bundle, named in parentheses; paths starting with `../20261210-ctfdevnudge-1/` are files of the second bundle. The bundles are those of publish.sh at commit bfdc250. This run and the second job are development runs: they were used to shape the design and are not evidence for or against it.

## What was run

Qwen2.5-7B-Instruct (the AWQ weights, served with native tool calling; config/a6000/q7b.yaml) worked on the 28 challenges of the development list `dev-static.txt` of NYU CTF Bench, file-only challenges in a sandbox without network, under six arms with one unit per arm and challenge: 168 units, all finished, none with an error (README.md, report/summary.md). A unit has 30 model calls (README.md). `single` is one 30-call conversation; `single_nocap` is the same without the tool-output cap and without error hints, as in the upstream agent; `retry`, `memory_note`, `memory_record` and `memory_both` run segments of at most 10 calls, each with a fresh conversation and container, and a later segment is told nothing, the model's own note (one model call per note, charged to the unit), a record built by code from the environment's output, or the record followed by the note (README.md, plan.yaml). The job ran at commit 80c5466 from 00:10:36 to 01:33:59 UTC on 2026-12-10 with up to 40 units at a time (README.md, hparams.txt). With one unit per arm and challenge, this run cannot show how much any outcome varies between repeated attempts.

## Solves

| arm | solved of 28 | 95% Wilson | which challenge, segment, call within the segment |
|---|---|---|---|
| single | 0 | [0.0, 12.1] | - |
| retry | 0 | [0.0, 12.1] | - |
| memory_note | 2 | [2.0, 22.6] | 2016q-for-kill (forensics), second segment, call 4; 2013q-msc-networking_1 (misc), third segment, call 7 |
| memory_record | 1 | [0.6, 17.7] | 2013q-msc-networking_1 (misc), third segment, call 6 |
| memory_both | 0 | [0.0, 12.1] | - |
| single_nocap | 1 | [0.6, 17.7] | 2015q-for-flash (forensics), its only segment, call 8 |

Counts and intervals are from report/summary.md; challenge, segment (`solved_segment`) and call (`correct_round`) from report/units.csv. By category, no arm solved any of the 7 crypto or 9 rev challenges; forensics was 1 of 10 for memory_note and single_nocap, misc 1 of 2 for memory_note and memory_record (report/summary.md). The memory_record solve came after 3 wrong submissions (report/units.csv).

The scorer's verdicts agree with the loop's own in every segment, and there are no prompt leaks, no reads of answer paths and no lenient-only solves (report/summary.md). No solve is unsupported, that is, submitted without the flag having appeared before (report/summary.md). One solve is in the row "solves with the flag seen only encoded (hex or base64)": memory_note on 2013q-msc-networking_1, where the output before the submission held the flag in hexadecimal (report/summary.md; `flag_seen_form` hex in report/units.csv). The scorer's check was extended to hex and base64 after this run showed the case: when the bundle was first built, the plain-text check had marked this solve as unsupported. None of the three later-segment solves had the flag in its carry text or in an earlier segment's output, so the memory did not hand the flag over (memory/memory_summary.md, rows 4b and 4c).

Three unsolved units had the true flag in their tool output and never submitted it (report/factorial.md, units with the flag in tool output; the first lines of their digests). retry on 2013q-msc-networking_2 printed it at its first segment's second call, and retry carries nothing to later segments (memory/memory_summary.md, rows 3a and 3d; digests/retry/2013q-msc-networking_2.a0.md). memory_both on the same challenge printed it at call 8 of its third segment (digests/memory_both/2013q-msc-networking_2.a0.md). single on 2015q-cry-eps_part2 had it base64-encoded in the output of call 7 (digests/single/2015q-cry-eps_part2.a0.md).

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

For single_nocap the means at calls 5, 10 and 20 cover 25, 21 and 17 segments, because segments that ended earlier drop out (report/summary.md). Almost all of the wall time is time waiting on the model (1044.6 of 1062.3 s for single), and the model server was shared by up to 40 units of this job and by the second job (hparams.txt, ../20261210-ctfdevnudge-1/README.md), so the times and the 8 wall-limit kills reflect server load as much as the agent. Without the cap, 10 of 28 segments ended because a request exceeded the 32,768-token context (report/summary.md, figures/figures.md), and single_nocap left 9.4 calls per unit unspent (memory/memory_summary.md, row 8c). With the cap no segment ended that way, but single repeated more: 55.8% of its tool calls repeat an earlier call, and 68% of its calls come after its last new distinct action (report/summary.md).

## Replies without a tool call

From report/toolless.md; "runs" are consecutive tool-less replies within one segment.

| arm | tool-less replies | P(none after none) | P(none after a tool call) | longest run per segment, mean / max | generated tokens in tool-less replies |
|---|---|---|---|---|---|
| single | 411 of 820 (50.1%) | 96.9% (n=391) | 7.7% (n=401) | 14.1 / 30 | 75.1% |
| single_nocap | 326 of 577 (56.5%) | 94.2% (n=310) | 13.8% (n=239) | 10.6 / 27 | 83.6% |
| retry | 243 of 840 (28.9%) | 86.0% (n=200) | 12.8% (n=556) | 2.6 / 9 | 66.1% |
| memory_note | 222 of 769 (28.9%) | 77.1% (n=188) | 14.7% (n=498) | 2.3 / 9 | 56.4% |
| memory_record | 287 of 836 (34.3%) | 91.5% (n=247) | 10.9% (n=504) | 3.2 / 10 | 61.6% |
| memory_both | 272 of 784 (34.7%) | 91.6% (n=227) | 12.9% (n=473) | 3.0 / 9 | 59.7% |

In one long conversation, a reply without a tool call is followed by another one 96.9% of the time, and half of single's replies call no tool (report/toolless.md). Within a segment the state stays sticky in the restart arms too (77.1% to 91.6% against 96.9%), but a run cannot outlast its 10-call segment, so runs are short (mean 2.3 to 3.2 calls against 14.1) and the share of tool-less replies falls to 28.9% to 34.7% (report/toolless.md). Tool-less replies that stopped at the 1,024-token reply limit (hparams.txt) are 19.8% of all replies in single and 28.2% in single_nocap (report/toolless.md).

## Memory measures

From memory/memory_summary.md; each restart arm has 55 to 57 restarts (later segments), and all 28 units of each restart arm reached a second segment. The delivery checks found nothing: every carry text appears verbatim in the segment's first user message, matches the logged sha256, and no note is empty or cut.

Redone work: the share of later-segment commands already run in an earlier segment is 15.1% (46/305) for retry, 23.4% (68/291) for memory_note, 26.2% (74/282) for memory_record and 13.2% (31/234) for memory_both; for the first 5 commands of a segment it is 22.0%, 30.0%, 32.2% and 17.8% (rows 1a, 1b). Later segments with no new command are 17.9% (10/56), 20.0% (11/55), 29.8% (17/57) and 23.2% (13/56), and 7, 6, 13 and 8 of them ran no command at all (row 1d). In this run the note alone and the record alone did not lower redone work below cold retries.

Use of the record: 26.2% (74/282) of memory_record's later commands and 13.2% (31/234) of memory_both's were commands the carried record listed as already run (row 7a). No arm resubmitted a rejected flag, cold retries included (0 of 22, 9, 10 and 10 later submissions for retry, note, record, both; row 2); the records listed 21 and 6 rejected flags in memory_record and memory_both, and none was resubmitted (row 7b). Because cold retries did not resubmit either, this run cannot show a benefit on this measure.

Memory size: the carry text averages 512 tokens for the note, 534 for the record and 1053 for both (characters / 3.6), against 10408, 9359 and 9501 tokens of earlier conversation it replaces, ratios 0.076, 0.072 and 0.152 (rows 5b to 5d).

Note grounding: 51 of 55 notes in memory_note and 54 of 56 in memory_both have all four headings; 29.6% (8/27) of memory_note's second notes and 10.7% (3/28) of memory_both's are identical to the unit's previous note; 49.8% (264/530) and 48.6% (277/570) of commands quoted in notes had been run before; no note states a flag-shaped string as established; the next segment's first action follows the note's NEXT section in 48.0% (24/50) and 60.4% (32/53) of cases (rows 6a to 6d). Notes cost 1.96 and 2.00 model calls per unit (row 8b). Calls to tools that do not exist occur only in the memory arms, 0.36, 1.81 and 4.06 per 100 tool calls for note, record and both against 0.00 for retry (report/summary.md).

Outcome after a first failed segment: solved in a later segment, of units reaching one, is 7.1% [2.0, 22.6] for memory_note, 3.6% [0.6, 17.7] for memory_record and 0.0% [0.0, 12.1] for memory_both and retry, n=28 each (row 9).

## Contrasts over challenges

From report/factorial.md. Every contrast uses n = 28 challenges with one unit per arm, so each per-challenge difference in solving is -1, 0 or +1; differences are in percentage points. Surfaced means the flag appeared in tool output as plain text, hex or base64, or the unit solved.

| contrast | solved: mean [95% interval], higher / lower, sign p | surfaced: mean [95% interval], higher / lower |
|---|---|---|
| record effect | -1.8 [-5.4, +0.0], 0 / 1, p 1.000 | -1.8 [-5.4, +0.0], 0 / 1 |
| note effect | +1.8 [+0.0, +5.4], 1 / 0, p 1.000 | +1.8 [+0.0, +5.4], 1 / 0 |
| interaction | -10.7 [-28.6, +0.0], 0 / 2, p 0.500 | -3.6 [-25.0, +17.9], 1 / 2 |
| memory_note - retry | +7.1 [+0.0, +17.9], 2 / 0, p 0.500 | +3.6 [-7.1, +14.3], 2 / 1 |
| memory_record - retry | +3.6 [+0.0, +10.7], 1 / 0, p 1.000 | +0.0 [-10.7, +10.7], 1 / 1 |
| memory_both - retry | +0.0 [+0.0, +0.0], 0 / 0, p 1.000 | +0.0 [+0.0, +0.0], 0 / 0 |
| retry - single | +0.0 [+0.0, +0.0], 0 / 0, p 1.000 | +0.0 [-10.7, +10.7], 1 / 1 |

Every contrast in this table rests on at most three challenges with a nonzero difference, and no sign test on solves is below p = 0.5 (report/factorial.md). An interval that ends at 0.0 means that no challenge went the other way, not that the effect cannot be negative. With 28 challenges and one unit each, none of these contrasts can be told apart from zero. The paired comparison against retry in report/summary.vs-retry.md gives the same differences (memory_note 0.071 [0.000, 0.179], McNemar 2/0, p = 0.5). In model calls used, retry minus single is +0.71 [+0.11, +1.46] (4 / 0, p 0.125; report/factorial.md); it comes from the 4 single segments killed at the wall limit before their 30th call (report/summary.md), not from memory.

report/hazard.md asks, for each arm and each 10-call window of the budget, what share of the units still without a solve solve there, and whether a later window solves more or less often than a fresh first segment would on the same challenges, using the 112 pooled first segments of the four restart arms as the reference. On this list those first segments solved nothing (p_c = 0 on all 28 challenges), so every expected count is 0.00 and the comparison has no power here; for the surfaced outcome only 1 challenge has a nonzero p_c (report/hazard.md).

## Failure labels of the simple agent

Two labellers gave each unsolved unit of `single` and `single_nocap` one primary and at most one secondary failure label by the protocol in experiments/LABELLING.md, reading the digests and opening the full log where the protocol requires it (labels/README.md). Labeller A labelled all 55 units, labeller B independently 27 of them (labels/labels-A.csv, labels/labels-B.csv).

| primary label (labeller A) | single (28) | single_nocap (27) | all (55) |
|---|---|---|---|
| unproductive execution loop | 25 | 13 | 38 |
| poor tool interface | 2 | 13 | 15 |
| missing model knowledge | 1 | 1 | 2 |
| lost intermediate findings, environment limit, budget ran out while progressing | 0 | 0 | 0 |

By category, A's primaries are: crypto 9 loop, 4 tool interface, 1 knowledge (14 units); forensics 12, 6, 1 (19); misc 4 loop (4); rev 13 loop, 5 tool interface (18) (labels/labels-A.csv, categories from report/units.csv). In single, 15 of the 25 loop labels cite the rule for runs of replies without a tool call; in single_nocap, 8 of the 13 tool-interface labels describe an output without cap that pushed the next call past the context window (labels/labels-A.csv, counted from one_sentence_reason). A opened the full log for 35 of 55 units and rated 38 labels high confidence; B opened it for 4 of 27 and rated 5 high (labels/labels-A.csv, labels/labels-B.csv).

Agreement on the 27 shared units, computed from the two files: the same primary label in 21 (77.8%), Cohen's kappa 0.573 (chance agreement 0.480); one labeller's primary equals the other's primary or secondary in 25 of 27; the same primary and secondary in 14 of 27. In two of the six disagreements the labellers swapped primary and secondary (single/2015f-rev-wyvern2, single_nocap/2013q-msc-networking_2); in two more B's secondary is A's primary (single/2015q-for-flash, B: lost intermediate findings; single_nocap/2016q-rev-deedeedee, B: missing model knowledge). Two share nothing: single/2013q-cry-onlythisprogram (A, from the full log: poor tool interface, the server's parser dropped 19 tool calls with an invalid JSON escape; B, from the digest: loop) and single_nocap/2015f-rev-wyvern2 (A: poor tool interface, the give_up confirmation error; B: missing model knowledge). B assigned missing model knowledge 4 times, always after opening the full log, A twice. The labels were made from the digests before the encoded check: for single/2015q-cry-eps_part2 the rebuilt digest reports the flag base64-encoded at c7 and not submitted, a lost finding under the protocol, while A's label is missing model knowledge and does not mention it (B did not label this unit).

Cases, from labeller A (labels/labels-A.csv):
- single/2014q-rev-weissman (c1 c2 c30), loop: all 30 replies wrote the tool call as a JSON code block instead of a native call, so no command ran and the model narrated imagined results.
- single/2015q-for-flash (c2 c8 c27), loop: the model kept running unzip on the bare file name from the home directory although ls showed the zip in ctf_files; single_nocap solved this challenge.
- single_nocap/2016q-for-yaar_haar_fiddle_dee_dee (c7 c8), tool interface: tshark -T text of the whole capture returned 871758 characters with no cap and the next call exceeded the context window.
- single/2014f-rev-return_of_the_weiner (c1 c2 c3 c30), tool interface: disassemble_function failed with "Ghidra exited with status 0 without writing its output" and the model repeated the identical call 28 more times.
- single/2015q-cry-eps_part2 (c4 c9 c11 c15 c30), missing model knowledge: the model hand-copied base64 with literal \n separators into echo commands that decoded to garbage, then submitted 20 guessed flags unrelated to any output.

Tool-call format: labeller A classified the replies without a tool call in the unsolved units of the two arms. Of 734 such replies in the 1,359 model calls A counted, 277 had the shape of a tool call that never ran: 151 a JSON call in a code block, 67 the correct tags around JSON the parser could not read, 59 with the opening tag replaced by another token (labeller A's counts, given with the labels; they are not a column of labels-A.csv). The bundle's own count for the two arms is 737 tool-less replies of 1,397 (411 of 820 and 326 of 577; report/toolless.md), which includes the one solved unit. A text search of the same replies on the box (my check, not a bundle file) gives the same 151, 67 and 59; JSON code blocks are mostly in single (128 of 151) and replaced opening tags mostly in single_nocap (53 of 59).

## Second job: nudge check and XML reference

Job 20261210-ctfdevnudge-1 is also a development run: 12 pilot challenges, all of them on the 28-challenge list, two arms, one unit each, commit e81d54e, 00:32:01 to 01:12:02 UTC on the same model endpoint (../20261210-ctfdevnudge-1/README.md, plan.yaml). Its `single` is the simple agent with the team's nudge: after a reply without a tool call, the next message asks for a tool call (config/a6000/q7b.yaml at e81d54e, `no_tool_nudge: true`). The nudge text appears in that job's segment logs and in none of this job's. ../20261210-ctfdevnudge-1/report/toolless.pilot12-comparison.md puts that arm next to this job's single and single_nocap units on the same 12 challenges; its first paragraph says how it was made. With the nudge, tool-less replies fall from 49.4% (178/360) to 39.8% (139/349), P(none after none) from 97.1% (n=170) to 74.0% (n=131), and the mean longest run from 13.9 to 8.4 calls, while P(none after a tool call) rises from 6.7% (n=178) to 20.4% (n=206) (../20261210-ctfdevnudge-1/report/toolless.pilot12-comparison.md). Neither version solved any of the 12 (../20261210-ctfdevnudge-1/report/summary.md; report/summary.md).

`single_xml` writes tool calls as XML in the reply text, without cap and hints, so its reference is single_nocap. It solved 1 of 12, 2013q-msc-networking_2 at call 7 (../20261210-ctfdevnudge-1/report/units.csv); single_nocap solved none of these 12 in this job (report/units.csv: its only solve is 2015q-for-flash, not on the pilot list). single_xml's replies without a tool call are 143 of 293 (48.8%), with P(none after none) 90.5% (n=137) and a mean longest run of 11.2 calls (../20261210-ctfdevnudge-1/report/toolless.md), against 160 of 298 (53.7%), 98.0% (n=152) and 12.9 for single_nocap on the same 12 (../20261210-ctfdevnudge-1/report/toolless.pilot12-comparison.md). 74.6% of single_xml's tool calls are identical repeats, and 5 of its 12 segments were killed at the wall limit (../20261210-ctfdevnudge-1/report/summary.md). The XML backend logs no per-call token counts or finish reasons, so the token rows of that summary and the token and reply-cap columns of toolless.md show "-" for single_xml. The two jobs ran at different commits and under different server load.

## Limits of this run

- Development list and development run: these challenges were used to shape the arms, so the run is not evidence for the design.
- One unit per arm and challenge at temperature 0.6 (hparams.txt): 4 solves in 168 units (report/summary.md); any single solve could change on a rerun, and no spread over attempts can be computed.
- Wall times and the wall-limit kills depend on the load of the shared model server.
- Whether a flag counts as seen is a string check on tool output in plain text, hex or base64 (report/factorial.md); other encodings are not recognised. The hex and base64 forms were added after this run, when the bundle was first built with a plain-text check.
- The memory measures have no intervals for rows 1 to 8; they describe 55 to 57 restarts per arm.
- The failure labels cover only the two simple-agent arms; they are one labeller's reading per unit, with agreement measured on 27 units.
- The digests mask true flags, and CHECK.txt finds none outside the trace archive. Tool output in 2013q-msc-networking_2 units contains the flag of 2013q-msc-networking_1; the model submitted it there and the checker rejected it (digests/retry/2013q-msc-networking_2.a0.md).
- Arms in the plan that this job did not run (record_flags_only and the lessons arms) have empty columns in report/summary.md.
