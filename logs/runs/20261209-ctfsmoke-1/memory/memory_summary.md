# Memory across restarts: mechanism measures

Units: 10 with unit.json; restarts: 2. A restart is a segment with a log that follows at least one earlier segment with a log in the same unit (crashed segments are skipped); 'earlier' always means earlier segments of the same unit. Commands are compared after the normalisation experiments.metrics uses (whitespace collapsed), exactly unless stated. n is given in every cell: 'x% (k/n)' or 'mean (n=...)'.

## Per arm

| measure | restart2 | single |
|---|---|---|
| units with unit.json | 2 | 8 |
| units reaching a second segment | 2 | 0 |
| restarts (later segments with a log) | 2 | 0 |
| what is carried (from the carry texts) | record | nothing |
| restarts with non-empty carry text | 100.0% (2/2) | - (0) |
| restarts carrying a record / a note | 2 / 0 | 0 / 0 |
| 1a commands in later segments already run earlier | 0.0% (0/24) | - (0) |
| 1b same, first 5 commands of each later segment | 0.0% (0/10) | - (0) |
| 1c model calls before the first new command, mean | 0.0 (n=2) | - (n=0) |
| 1d later segments with no new command | 0.0% (0/2) | - (0) |
| 2 later submissions of an already-rejected flag | - (0) | - (0) |
| 3a restarts with an unsubmitted flag-shaped string seen earlier | 0.0% (0/2) | - (0) |
| 3b such strings submitted in the next segment | - (0) | - (0) |
| 3c such strings present in the carry text | - (0) | - (0) |
| 3d such strings equal to the true flag | 0 | 0 |
| 4a solved units by segment of the solve | none | seg0: 2 |
| 4b later-segment solves with the flag in the carry | - (0) | - (0) |
| 4c later-segment solves with the flag in earlier tool output | - (0) | - (0) |
| 5a carry characters, mean | 3248 (n=2) | - (n=0) |
| 5b carry tokens (chars / 3.6), mean | 902 (n=2) | - (n=0) |
| 5c tokens of the context it replaces, mean | 7992 (n=2) | - (n=0) |
| 5d carry / replaced, mean ratio | 0.134 (n=2) | - (n=0) |
| 5e record chars / note chars, mean | 3248 / 0 (n=2) | - (n=0) |
| 6a note items under ESTABLISHED, mean | - (n=0) | - (n=0) |
| 6a note items under RULED OUT, mean | - (n=0) | - (n=0) |
| 6a note items under OPEN IDEAS, mean | - (n=0) | - (n=0) |
| 6a note items under NEXT, mean | - (n=0) | - (n=0) |
| 6a notes with all four / some / none of the headings | 0 / 0 / 0 (n=0) | 0 / 0 / 0 (n=0) |
| 6a' notes identical to the unit's previous note | - (0) | - (0) |
| 6b quoted commands in notes that were run before | - (0) | - (0) |
| 6c notes stating a flag-shaped string as ESTABLISHED | - (0) | - (0) |
| 6c those strings seen in earlier tool output / rejected earlier | 0 / 0 of 0 | 0 / 0 of 0 |
| 6d first command follows NEXT | - (0) | - (0) |
| 6d rule used: quoted / tool / token / none | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| 7a later commands that are in the carried list | 0.0% (0/24) | - (0) |
| 7b listed rejected flags resubmitted | - (0) | - (0) |
| 7c listed unsubmitted strings submitted | - (0) | - (0) |
| 8a solver calls per unit, mean | 23.0 (n=2) | 11.5 (n=8) |
| 8b note-writing calls per unit, mean | 0.00 (n=2) | 0.00 (n=8) |
| 8c unspent calls per unit, mean | 1.0 (n=2) | 12.5 (n=8) |
| 8d segments with a log per unit, mean | 2.00 (n=2) | 1.00 (n=8) |
| 9 solved in a later segment, of units reaching one [95% Wilson] | 0.0% [0.0, 65.8] (n=2) | - (n=0) |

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

None found.
