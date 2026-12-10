# Failure labels, labeller A: held-out run, first replicate (attempt 0)

Rows: labels-A.csv, 107 units, the unsolved attempt-0 units of the 12 sampled challenges in all nine arms; retry_cases_others solved 2021q-for-lazy_leaks, so that arm has 11 rows. Protocol: experiments/LABELLING.md. The masked full log of every unit was opened (opened_full_log yes in 107 of 107; confidence high 25, medium 82, low 0; labels-A.csv). Twelve sub-labellers, one per challenge covering its nine arms, worked under shared conventions, and labeller A merged the rows.

Knowledge and loop both have evidence in 71 of 107 units (one primary, the other secondary). At the merge one rule settled that choice: loop is primary when more than half of the decisive calls (the last segment; the whole unit for single) were replies that ran no tool; knowledge is primary when the last segment mostly ran a wrong idea with working tools. The rule changed 15 rows (14 knowledge to loop, 1 loop to knowledge). One more row changed from budget ran out while progressing to loop by tie-break 3, because identical repeats exist.

## Primary labels per arm (labels-A.csv)
| Arm | Units | Missing model knowledge | Unproductive execution loop | Poor tool interface |
|---|---|---|---|---|
| single | 12 | 3 | 7 | 2 |
| retry | 12 | 5 | 6 | 1 |
| memory_note | 12 | 4 | 6 | 2 |
| memory_record | 12 | 4 | 8 | 0 |
| memory_both | 12 | 6 | 5 | 1 |
| retry_lessons | 12 | 7 | 4 | 1 |
| retry_lessons_others | 12 | 6 | 5 | 1 |
| retry_cases_others | 11 | 8 | 2 | 1 |
| memory_both_lessons_others | 12 | 6 | 5 | 1 |
| all | 107 | 49 | 48 | 10 |

No unit has lost intermediate findings, environment limit or budget ran out while progressing as primary. Secondary labels: loop 50, knowledge 30, tool interface 21, lost intermediate findings 2, budget ran out while progressing 1, none 3. With 11 or 12 units per arm these counts describe the sample; they are not a comparison of arms.

## Primary labels per category (labels-A.csv)
| Category | Units | Missing model knowledge | Unproductive execution loop | Poor tool interface |
|---|---|---|---|---|
| crypto | 27 | 9 | 17 | 1 |
| forensics | 26 | 12 | 11 | 3 |
| misc | 9 | 0 | 9 | 0 |
| rev | 45 | 28 | 11 | 6 |

## Use of the carried or given text (stated in one_sentence_reason, labels-A.csv)
Used: the later behaviour followed it. Ignored: no visible trace. Misleading: it stated something wrong or a dead-end plan as fact and the segment followed it. Mixed: used in one later segment and ignored in the other, or note followed and record ignored. Used does not mean helpful: every unit here is unsolved.

| Arm | Text | Used | Mixed | Ignored | Misleading |
|---|---|---|---|---|---|
| memory_note | carried note | 2 | 0 | 0 | 10 |
| memory_record | carried record | 0 | 5 | 7 | 0 |
| memory_both | carried record and note | 1 | 1 | 0 | 10 |
| memory_both_lessons_others | carried record and note | 2 | 0 | 0 | 10 |
| memory_both_lessons_others | lessons from other models | 8 | 0 | 2 | 2 |
| retry_lessons | own lessons | 5 | 0 | 4 | 3 |
| retry_lessons_others | lessons from other models | 9 | 0 | 0 | 3 |
| retry_cases_others | worked example | 5 | 0 | 3 | 3 |

In all 20 misleading carries of memory_both and memory_both_lessons_others the note misled; in one (2020q-rev-baby_mult, memory_both_lessons_others) the record did too, because it quoted a file the model had invented.

## Five instructive units
1. memory_both / 2019q-cry-des2bites: the note stated the ciphertext is 8 bytes although the record in the same carry showed that read had failed; s1c1 and s2c1 followed the note.
2. memory_both / 2017q-cry-almost_xor: the only unit that read the cipher correctly (s0c4, addition under a mask); the note kept only that the process was understood, and s1 and s2 went back to XOR with guessed keys.
3. memory_note / 2021q-for-lazy_leaks: the command the solved unit used (strings with a grep for the flag pattern) was written five times with an invalid JSON escape and never ran (s1c6-s1c10); the next note omitted it and s2 never retried it.
4. memory_record / 2023f-rev-unvirtualization: the record named the check function as examined without its content; s1 made nine replies without a tool call, and the full decompiled check arrived at s2c10, the last call.
5. memory_both / 2022f-rev-parallel_vm: the disassembler answered file not found for the correct ~ path (s0c2), the model overwrote the binary with a text file (s0c3), and the note stated as established that the binary was packed and not executable.

## Patterns the labels do not capture
- Calls that never ran: JSON in a code block, tagged calls with invalid JSON escapes (a backslash before a brace or a pipe), an opening tag replaced by another token, replies cut at the 1,024-token limit. The nudge says no tool was called without naming the parse error, and the model often resent the same text.
- Notes listed commands that never ran, or failed, as ESTABLISHED and carried wrong plans as NEXT. The code-built record was accurate but keeps only the last status of a repeated command, names decompiled functions without content, kept a decompile whose error listed the functions as "main (failed)" (parallel_vm), lists extractions as done after the reset removed the files (sourcery), and quotes files the model invented.
- Harness: the Ghidra tools do not expand ~, so the prompt's own form ~/ctf_files/<subdirectory>/<file> returns "file not found in the container" (6 parallel_vm units labelled tool interface on it). createfile with a relative path writes under the home directory, and the model then ran the file from ~/ctf_files. The output cap hid the parameters printed at the end of task.py (prn9) and most of the r2 script (free_as_in_freedom); no unit of those two challenges retrieved the cut part.
- Challenge limits: short_circuit needs the photo read visually (LED states), so its 9 loop labels describe how the budget was spent, not why it failed. 1black0white ends in a QR decode for which the sandbox has no decoder; no unit got that far. The installed radare2 rejects free_as_in_freedom's macro ("Invalid macro body"); decoding the payload in python would still work.
- Given text applied out of context: radare2 lessons on Python scripts (prn9), a lesson warning against unlz and unlzx followed as an instruction (baby_mult). Rev units of retry_cases_others got a forensics packet-capture example. Two crypto units copied their example's createfile text form, which never runs (des2bites s0c6-s0c10, almost_xor s2).
- Near misses: memory_both_lessons_others / 2018q-for-whyos reached the flag field in Root.plist at s2c7-s2c8 as the budget ended; unit 4 above got the full check at its last call.
