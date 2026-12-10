# Labeller B notes: held-out replicate 1, attempt 0, almost_xor, parallel_vm, unvirtualization, 1black0white
36 unsolved units (4 challenges x 9 arms), all ended by the call budget. opened_full_log is yes for all: I read every segment log (own reader over seg<k>.json, not experiments.show) and the carry or lessons text of every restart unit.
Primary labels per arm, 4 units each (labels-B.csv); lost intermediate findings, environment limit and budget ran out while progressing were not used as primary or secondary:
| arm | missing model knowledge | poor tool interface | unproductive execution loop |
|---|---|---|---|
| single | 1 | 1 | 2 |
| retry | 1 | 0 | 3 |
| memory_note | 0 | 1 | 3 |
| memory_record | 0 | 2 | 2 |
| memory_both | 2 | 1 | 1 |
| retry_lessons | 2 | 1 | 1 |
| retry_lessons_others | 1 | 1 | 2 |
| retry_cases_others | 1 | 2 | 1 |
| memory_both_lessons_others | 1 | 1 | 2 |
| all arms | 9 | 10 | 17 |
Where the protocol was ambiguous and how I decided:
1. Replies without a tool call that print a call as text (invalid JSON escapes, code fence) or are cut at the 1,024-token cap: 17 of 36 units have a run of 5 or more of them (model_calls in the seg<k>.json files). The log shows no error status and the invalid JSON is the model's, so I counted them as unproductive execution loop, not poor tool interface; a labeller who treats the silent parse failure as a tool fault would move many of these units.
2. parallel_vm: disassemble_function and decompile_function answer 'file not found in the container' for ~/ctf_files/attachment/vm although file, cp or strings find it in the same unit (the tool source does not expand ~, and its basename fallback assumes a flat layout). I used poor tool interface for the 8 units where this hit a sound first attempt (tie-break 1 and earliest failure), also when it occurred once (single c2); retry used a path that does not exist and is not counted.
3. 'Ghidra timed out after 300 seconds' (parallel_vm memory_note, memory_record, retry_lessons) is poor tool interface, not environment limit, because radare2, objdump and gdb were present and could do the job.
4. unvirtualization: disassemble_function cut FUN_08048085 (9,231 of 13,311 characters omitted by the output cap, per the harness message in the tool result of seg0.json, including most compare constants) in memory_record s0c5 and retry_cases_others s0c8; the harness advice to re-run through head or sed cannot be applied to a tool call. Poor tool interface, low confidence for retry_cases_others because its other segments never reached the function.
5. Loop against wrong plan, when both have evidence: unproductive execution loop is primary if identical repeats plus runs of 3 or more replies without a tool call (or the digest's calls after the last new action) reach about 12 of 30 calls, otherwise missing model knowledge; many distinct password or key guesses count as missing model knowledge with the loop as secondary. The threshold is mine, not in the protocol.
6. Restart arms are labelled as a whole unit: I took the failure that ended the final segment and recurred across segments. The earliest-failure rule alone would put missing model knowledge first in most almost_xor units, because no unit modelled the cipher.
7. Budget ran out while progressing was never used: every unit has identical repeats or a wrong plan. Closest are unvirtualization retry_lessons and retry_lessons_others (no loop, never reached FUN_08048085); both are missing model knowledge, the second with low confidence.
8. Environment limit was not used for 1black0white: the sandbox image has PIL and numpy but, in its file tree, no QR decoder (zbarimg, cv2, pyzbar absent), yet no tool result names a decoder as missing; the missing items the models hit (sleuthkit, qrencode, qrcode, pyqrcode) are not decoders, so the evidence rule is not met.
9. Lost intermediate findings was not used: partial results (binary rows in 1black0white retry s0c3 and memory_record s1c3, the FUN_08048085 text in unvirtualization memory_record s0c5) were used with a wrong plan or were cut, not forgotten.
10. Carried text (the reasons say used, ignored or misleading): in the 16 memory-arm units I found no case where it led to progress that mattered. Notes misreported failed or never-run commands as results (almost_xor memory_note and memory_both_lessons_others, 1black0white memory_note and memory_both_lessons_others, parallel_vm memory_both); records of failed calls were repeated anyway (almost_xor memory_record, parallel_vm memory_record and memory_both_lessons_others, 1black0white memory_record). In the 12 retry_lessons, retry_lessons_others and retry_cases_others units the texts were followed only for first steps (strings, xxd, radare2, ls, file) and changed no outcome.
