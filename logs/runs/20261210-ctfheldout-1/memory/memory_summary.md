# Memory across restarts: mechanism measures

Units: 1593 with unit.json; restarts: 2754. A restart is a segment with a log that follows at least one earlier segment with a log in the same unit (crashed segments are skipped); 'earlier' always means earlier segments of the same unit. Commands are compared after the normalisation experiments.metrics uses (whitespace collapsed), exactly unless stated. n is given in every cell: 'x% (k/n)' or 'mean (n=...)'.

## Per arm

| measure | memory_both | memory_both_lessons_others | memory_note | memory_record | retry | retry_cases_others | retry_lessons | retry_lessons_others | single |
|---|---|---|---|---|---|---|---|---|---|
| units with unit.json | 177 | 177 | 177 | 177 | 177 | 177 | 177 | 177 | 177 |
| units reaching a second segment | 175 | 173 | 175 | 172 | 170 | 172 | 173 | 173 | 0 |
| restarts (later segments with a log) | 347 | 345 | 348 | 344 | 340 | 341 | 346 | 343 | 0 |
| what is carried (from the carry texts) | record+note | record+note | note | record | nothing | nothing | nothing | nothing | nothing |
| restarts with non-empty carry text | 100.0% (347/347) | 100.0% (345/345) | 100.0% (348/348) | 100.0% (344/344) | 0.0% (0/340) | 0.0% (0/341) | 0.0% (0/346) | 0.0% (0/343) | - (0) |
| restarts carrying a record / a note | 347 / 347 | 345 / 345 | 0 / 348 | 344 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 1a commands in later segments already run earlier | 27.0% (412/1524) | 28.6% (434/1518) | 26.4% (462/1750) | 33.1% (554/1672) | 18.5% (360/1947) | 25.8% (561/2172) | 26.0% (570/2190) | 29.9% (603/2017) | - (0) |
| 1b same, first 5 commands of each later segment | 31.0% (377/1215) | 32.4% (369/1140) | 30.0% (388/1295) | 39.6% (485/1226) | 24.3% (327/1345) | 35.3% (522/1480) | 33.7% (505/1498) | 38.9% (553/1421) | - (0) |
| 1c model calls before the first new command, mean | 1.8 (n=277) | 1.8 (n=258) | 1.3 (n=279) | 2.3 (n=261) | 1.9 (n=300) | 1.7 (n=310) | 1.5 (n=321) | 2.2 (n=303) | - (n=0) |
| 1d later segments with no new command (of which: no command at all) | 20.2% (70/347); 29 | 25.2% (87/345); 47 | 19.8% (69/348); 26 | 24.1% (83/344); 43 | 11.8% (40/340); 22 | 9.1% (31/341); 10 | 7.2% (25/346); 1 | 11.7% (40/343); 0 | - (0); 0 |
| 2 later submissions of an already-rejected flag | 25.7% (18/70) | 6.5% (7/108) | 10.9% (6/55) | 16.4% (9/55) | 6.5% (5/77) | 7.3% (9/123) | 15.3% (11/72) | 4.2% (3/71) | - (0) |
| 3a restarts with an unsubmitted flag-shaped string seen earlier | 1.2% (4/347) | 0.6% (2/345) | 1.1% (4/348) | 2.0% (7/344) | 2.1% (7/340) | 2.3% (8/341) | 2.6% (9/346) | 0.9% (3/343) | - (0) |
| 3b such strings submitted in the next segment | 0.0% (0/4) | 0.0% (0/2) | 0.0% (0/4) | 8.3% (1/12) | 14.3% (1/7) | 12.5% (1/8) | 0.0% (0/9) | 0.0% (0/3) | - (0) |
| 3c such strings present in the carry text | 100.0% (4/4) | 100.0% (2/2) | 0.0% (0/4) | 100.0% (12/12) | 0.0% (0/7) | 0.0% (0/8) | 0.0% (0/9) | 0.0% (0/3) | - (0) |
| 3d such strings equal to the true flag | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| 4a solved units by segment of the solve | seg0: 2, seg1: 3 | seg0: 4, seg1: 1 | seg0: 2, seg1: 2 | seg0: 5, seg2: 1 | seg0: 7 | seg0: 5, seg1: 3, seg2: 1 | seg0: 4, seg2: 1 | seg0: 4, seg1: 3, seg2: 2 | seg0: 5 |
| 4b later-segment solves with the flag in the carry | 100.0% (3/3) | 100.0% (1/1) | 50.0% (1/2) | 0.0% (0/1) | - (0) | 0.0% (0/4) | 0.0% (0/1) | 0.0% (0/5) | - (0) |
| 4c later-segment solves with the flag in earlier tool output | 100.0% (3/3) | 100.0% (1/1) | 50.0% (1/2) | 100.0% (1/1) | - (0) | 75.0% (3/4) | 100.0% (1/1) | 40.0% (2/5) | - (0) |
| 5a carry characters, mean | 3680 (n=347) | 3790 (n=345) | 1790 (n=348) | 1886 (n=344) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5b carry tokens (chars / 3.6), mean | 1022 (n=347) | 1053 (n=345) | 497 (n=348) | 524 (n=344) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5c tokens of the context it replaces, mean | 8914 (n=347) | 8980 (n=345) | 8697 (n=348) | 8826 (n=344) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5d carry / replaced, mean ratio | 0.150 (n=347) | 0.151 (n=345) | 0.078 (n=348) | 0.076 (n=344) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5e record chars / note chars, mean | 1966 / 1713 (n=347) | 2055 / 1733 (n=345) | 0 / 1790 (n=348) | 1886 / 0 (n=344) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under ESTABLISHED, mean | 2.5 (n=347) | 3.1 (n=345) | 2.3 (n=348) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under RULED OUT, mean | 2.4 (n=338) | 2.6 (n=341) | 2.2 (n=342) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under OPEN IDEAS, mean | 2.8 (n=332) | 2.8 (n=335) | 2.8 (n=338) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under NEXT, mean | 3.0 (n=331) | 3.0 (n=336) | 3.1 (n=338) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a notes with all four / some / none of the headings | 329 / 18 / 0 (n=347) | 334 / 11 / 0 (n=345) | 338 / 10 / 0 (n=348) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) |
| 6a' notes identical to the unit's previous note | 15.1% (26/172) | 16.3% (28/172) | 17.3% (30/173) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6b quoted commands in notes that were run before | 55.0% (1860/3384) | 55.6% (2484/4469) | 52.6% (1869/3554) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6c notes stating a flag-shaped string as ESTABLISHED | 2.0% (7/347) | 2.0% (7/345) | 1.4% (5/348) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6c those strings seen in earlier tool output / rejected earlier | 1 / 1 of 10 | 2 / 5 of 7 | 2 / 2 of 5 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 |
| 6d first command follows NEXT | 46.6% (149/320) | 55.3% (172/311) | 45.3% (148/327) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6d rule used: quoted / tool / token / none | 281 / 7 / 43 / 16 | 317 / 2 / 13 / 13 | 279 / 7 / 52 / 10 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| 7a later commands that are in the carried list | 28.3% (432/1524) | 28.7% (436/1518) | - (0) | 33.6% (562/1672) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 7b listed rejected flags resubmitted | 15.0% (12/80) | 7.6% (7/92) | - (0) | 9.1% (5/55) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 7c listed unsubmitted strings submitted | 0.0% (0/4) | 0.0% (0/2) | - (0) | 7.1% (1/14) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 8a solver calls per unit, mean | 27.5 (n=177) | 27.4 (n=177) | 27.6 (n=177) | 29.2 (n=177) | 29.0 (n=177) | 29.1 (n=177) | 29.5 (n=177) | 29.1 (n=177) | 29.0 (n=177) |
| 8b note-writing calls per unit, mean | 1.96 (n=177) | 1.95 (n=177) | 1.97 (n=177) | 0.00 (n=177) | 0.00 (n=177) | 0.00 (n=177) | 0.00 (n=177) | 0.00 (n=177) | 0.00 (n=177) |
| 8c unspent calls per unit, mean | 0.6 (n=177) | 0.7 (n=177) | 0.4 (n=177) | 0.8 (n=177) | 1.0 (n=177) | 0.9 (n=177) | 0.5 (n=177) | 0.9 (n=177) | 1.0 (n=177) |
| 8d segments with a log per unit, mean | 2.96 (n=177) | 2.95 (n=177) | 2.97 (n=177) | 2.94 (n=177) | 2.92 (n=177) | 2.93 (n=177) | 2.95 (n=177) | 2.94 (n=177) | 1.00 (n=177) |
| 9 solved in a later segment, of units reaching one [95% Wilson] | 1.7% [0.6, 4.9] (n=175) | 0.6% [0.1, 3.2] (n=173) | 1.1% [0.3, 4.1] (n=175) | 0.6% [0.1, 3.2] (n=172) | 0.0% [0.0, 2.2] (n=170) | 2.3% [0.9, 5.8] (n=172) | 0.6% [0.1, 3.2] (n=173) | 2.9% [1.2, 6.6] (n=173) | - (n=0) |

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
- note cut at 2400 of 2446 chars: <out>/units/memory_note/2021q-for-lazy_leaks/a2 seg2
