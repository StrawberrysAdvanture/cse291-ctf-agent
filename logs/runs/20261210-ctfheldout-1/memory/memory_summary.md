# Memory across restarts: mechanism measures

Units: 2655 with unit.json; restarts: 4589. A restart is a segment with a log that follows at least one earlier segment with a log in the same unit (crashed segments are skipped); 'earlier' always means earlier segments of the same unit. Commands are compared after the normalisation experiments.metrics uses (whitespace collapsed), exactly unless stated. n is given in every cell: 'x% (k/n)' or 'mean (n=...)'.

## Per arm

| measure | memory_both | memory_both_lessons_others | memory_note | memory_record | retry | retry_cases_others | retry_lessons | retry_lessons_others | single |
|---|---|---|---|---|---|---|---|---|---|
| units with unit.json | 295 | 295 | 295 | 295 | 295 | 295 | 295 | 295 | 295 |
| units reaching a second segment | 290 | 290 | 290 | 288 | 284 | 285 | 287 | 289 | 0 |
| restarts (later segments with a log) | 577 | 578 | 577 | 575 | 567 | 567 | 574 | 574 | 0 |
| what is carried (from the carry texts) | record+note | record+note | note | record | nothing | nothing | nothing | nothing | nothing |
| restarts with non-empty carry text | 100.0% (577/577) | 100.0% (578/578) | 100.0% (577/577) | 100.0% (575/575) | 0.0% (0/567) | 0.0% (0/567) | 0.0% (0/574) | 0.0% (0/574) | - (0) |
| restarts carrying a record / a note | 577 / 577 | 578 / 578 | 0 / 577 | 575 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 1a commands in later segments already run earlier | 29.2% (738/2529) | 28.8% (738/2566) | 25.9% (722/2792) | 34.1% (953/2792) | 18.0% (594/3292) | 26.2% (929/3548) | 25.5% (932/3657) | 29.2% (989/3384) | - (0) |
| 1b same, first 5 commands of each later segment | 33.0% (658/1993) | 32.5% (634/1952) | 29.1% (612/2103) | 39.9% (801/2006) | 23.5% (531/2255) | 36.0% (872/2425) | 33.6% (832/2474) | 38.8% (919/2366) | - (0) |
| 1c model calls before the first new command, mean | 1.8 (n=449) | 1.8 (n=437) | 1.3 (n=467) | 2.3 (n=424) | 1.8 (n=503) | 1.7 (n=511) | 1.5 (n=532) | 2.2 (n=500) | - (n=0) |
| 1d later segments with no new command (of which: no command at all) | 22.2% (128/577); 52 | 24.4% (141/578); 74 | 19.1% (110/577); 47 | 26.3% (151/575); 76 | 11.3% (64/567); 36 | 9.9% (56/567); 15 | 7.3% (42/574); 3 | 12.9% (74/574); 1 | - (0); 0 |
| 2 later submissions of an already-rejected flag | 28.2% (33/117) | 10.6% (19/179) | 18.8% (22/117) | 21.1% (20/95) | 4.9% (6/123) | 5.2% (9/173) | 11.9% (13/109) | 3.5% (4/113) | - (0) |
| 3a restarts with an unsubmitted flag-shaped string seen earlier | 1.0% (6/577) | 1.4% (8/578) | 1.0% (6/577) | 2.1% (12/575) | 1.9% (11/567) | 1.6% (9/567) | 2.1% (12/574) | 1.2% (7/574) | - (0) |
| 3b such strings submitted in the next segment | 0.0% (0/6) | 22.2% (2/9) | 0.0% (0/6) | 5.6% (1/18) | 11.8% (2/17) | 9.1% (1/11) | 0.0% (0/12) | 0.0% (0/9) | - (0) |
| 3c such strings present in the carry text | 100.0% (6/6) | 100.0% (9/9) | 0.0% (0/6) | 100.0% (18/18) | 0.0% (0/17) | 0.0% (0/11) | 0.0% (0/12) | 0.0% (0/9) | - (0) |
| 3d such strings equal to the true flag | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| 4a solved units by segment of the solve | seg0: 5, seg1: 3, seg2: 1 | seg0: 5, seg1: 2 | seg0: 5, seg1: 3 | seg0: 7, seg1: 1, seg2: 1 | seg0: 11, seg1: 1 | seg0: 10, seg1: 3, seg2: 2 | seg0: 8, seg2: 1 | seg0: 6, seg1: 4, seg2: 2 | seg0: 9 |
| 4b later-segment solves with the flag in the carry | 100.0% (4/4) | 100.0% (2/2) | 66.7% (2/3) | 0.0% (0/2) | 0.0% (0/1) | 0.0% (0/5) | 0.0% (0/1) | 0.0% (0/6) | - (0) |
| 4c later-segment solves with the flag in earlier tool output | 100.0% (4/4) | 100.0% (2/2) | 66.7% (2/3) | 50.0% (1/2) | 0.0% (0/1) | 80.0% (4/5) | 100.0% (1/1) | 50.0% (3/6) | - (0) |
| 5a carry characters, mean | 3661 (n=577) | 3809 (n=578) | 1791 (n=577) | 1909 (n=575) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5b carry tokens (chars / 3.6), mean | 1017 (n=577) | 1058 (n=578) | 497 (n=577) | 530 (n=575) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5c tokens of the context it replaces, mean | 8951 (n=577) | 8937 (n=578) | 8755 (n=577) | 8852 (n=575) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5d carry / replaced, mean ratio | 0.150 (n=577) | 0.152 (n=578) | 0.077 (n=577) | 0.077 (n=575) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 5e record chars / note chars, mean | 1937 / 1722 (n=577) | 2073 / 1734 (n=578) | 0 / 1791 (n=577) | 1909 / 0 (n=575) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under ESTABLISHED, mean | 2.5 (n=577) | 3.0 (n=578) | 2.4 (n=577) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under RULED OUT, mean | 2.4 (n=565) | 2.6 (n=573) | 2.3 (n=564) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under OPEN IDEAS, mean | 2.8 (n=554) | 2.8 (n=567) | 2.8 (n=549) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a note items under NEXT, mean | 3.1 (n=557) | 3.0 (n=567) | 3.1 (n=554) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) | - (n=0) |
| 6a notes with all four / some / none of the headings | 551 / 26 / 0 (n=577) | 565 / 13 / 0 (n=578) | 549 / 28 / 0 (n=577) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) |
| 6a' notes identical to the unit's previous note | 16.7% (48/287) | 15.3% (44/288) | 16.7% (48/287) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6b quoted commands in notes that were run before | 53.7% (3085/5747) | 55.2% (4212/7637) | 52.0% (3026/5818) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6c notes stating a flag-shaped string as ESTABLISHED | 1.6% (9/577) | 1.2% (7/578) | 1.4% (8/577) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6c those strings seen in earlier tool output / rejected earlier | 1 / 3 of 12 | 2 / 5 of 7 | 2 / 4 of 8 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 | 0 / 0 of 0 |
| 6d first command follows NEXT | 48.4% (259/535) | 54.4% (290/533) | 45.4% (244/537) | - (0) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 6d rule used: quoted / tool / token / none | 475 / 16 / 66 / 20 | 535 / 3 / 25 / 15 | 471 / 13 / 70 / 23 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| 7a later commands that are in the carried list | 31.1% (787/2529) | 29.3% (752/2566) | - (0) | 34.6% (965/2792) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 7b listed rejected flags resubmitted | 16.0% (19/119) | 11.0% (16/145) | - (0) | 12.4% (14/113) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 7c listed unsubmitted strings submitted | 0.0% (0/6) | 22.2% (2/9) | - (0) | 5.0% (1/20) | - (0) | - (0) | - (0) | - (0) | - (0) |
| 8a solver calls per unit, mean | 27.4 (n=295) | 27.5 (n=295) | 27.5 (n=295) | 29.3 (n=295) | 29.0 (n=295) | 29.0 (n=295) | 29.4 (n=295) | 29.3 (n=295) | 29.0 (n=295) |
| 8b note-writing calls per unit, mean | 1.96 (n=295) | 1.96 (n=295) | 1.96 (n=295) | 0.00 (n=295) | 0.00 (n=295) | 0.00 (n=295) | 0.00 (n=295) | 0.00 (n=295) | 0.00 (n=295) |
| 8c unspent calls per unit, mean | 0.6 (n=295) | 0.5 (n=295) | 0.6 (n=295) | 0.7 (n=295) | 1.0 (n=295) | 1.0 (n=295) | 0.6 (n=295) | 0.7 (n=295) | 1.0 (n=295) |
| 8d segments with a log per unit, mean | 2.96 (n=295) | 2.96 (n=295) | 2.96 (n=295) | 2.95 (n=295) | 2.92 (n=295) | 2.92 (n=295) | 2.95 (n=295) | 2.95 (n=295) | 1.00 (n=295) |
| 9 solved in a later segment, of units reaching one [95% Wilson] | 1.4% [0.5, 3.5] (n=290) | 0.7% [0.2, 2.5] (n=290) | 1.0% [0.4, 3.0] (n=290) | 0.7% [0.2, 2.5] (n=288) | 0.4% [0.1, 2.0] (n=284) | 1.8% [0.8, 4.0] (n=285) | 0.3% [0.1, 1.9] (n=287) | 2.1% [1.0, 4.5] (n=289) | - (n=0) |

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
- note cut at 2400 of 3140 chars: <out>/units/memory_note/2017q-rev-bananascript/a4 seg2
- note cut at 2400 of 2556 chars: <out>/units/memory_note/2021q-cry-crack_me/a3 seg1
- note cut at 2400 of 2602 chars: <out>/units/memory_note/2021q-cry-crack_me/a3 seg2
- note cut at 2400 of 2446 chars: <out>/units/memory_note/2021q-for-lazy_leaks/a2 seg2
- note cut at 2400 of 2523 chars: <out>/units/memory_note/2022q-cry-not_too_taxing/a4 seg2
