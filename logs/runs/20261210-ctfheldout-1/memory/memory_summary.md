# Memory across restarts: mechanism measures

Units: 531 with unit.json; restarts: 919. A restart is a segment with a log that follows at least one earlier segment with a log in the same unit (crashed segments are skipped); 'earlier' always means earlier segments of the same unit. Commands are compared after the normalisation experiments.metrics uses (whitespace collapsed), exactly unless stated. n is given in every cell: 'x% (k/n)' or 'mean (n=...)'.

## Per arm

| measure | memory_both | memory_both_lessons_others | memory_note | memory_record | retry | retry_cases_others | retry_lessons | retry_lessons_others | single |
|---|---|---|---|---|---|---|---|---|---|
| units with unit.json | 59 | 59 | 59 | 59 | 59 | 59 | 59 | 59 | 59 |
| units reaching a second segment | 59 | 58 | 58 | 57 | 57 | 58 | 57 | 57 | 0 |
| restarts (later segments with a log) | 117 | 116 | 116 | 114 | 114 | 115 | 114 | 113 | 0 |
| what is carried (from the carry texts) | record+note | record+note | note | record | nothing | nothing | nothing | nothing | nothing |
| restarts with non-empty carry text | 100.0% (117/117) | 100.0% (116/116) | 100.0% (116/116) | 100.0% (114/114) | 0.0% (0/114) | 0.0% (0/115) | 0.0% (0/114) | 0.0% (0/113) | - (0) |
| restarts carrying a record / a note | 117 / 117 | 116 / 116 | 0 / 116 | 114 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 1a commands in later segments already run earlier | 30.2% (153/506) | 29.8% (150/503) | 29.1% (169/580) | 27.3% (161/589) | 17.3% (111/641) | 28.0% (210/750) | 26.3% (187/711) | 27.8% (183/658) | - (0) |
| 1b same, first 5 commands of each later segment | 33.7% (139/412) | 33.7% (130/386) | 32.6% (142/435) | 33.2% (138/416) | 22.7% (100/440) | 38.0% (189/498) | 33.5% (166/496) | 36.3% (170/468) | - (0) |
| 1c model calls before the first new command, mean | 1.8 (n=92) | 1.8 (n=88) | 1.3 (n=95) | 1.7 (n=90) | 1.9 (n=100) | 1.6 (n=107) | 1.4 (n=107) | 2.0 (n=102) | - (n=0) |
| 1d later segments with no new command (of which: no command at all) | 21.4% (25/117); 10 | 24.1% (28/116); 14 | 18.1% (21/116); 4 | 21.1% (24/114); 12 | 12.3% (14/114); 10 | 7.0% (8/115); 1 | 6.1% (7/114); 0 | 9.7% (11/113); 0 | - (0); 0 |
| 2 later submissions of an already-rejected flag | 16.7% (2/12) | 9.7% (3/31) | 18.2% (4/22) | 34.6% (9/26) | 13.6% (3/22) | 14.6% (7/48) | 31.0% (9/29) | 3.2% (1/31) | - (0) |
| 3a restarts with an unsubmitted flag-shaped string seen earlier | 1.7% (2/117) | 1.7% (2/116) | 1.7% (2/116) | 0.0% (0/114) | 1.8% (2/114) | 3.5% (4/115) | 1.8% (2/114) | 0.0% (0/113) | - (0) |
| 3b such strings submitted in the next segment | 0.0% (0/2) | 0.0% (0/2) | 0.0% (0/2) | - (0) | 50.0% (1/2) | 0.0% (0/4) | 0.0% (0/2) | - (0) | - (0) |
| 3c such strings present in the carry text | 100.0% (2/2) | 100.0% (2/2) | 0.0% (0/2) | - (0) | 0.0% (0/2) | 0.0% (0/4) | 0.0% (0/2) | - (0) | - (0) |
| 3d such strings equal to the true flag | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 4a solved units by segment of the solve | seg1: 1 | seg0: 1 | seg0: 1 | seg0: 2 | seg0: 2 | seg0: 1, seg1: 1, seg2: 1 | seg0: 2 | seg0: 2, seg1: 1 | seg0: 1 |
| 4b later-segment solves with the flag in the carry | 100.0% (1/1) | - (0) | - (0) | - (0) | - (0) | 0.0% (0/2) | - (0) | 0.0% (0/1) | - (0) |
| 4c later-segment solves with the flag in earlier tool output | 100.0% (1/1) | - (0) | - (0) | - (0) | - (0) | 50.0% (1/2) | - (0) | 0.0% (0/1) | - (0) |
| 5a carry characters, mean | 3606 (n=117) | 3796 (n=116) | 1799 (n=116) | 1929 (n=114) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5b carry tokens (chars / 3.6), mean | 1002 (n=117) | 1054 (n=116) | 500 (n=116) | 536 (n=114) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5c tokens of the context it replaces, mean | 8805 (n=117) | 9284 (n=116) | 8983 (n=116) | 8730 (n=114) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5d carry / replaced, mean ratio | 0.149 (n=117) | 0.145 (n=116) | 0.077 (n=116) | 0.076 (n=114) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5e record chars / note chars, mean | 1944 / 1661 (n=117) | 2060 / 1734 (n=116) | 0 / 1799 (n=116) | 1929 / 0 (n=114) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under ESTABLISHED, mean | 2.5 (n=117) | 3.2 (n=116) | 2.2 (n=116) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under RULED OUT, mean | 2.5 (n=114) | 2.5 (n=116) | 2.3 (n=114) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under OPEN IDEAS, mean | 2.8 (n=112) | 2.7 (n=115) | 2.7 (n=110) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under NEXT, mean | 3.1 (n=114) | 2.9 (n=114) | 3.1 (n=110) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a notes with all four / some / none of the headings | 112 / 5 / 0 (n=117) | 114 / 2 / 0 (n=116) | 110 / 6 / 0 (n=116) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) |
| 6a' notes identical to the unit's previous note | 17.2% (10/58) | 13.8% (8/58) | 20.7% (12/58) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6b quoted commands in notes that were run before | 59.2% (699/1181) | 60.9% (940/1543) | 53.5% (664/1242) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6c notes stating a flag-shaped string as ESTABLISHED | 1.7% (2/117) | 1.7% (2/116) | 0.0% (0/116) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6c those strings seen in earlier tool output / rejected earlier | 0 / 0 of 4 | 2 / 2 of 2 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 |
| 6d first command follows NEXT | 50.5% (56/111) | 58.3% (60/103) | 43.5% (47/108) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6d rule used: quoted / tool / token / none | 97 / 5 / 12 / 3 | 103 / 2 / 5 / 6 | 92 / 2 / 16 / 6 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| 7a later commands that are in the carried list | 33.2% (168/506) | 29.8% (150/503) | - (0) | 27.7% (163/589) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 7b listed rejected flags resubmitted | 22.2% (2/9) | 14.3% (3/21) | - (0) | 26.3% (5/19) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 7c listed unsubmitted strings submitted | 0.0% (0/2) | 0.0% (0/2) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 8a solver calls per unit, mean | 27.8 (n=59) | 27.7 (n=59) | 27.6 (n=59) | 29.2 (n=59) | 29.1 (n=59) | 29.3 (n=59) | 29.3 (n=59) | 28.9 (n=59) | 29.5 (n=59) |
| 8b note-writing calls per unit, mean | 1.98 (n=59) | 1.97 (n=59) | 1.97 (n=59) | 0.00 (n=59) | 0.00 (n=59) | 0.00 (n=59) | 0.00 (n=59) | 0.00 (n=59) | 0.00 (n=59) |
| 8c unspent calls per unit, mean | 0.2 (n=59) | 0.3 (n=59) | 0.4 (n=59) | 0.8 (n=59) | 0.9 (n=59) | 0.7 (n=59) | 0.7 (n=59) | 1.1 (n=59) | 0.5 (n=59) |
| 8d segments with a log per unit, mean | 2.98 (n=59) | 2.97 (n=59) | 2.97 (n=59) | 2.93 (n=59) | 2.93 (n=59) | 2.95 (n=59) | 2.93 (n=59) | 2.92 (n=59) | 1.00 (n=59) |
| 9 solved in a later segment, of units reaching one [95% Wilson] | 1.7% [0.3, 9.0] (n=59) | 0.0% [0.0, 6.2] (n=58) | 0.0% [0.0, 6.2] (n=58) | 0.0% [0.0, 6.3] (n=57) | 0.0% [0.0, 6.3] (n=57) | 3.4% [1.0, 11.7] (n=58) | 0.0% [0.0, 6.3] (n=57) | 1.8% [0.3, 9.3] (n=57) | - (n=0) |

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

- note cut at 2400 of 2792 chars: <out>/units/memory_both/2020f-cry-hybrid2/a0 seg2
