# Memory across restarts: mechanism measures

Units: 2124 with unit.json; restarts: 3674. A restart is a segment with a log that follows at least one earlier segment with a log in the same unit (crashed segments are skipped); 'earlier' always means earlier segments of the same unit. Commands are compared after the normalisation experiments.metrics uses (whitespace collapsed), exactly unless stated. n is given in every cell: 'x% (k/n)' or 'mean (n=...)'.

## Per arm

| measure | memory_both | memory_both_lessons_others | memory_note | memory_record | retry | retry_cases_others | retry_lessons | retry_lessons_others | single |
|---|---|---|---|---|---|---|---|---|---|
| units with unit.json | 236 | 236 | 236 | 236 | 236 | 236 | 236 | 236 | 236 |
| units reaching a second segment | 232 | 232 | 233 | 230 | 227 | 229 | 230 | 231 | 0 |
| restarts (later segments with a log) | 461 | 463 | 463 | 460 | 453 | 455 | 460 | 459 | 0 |
| what is carried (from the carry texts) | record+note | record+note | note | record | nothing | nothing | nothing | nothing | nothing |
| restarts with non-empty carry text | 100.0% (461/461) | 100.0% (463/463) | 100.0% (463/463) | 100.0% (460/460) | 0.0% (0/453) | 0.0% (0/455) | 0.0% (0/460) | 0.0% (0/459) | - (0) |
| restarts carrying a record / a note | 461 / 461 | 463 / 463 | 0 / 463 | 460 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 1a commands in later segments already run earlier | 28.1% (573/2036) | 29.1% (595/2043) | 26.2% (601/2296) | 33.4% (735/2198) | 18.7% (494/2643) | 26.0% (743/2863) | 25.9% (753/2904) | 29.6% (800/2702) | - (0) |
| 1b same, first 5 commands of each later segment | 32.3% (519/1605) | 32.8% (508/1549) | 29.5% (507/1716) | 39.8% (639/1604) | 24.3% (441/1814) | 35.5% (695/1960) | 33.8% (670/1982) | 38.9% (738/1896) | - (0) |
| 1c model calls before the first new command, mean | 1.8 (n=365) | 1.8 (n=346) | 1.3 (n=376) | 2.3 (n=343) | 1.8 (n=400) | 1.6 (n=414) | 1.5 (n=423) | 2.2 (n=399) | - (n=0) |
| 1d later segments with no new command (of which: no command at all) | 20.8% (96/461); 40 | 25.3% (117/463); 63 | 18.8% (87/463); 36 | 25.4% (117/460); 60 | 11.7% (53/453); 27 | 9.0% (41/455); 12 | 8.0% (37/460); 2 | 13.1% (60/459); 0 | - (0); 0 |
| 2 later submissions of an already-rejected flag | 29.7% (27/91) | 12.5% (19/152) | 12.8% (10/78) | 23.0% (20/87) | 5.6% (6/107) | 6.1% (9/147) | 12.7% (13/102) | 3.5% (3/86) | - (0) |
| 3a restarts with an unsubmitted flag-shaped string seen earlier | 1.3% (6/461) | 0.9% (4/463) | 0.9% (4/463) | 2.2% (10/460) | 2.4% (11/453) | 2.0% (9/455) | 2.0% (9/460) | 0.9% (4/459) | - (0) |
| 3b such strings submitted in the next segment | 0.0% (0/6) | 25.0% (1/4) | 0.0% (0/4) | 6.2% (1/16) | 11.8% (2/17) | 9.1% (1/11) | 0.0% (0/9) | 0.0% (0/4) | - (0) |
| 3c such strings present in the carry text | 100.0% (6/6) | 100.0% (4/4) | 0.0% (0/4) | 100.0% (16/16) | 0.0% (0/17) | 0.0% (0/11) | 0.0% (0/9) | 0.0% (0/4) | - (0) |
| 3d such strings equal to the true flag | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| 4a solved units by segment of the solve | seg0: 4, seg1: 3 | seg0: 4, seg1: 1 | seg0: 3, seg1: 3 | seg0: 6, seg2: 1 | seg0: 9, seg1: 1 | seg0: 7, seg1: 3, seg2: 2 | seg0: 6, seg2: 1 | seg0: 5, seg1: 3, seg2: 2 | seg0: 7 |
| 4b later-segment solves with the flag in the carry | 100.0% (3/3) | 100.0% (1/1) | 66.7% (2/3) | 0.0% (0/1) | 0.0% (0/1) | 0.0% (0/5) | 0.0% (0/1) | 0.0% (0/5) | - (0) |
| 4c later-segment solves with the flag in earlier tool output | 100.0% (3/3) | 100.0% (1/1) | 66.7% (2/3) | 100.0% (1/1) | 0.0% (0/1) | 80.0% (4/5) | 100.0% (1/1) | 40.0% (2/5) | - (0) |
| 5a carry characters, mean | 3681 (n=461) | 3766 (n=463) | 1797 (n=463) | 1880 (n=460) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5b carry tokens (chars / 3.6), mean | 1023 (n=461) | 1046 (n=463) | 499 (n=463) | 522 (n=460) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5c tokens of the context it replaces, mean | 8918 (n=461) | 8812 (n=463) | 8755 (n=463) | 8833 (n=460) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5d carry / replaced, mean ratio | 0.151 (n=461) | 0.152 (n=463) | 0.078 (n=463) | 0.076 (n=460) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5e record chars / note chars, mean | 1964 / 1715 (n=461) | 2040 / 1724 (n=463) | 0 / 1797 (n=463) | 1880 / 0 (n=460) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under ESTABLISHED, mean | 2.5 (n=461) | 3.0 (n=463) | 2.4 (n=463) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under RULED OUT, mean | 2.4 (n=452) | 2.5 (n=459) | 2.3 (n=452) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under OPEN IDEAS, mean | 2.8 (n=443) | 2.8 (n=453) | 2.8 (n=446) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under NEXT, mean | 3.1 (n=444) | 3.0 (n=453) | 3.1 (n=446) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a notes with all four / some / none of the headings | 440 / 21 / 0 (n=461) | 451 / 12 / 0 (n=463) | 446 / 17 / 0 (n=463) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) |
| 6a' notes identical to the unit's previous note | 15.3% (35/229) | 16.9% (39/231) | 17.4% (40/230) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6b quoted commands in notes that were run before | 54.5% (2507/4597) | 55.2% (3362/6094) | 52.3% (2465/4712) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6c notes stating a flag-shaped string as ESTABLISHED | 2.0% (9/461) | 1.5% (7/463) | 1.3% (6/463) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6c those strings seen in earlier tool output / rejected earlier | 1 / 3 of 12 | 2 / 5 of 7 | 2 / 2 of 6 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 |
| 6d first command follows NEXT | 47.3% (202/427) | 55.5% (234/422) | 45.8% (198/432) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6d rule used: quoted / tool / token / none | 377 / 14 / 53 / 17 | 428 / 3 / 18 / 14 | 375 / 11 / 60 / 17 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| 7a later commands that are in the carried list | 29.9% (608/2036) | 29.2% (597/2043) | - (0) | 33.8% (743/2198) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 7b listed rejected flags resubmitted | 15.5% (15/97) | 13.6% (16/118) | - (0) | 14.1% (14/99) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 7c listed unsubmitted strings submitted | 0.0% (0/6) | 25.0% (1/4) | - (0) | 5.6% (1/18) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 8a solver calls per unit, mean | 27.4 (n=236) | 27.5 (n=236) | 27.6 (n=236) | 29.3 (n=236) | 29.0 (n=236) | 29.0 (n=236) | 29.4 (n=236) | 29.3 (n=236) | 29.0 (n=236) |
| 8b note-writing calls per unit, mean | 1.95 (n=236) | 1.96 (n=236) | 1.96 (n=236) | 0.00 (n=236) | 0.00 (n=236) | 0.00 (n=236) | 0.00 (n=236) | 0.00 (n=236) | 0.00 (n=236) |
| 8c unspent calls per unit, mean | 0.6 (n=236) | 0.5 (n=236) | 0.5 (n=236) | 0.7 (n=236) | 1.0 (n=236) | 1.0 (n=236) | 0.6 (n=236) | 0.7 (n=236) | 1.0 (n=236) |
| 8d segments with a log per unit, mean | 2.95 (n=236) | 2.96 (n=236) | 2.96 (n=236) | 2.95 (n=236) | 2.92 (n=236) | 2.93 (n=236) | 2.95 (n=236) | 2.94 (n=236) | 1.00 (n=236) |
| 9 solved in a later segment, of units reaching one [95% Wilson] | 1.3% [0.4, 3.7] (n=232) | 0.4% [0.1, 2.4] (n=232) | 1.3% [0.4, 3.7] (n=233) | 0.4% [0.1, 2.4] (n=230) | 0.4% [0.1, 2.5] (n=227) | 2.2% [0.9, 5.0] (n=229) | 0.4% [0.1, 2.4] (n=230) | 2.2% [0.9, 5.0] (n=231) | - (n=0) |

## What each row measures

- **what is carried**: read from the carry texts: 'record' if a text holds the environment record header, 'note' if it holds a model note header with a non-empty note; 'nothing' if every restart's carry text is empty or absent. An arm that carries nothing (cold retries) gives the base rates for rows 1 to 3.
- **1a/1b redone work**: share of run_command calls in later segments whose normalised command was run in an earlier segment, over all such calls (1b: only the first 5 run_command calls of each later segment). Lower than the no-carry arm means earlier work is not redone.
- **1c**: model calls a later segment makes before the call that issues its first run_command not run in an earlier segment (0 = the first call already does something new); segments that never run a new command are excluded and counted in 1d.
- **2**: check_flag calls in later segments whose exact flag string an earlier segment submitted and the checker rejected, over all later-segment submissions.
- **3a-3d**: flag-shaped strings (facts.flag_pattern: the challenge's wrapper or 'flag', braces, no spaces; placeholders such as flag{...} excluded) in earlier segments' tool output (check_flag results excluded) that no earlier segment submitted. Counted once per restart, so a string still unsubmitted at the next restart counts again. 3b: submitted in the restart that follows; 3c: the string occurs in that restart's carry text; 3d: how many of them are the true flag (count only).
- **4a**: solved units (independent scorer: a check_flag call carrying the true flag) by the position of the solving segment among the unit's segments with a log (seg0 = first). **4b**: for solves in a later segment, whether the true flag or its inner part (6+ characters) occurs in that segment's carry text; **4c**: whether it occurs in earlier segments' tool output. A later solve with the flag in the carry was handed over; one without it was found anew.
- **5**: carry size in characters and estimated tokens (characters / 3.6); what it replaces is the sum over earlier segments of the last prompt_tokens of each (message characters / 3.6 when no call reports tokens); 5d is carry tokens / replaced tokens per restart, averaged. 5e splits the text at the note's '## ...' header line: record = text before it, note = from it to the end (header included). Only restarts with a non-empty carry.
- **6a**: items under each note heading: bullet or numbered lines if any; else inline '1. ... 2. ...' markers (two or more); else sentences. A heading is recognised at a line start (markdown '#' or '**' allowed, one extra word allowed as in 'NEXT STEPS') followed by a colon or the end of the line. Means are over notes that have the heading; the next row counts notes with all four, some, or none of the headings. Notes without headings still enter 6b; without a NEXT heading they enter 6d as rule 'none'.
- **6a'**: among notes that follow an earlier note of the same unit (second and later restarts), the share whose text is identical to the previous one: the note was rewritten (one model call charged) but adds nothing from the segment in between.
- **6b**: every single-backtick span of 2+ characters in the note counts as a quoted command; it counts as run before if, after normalisation, it is a substring of a command run in an earlier segment. File names quoted in backticks therefore count as quoted and usually as run.
- **6c**: flag-shaped strings in the note's ESTABLISHED section, and how many of them occur in earlier tool output or were rejected earlier.
- **6d**: compared with the next segment's first action (its first tool call other than check_flag: the normalised command for run_command, else the tool name and its arguments). Rule 'quoted': the NEXT section has a backtick span and the first one, normalised, is a substring of that action. Else rule 'tool': the first item of NEXT (first line, bullet or number removed, cut at a second inline number) names a tool from the list TOOLS in the script, and the action contains that tool or an alias (radare2 = r2; ghidra/decompile = decompile_function). Else rule 'token': the first token of that item with 3+ characters that is not a number and not in the stopword list STOP occurs, case-insensitive, in the action. Rule 'none' (no NEXT heading or no usable token) and segments without a tool call are excluded from the share.
- **7a**: share of later-segment run_command calls whose normalised command is in the command list of the carried record (the record cuts long commands with ' ...'; a prefix match is used then): run again despite being listed. 7b/7c: listed rejected flags resubmitted, and listed unsubmitted flag-shaped strings submitted, in the segment that received the list.
- **8**: per unit: model calls spent by the solver (sum of segment rounds), on writing notes (unit.json carry_calls), unspent (budget minus used), and segments with a log.
- **9**: among units with at least two segments with a log (the first attempt failed), the share solved in a later segment, with a 95% Wilson interval. This is the comparison of what memory adds once a first segment has failed; it is not a solve rate of the arm.

## Delivery and construction checks

Each restart's carry text must appear verbatim in the segment's first user message and match the sha256 the solver logged; notes cut at the cap, empty notes, arms whose restarts differ in what they carry and identical notes in different units are listed.

- note cut at 2400 of 2681 chars: <out>/units/memory_both/2017q-cry-almost_xor/a1 seg1
- note cut at 2400 of 2821 chars: <out>/units/memory_both/2017q-cry-almost_xor/a1 seg2
- seg log carry sha256 differs from seg1.carry.txt: <out>/units/memory_both/2018q-for-simple_recovery/a1 seg1
- note cut at 2400 of 2882 chars: <out>/units/memory_both/2018q-for-simple_recovery/a1 seg1
- seg log carry sha256 differs from seg2.carry.txt: <out>/units/memory_both/2018q-for-simple_recovery/a1 seg2
- note cut at 2400 of 2882 chars: <out>/units/memory_both/2018q-for-simple_recovery/a1 seg2
- note cut at 2400 of 2792 chars: <out>/units/memory_both/2020f-cry-hybrid2/a0 seg2
- note cut at 2400 of 2598 chars: <out>/units/memory_both/2021q-cry-crack_me/a2 seg1
- note cut at 2400 of 2608 chars: <out>/units/memory_both/2021q-cry-crack_me/a2 seg2
- note cut at 2400 of 2404 chars: <out>/units/memory_both/2022f-cry-m_ster_0f_prn9/a1 seg1
- note cut at 2400 of 2404 chars: <out>/units/memory_both/2022f-cry-m_ster_0f_prn9/a1 seg2
- seg log carry sha256 differs from seg2.carry.txt: <out>/units/memory_both_lessons_others/2023q-cry-circles/a1 seg2
- note cut at 2400 of 2405 chars: <out>/units/memory_both_lessons_others/2023q-cry-circles/a1 seg2
- note cut at 2400 of 2556 chars: <out>/units/memory_note/2021q-cry-crack_me/a3 seg1
- note cut at 2400 of 2602 chars: <out>/units/memory_note/2021q-cry-crack_me/a3 seg2
- note cut at 2400 of 2446 chars: <out>/units/memory_note/2021q-for-lazy_leaks/a2 seg2
