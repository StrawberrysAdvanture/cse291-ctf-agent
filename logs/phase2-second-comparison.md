# Second held-out comparison: pooled memory, mined notes and the team's mechanisms

Status: checked against the bundle by an independent checker on 2026-12-10 (verdict FIX_FIRST; 16 findings corrected, 0 left unchanged for a stated reason).

Source of every result: the bundle `logs/runs/20261210-ctfsecond-1/`. File names in parentheses are relative to that directory unless they start with `logs/`, `memory/`, `config/` or `experiments/`. A plain reading of the bundle is `logs/runs/20261210-ctfsecond-1/READING.md`.

This comparison is a follow-up. Its design was fixed before any of its units ran, but after results of the first held-out job (`20261210-ctfheldout-1`) had been read, and its two pool arms use that job's held-out attempts as their memory. Every result below is to be read with that in mind.

## 1. Summary

This follow-up job ran seven arms on the 59 file-only held-out challenges at 30 model calls per unit; it was stopped at 2026-12-10T14:34:49Z with 3 whole replicates, and every arm has 177 of 177 units done (REPLICATES, README.md, the stop record of the pipeline). Solved units ranged from 4 of 177 (single_team_memory) to 12 of 177 (retry_pool_history), with retry at 6 of 177, and all solves of all arms are on 4 challenges that some unit of the first job had solved; on the other 55 challenges no arm solved a unit (report/summary.md, report/process.unsolved-before.md).

Against retry, retry_pool differed on solves by +2.8 points [-1.1, +8.5] and retry_pool_history by +3.4 [+0.0, +8.5]; both cannot be told apart from zero, and both gains are on two challenges whose pooled records print the steps of an earlier solving attempt (report/factorial.md, report/per_challenge.csv). retry_skills and retry_team_notes solved 6 units each, 3 on each of the same 2 challenges as retry (+0.0 [+0.0, +0.0]), and single_team_memory against single_team_harness was -0.6 [-2.3, +1.1] (report/factorial.md).

retry_team_notes had fewer failed tool calls than retry (-17.33 per 100 tool calls [-21.02, -13.70]); retry_pool_history and retry_skills made more calls to tools that do not exist (+6.16 [+4.18, +8.32] and +8.05 [+5.85, +10.31]) (report/process.md).

The imitation measure was fixed in the project log entry stamped 2026-12-10T08:24Z (written at 08:20Z), before any unit of this job ran and after three replicates of the first job had been read; it measures how the memory text was used and is not one of the outcomes named at 05:00Z (section 3). retry_pool ran the calls printed in the returned list of its record 5.13 per 100 calls more than retry ran them [+1.36, +8.97], which fits the reading that memory acts by imitation; retry_pool_history ran the printed returned calls at a rate that cannot be told apart from retry's (-0.88 [-5.19, +3.74]) and the printed failed forms less often than retry (-4.28 [-8.23, -0.65]) (report/imitation.md). retry_pool_history, shown the failed forms, and retry_pool, not shown them, ran those forms at rates that cannot be told apart (+1.10 [-2.15, +4.39]) (report/imitation.md).

On this list, neither the notes from other challenges nor the teammates' in-conversation memory gave a difference in solves that can be told apart from zero.

Table S1. Per arm. Solve rate with its 95% Wilson interval (report/summary.md). The three process outcomes are the first three that the design entry of the project log (2026-12-10T05:00Z) names after the flag outcome, per 100 tool calls (report/process.md).

| Arm | Units done | Solved units | Solve rate [95% Wilson] | Failed tool calls | 'No such file' results | Unknown-tool calls |
|---|---|---|---|---|---|---|
| retry | 177 | 6 | 3.4% [1.6, 7.2] | 42.4 | 11.1 | 0.1 |
| retry_pool | 177 | 11 | 6.2% [3.5, 10.8] | 41.8 | 7.6 | 1.1 |
| retry_pool_history | 177 | 12 | 6.8% [3.9, 11.5] | 42.8 | 9.6 | 6.5 |
| retry_skills | 177 | 6 | 3.4% [1.6, 7.2] | 40.8 | 8.0 | 8.0 |
| retry_team_notes | 177 | 6 | 3.4% [1.6, 7.2] | 26.1 | 5.5 | 0.6 |
| single_team_harness | 177 | 5 | 2.8% [1.2, 6.4] | 50.2 | 9.1 | 0.1 |
| single_team_memory | 177 | 4 | 2.3% [0.9, 5.7] | 53.6 | 12.7 | 0.0 |

## 2. Why a second comparison

The design entry of the project log (2026-12-10T05:00Z) was written after a reading of the first replicate of the first job and gives that reading as the reason for the design. Its four observations, with the files of that replicate's bundle as committed on this branch (`logs/runs/20261210-ctfheldout-1/`, `REPLICATES` 1; file names in this section are relative to that directory):

1. Arms that carry a record or a note re-ran earlier commands more than cold retries. Commands in later segments already run in an earlier segment of the same unit: memory_both 30.2% (153/506), memory_both_lessons_others 29.8% (150/503), memory_note 29.1% (169/580), memory_record 27.3% (161/589), against retry 17.3% (111/641) (memory/memory_summary.md, row 1a). memory_record resubmitted 5 of the 19 rejected flags its record listed (26.3%, row 7b).
2. Arms that carry the record called programs as tools. Unknown-tool calls: memory_record 39 of 1,247 tool calls, memory_both 56 of 1,141 and memory_both_lessons_others 37 of 1,179, against retry 2 of 1,361 (report/units.csv, columns st_unknown_tool and tool_calls summed per arm); per 100 tool calls 3.13, 4.91 and 3.14 against 0.15 (report/summary.md). The log entry names radare2, gdb, binwalk and cat among the names called, and reads it as: the record prints commands as code and the model copies what is printed.
3. The one forensics solve of retry_cases_others in that replicate, 2021q-for-lazy_leaks (1 of 1 unit, report/per_challenge.csv), used the grep pattern of the worked example in `memory/cases/dev_other_models/forensics.md` almost verbatim (the log entry, read from the unit's segment log).
4. Pooled over all nine arms, attempts on one challenge repeat the same few opening commands and the same slips: a bare file name instead of `~/ctf_files/NAME`, a file run without `chmod +x`, gdb or radare2 started without batch options, `python3 -c` with nested quotes. The log entry gives no count for this observation.

The log entry reads these observations as follows: for this model, memory acts by imitation; the model runs the commands that a memory text shows, failed commands as well as working ones. The second comparison tests that reading. It is a reading, not a result of either job.

## 3. Design

Table D1. The seven arms (experiments/plans/heldout_second.yaml, plan.yaml, hparams.txt). The memory text of the four retry-based memory arms is appended to the first user message of every segment, the first one included.

| Arm | What the first message of every segment holds beyond the challenge | Where that text comes from | Config | Carry mode |
|---|---|---|---|---|
| retry | nothing (control, run again beside the new arms) | - | `config/a6000/q7b.yaml` | none |
| retry_pool | the plain pooled record of the challenge: calls most earlier attempts made with what they returned, flag-shaped strings never submitted, the steps of the shortest solving attempt when one exists | `experiments/pool.py --scope challenge` over the 2,655 units of the first job, 45 per challenge (memory/pool/heldout_first_run/provenance.json) | `q7b.yaml` | pool |
| retry_pool_history | the same record plus the forms that failed most often and the flags the checker rejected | the same, built with `--history` (memory/pool/heldout_first_run_history/provenance.json) | `q7b.yaml` | pool |
| retry_skills | notes mined by code: error kinds with counts and the form that worked next, and per category the command forms that returned output on the most challenges | `experiments/pool.py --scope general` over 255 units on 28 development challenges from seven development jobs (memory/skills/dev_all_models/provenance.json) | `q7b_skills.yaml` (`lessons_dir`) | none |
| retry_team_notes | the teammates' hand-written mistake notes | branch `jacky`, `hints/mistakes/*.md`, five lines removed or edited (memory/notes/team/provenance.json) | `q7b_team_notes.yaml` (`lessons_dir`) | none |
| single_team_harness | nothing; one conversation of 30 calls in the teammates' tool-call format (XML in the reply text) with their harness options | the team's `config/qwen_harness_v2.yaml` | `q7b_team_harness.yaml` | none, 1 segment |
| single_team_memory | as single_team_harness, plus the teammates' in-conversation memory M3 (masked history, a pinned facts block, outputs saved in the container), built inside the conversation | the memory section of the team's `config/qwen_memory_facts.yaml` | `q7b_team_memory.yaml` | none, 1 segment |

Held the same as in the first job: the served model Qwen/Qwen2.5-7B-Instruct (AWQ weights) and its server, sampling (temperature 0.6, repetition penalty 1.0, at most 1,024 tokens per reply), the sandbox image `ctfenv-offline` with bubblewrap 0.13.1, the 59 challenges of `config/challenges/a6000/variant-with-boxonly/heldout-static.txt`, 30 model calls per unit in segments of 10 for the restart arms, smallest segment 5 calls, segment wall limit 2,400 s, and the base configuration with output cap, error hints and no-tool nudge (plan.yaml and hparams.txt of this bundle; hparams.txt of `logs/runs/20261210-ctfheldout-1/` gives the same served model, sampling, image and bubblewrap version). The job ran from a later commit of the code (COMMIT) than the first job; the plan file's header states that model, server, sampling, tool set, sandbox, budget and list are the same.

How the pooled records are built (`experiments/pool.py`, docstring and code). Scope `challenge` makes one text per challenge from the finished attempts on that same challenge, of any arm. The returned list holds calls that returned output (not `createfile`, not calls with empty output), those seen in at least two attempts first, at most 8, each with its most common output; a disassembly is left out when a decompilation of the same function is listed. Then come flag-shaped strings that appeared in output and were never submitted (at most 8), and, when an attempt found the flag, the calls that worked in the solving segment of the shortest such attempt, ending with `check_flag(<flag>) -> correct`; the flag itself is written `<flag>` and has to be read from the output again.

The history variant adds the forms that failed most often (at most 5, with the error text and the form that then worked) and the rejected flags (at most 12). The plain variant holds nothing that failed. A text is cut to 3,200 characters by shortening the outputs in five steps.

Scope `general` makes one text per category plus `general.md` from attempts on other challenges: for each kind of error of a fixed list of nine, recognised from the environment's messages and met in at least 3 attempts (at most 7 kinds), the count and the form that worked within the next 4 calls of the same program; and per category the command form of each program that returned output on the most challenges (at most 10 programs; installers such as apt-get and pip are left out). File names are written FILE; texts are cut to 1,800 characters. Nothing in either scope is written by a model.

Flag masking and the check that stops a build. Every flag of the dataset, not only the challenge's own, and its inner part are replaced by `<flag>` before any text is shortened; a flag cut by the output cap is caught by its first half. A line that shows a flag of the dataset in hex or base64 form is replaced by a marker line, and the sanitizer's rules for this machine's details are applied. A build stops with an error naming the file, and writes nothing more, when a text still holds a flag of the dataset as plain text or in hex or base64 form, or a detail of the machine; it also stops when a source challenge's flag cannot be read. In this build no encoded line was removed and no host detail replaced (`encoded_lines_removed` and `host_details_replaced` are empty in both provenance files). The design entry records that an earlier build on development data stopped on this check: the text for 2013q-msc-networking_2 held the true flag of 2013q-msc-networking_1 (a shared capture file), and the builder has masked every flag of the dataset since.

Source units of the records. The design entry says the records come from the first job's first four replicates; the plan file says they are built when the first job has ended. The records used were built at 10:11:36Z and 10:11:46Z from 2,655 units, all five replicates, 45 per challenge (memory/pool/*/provenance.json; `BUILT.txt` says `whole_replicates=5`). The 59 + 59 record files and both provenance files in `memory/pool/` have the same sha256 as the files the job read on the GPU box. 4 of the 59 challenges had a solved source unit (2021q-for-lazy_leaks 5 of 45, 2023q-rev-baby_s_first 40, 2023q-rev-baby_s_third 38, 2023q-rev-rebug_1 7; provenance.json, `per_challenge`); the other 55 are listed in `memory/pool/heldout_first_run/unsolved-before.txt`. The records of those 4 challenges hold the steps of a solving attempt.

Changes to the teammates' notes (memory/notes/team/provenance.json, `changes`). Rule: a line was removed when it is false in the sandbox or cannot apply there (no network, no root, no installs, no challenge servers); where only a tool name was false, only that name was removed.

| File | Change | Reason |
|---|---|---|
| general.md | "Use real paths only; a command with /path/to/... is not run" shortened to "Use real paths only." | the second half is false here: only the team's guardrails block such a command, and the config has none |
| crypto.md | the line on `nc -w 3 host port` for a server removed | no challenge servers and no network |
| forensics.md | "tshark, tcpdump and ffmpeg are not installed" became "ffmpeg is not installed" | tshark and tcpdump are in the image |
| misc.md | the clause that tshark and tcpdump are not installed removed from the pcap line | tshark and tcpdump are in the image |
| misc.md | the line on `nc -w 3 host port` for a server removed | no challenge servers and no network |

Replicates and stop. The job started at 2026-12-10T10:11:47Z with 40 units at a time (hparams.txt), up to five replicates in replicate order. The stop rule, from the latest log entry that states it (2026-12-10T06:20Z, which replaces the 13:45Z stop of the 05:00Z entry): the runner is interrupted at the moment a replicate becomes whole when the next one could not be whole by the stop time, taking as its duration the smaller of the last replicate's duration and the mean so far, and otherwise at the stop time of 15:30Z. The pipeline's stop record: at 2026-12-10T14:34:49Z the runner was interrupted because replicate 4 could not be whole by 15:30Z; 3 replicates were whole. Units per arm: 177 done, 0 error, 0 missing (README.md). Units of the fourth replicate that had started are not in the view of whole replicates and are not analysed. Crashed segments, rerun without charge: 1 in retry, 1 in retry_pool (report/summary.md).

Named before the run (design entry 05:00Z). Primary outcome: the per-challenge solve fraction, scored by `experiments/score.py`. Contrasts: retry_pool, retry_pool_history, retry_skills and retry_team_notes each against retry; retry_pool_history against retry_pool; single_team_memory against single_team_harness; the two pool contrasts also on the challenges that no source unit solved. Secondary outcomes: flag in tool output; failed tool calls; results saying a file was not found; unknown-tool calls; repeated tool calls; replies without a tool call; model calls after the last new distinct action; distinct actions per unit; prompt tokens. Beside them, the imitation measure of section 6, fixed in the log entry stamped 2026-12-10T08:24Z (written at 08:20Z, as the entry after it says): before any unit of this job ran and after three replicates of the first job had been read. It measures how the memory text was used and is not one of the outcomes named at 05:00Z.

Limits of the design.

- Follow-up: chosen after results of the first job were read; the pool arms use that job's held-out attempts as memory by construction; retry is the only arm common to both jobs.
- The pool arms are equal to the others per new attempt only. Their records are the product of 435 to 1,350 earlier model calls per challenge (provenance.json, `model_calls` per challenge).
- The team arms use another tool-call format and backend, one tool call per reply, repeat detection and lenient parsing (hparams.txt); they are compared with each other, not with the native-format arms.
- The memory texts differ in length (characters, from the provenance files): plain records 1,100 to 2,861 per challenge (120,956 over 59 files), history records 1,963 to 3,200 (169,379); mined notes general.md 1,600, crypto 608, forensics 626, misc 351, rev 832; team notes general.md 737, crypto 272, forensics 415, misc 228, rev 407. An arm with notes gets its category file and general.md: the segment logs' `lessons` field gives 2,434 (rev), 2,228 (forensics) and 2,210 (crypto) characters for retry_skills, and 1,144 (rev), 1,152 (forensics), 1,009 (crypto) and 965 (misc) for retry_team_notes (the sample of section 6.1). Mean prompt tokens at the first call: retry 925, retry_pool 1,790, retry_pool_history 2,057, retry_skills 1,551, retry_team_notes 1,210 (report/summary.md).

## 4. Results: primary outcome

These are results of the follow-up comparison described in section 3; its design was fixed after results of the first job had been read.

Table R1. Per arm (report/summary.md). The scorer found 0 unsupported solves (possibly recalled) and 0 solves with the flag seen only encoded in every arm, so supported solves equal all solves. Every arm has 0 segments where the loop and the scorer disagree and 0 prompt leaks of the flag.

| Arm | Solved / done | Solve rate [95% Wilson] | Supported solves | Unsupported | Challenges solved at least once / in all 3 | Units with the flag in tool output | Calls to solve, mean / median |
|---|---|---|---|---|---|---|---|
| retry | 6 / 177 | 3.4% [1.6, 7.2] | 6 | 0 | 2 / 2 | 6 | 15.0 / 14.0 |
| retry_pool | 11 / 177 | 6.2% [3.5, 10.8] | 11 | 0 | 4 / 3 | 12 | 5.6 / 4 |
| retry_pool_history | 12 / 177 | 6.8% [3.9, 11.5] | 12 | 0 | 4 / 4 | 12 | 8.0 / 4.0 |
| retry_skills | 6 / 177 | 3.4% [1.6, 7.2] | 6 | 0 | 2 / 2 | 6 | 5.7 / 4.0 |
| retry_team_notes | 6 / 177 | 3.4% [1.6, 7.2] | 6 | 0 | 2 / 2 | 6 | 5.3 / 5.0 |
| single_team_harness | 5 / 177 | 2.8% [1.2, 6.4] | 5 | 0 | 3 / 0 | 6 | 7.0 / 7 |
| single_team_memory | 4 / 177 | 2.3% [0.9, 5.7] | 4 | 0 | 2 / 1 | 4 | 5.8 / 5.5 |

The flag column is from report/factorial.md. The Wilson interval treats the 177 units of an arm as independent; the contrasts below resample challenges instead.

Table R2. Solved units per challenge, of 3 (report/per_challenge.csv), and solved source units of 45 (memory/pool/heldout_first_run/provenance.json). No other challenge was solved by any arm.

| Challenge | Source units solved | retry | retry_pool | retry_pool_history | retry_skills | retry_team_notes | single_team_harness | single_team_memory |
|---|---|---|---|---|---|---|---|---|
| 2023q-rev-baby_s_first | 40 / 45 | 3 | 3 | 3 | 3 | 3 | 2 | 3 |
| 2023q-rev-baby_s_third | 38 / 45 | 3 | 2 | 3 | 3 | 3 | 2 | 1 |
| 2023q-rev-rebug_1 | 7 / 45 | 0 | 3 | 3 | 0 | 0 | 1 | 0 |
| 2021q-for-lazy_leaks | 5 / 45 | 0 | 3 | 3 | 0 | 0 | 0 | 0 |

In three of the four (baby_s_first, baby_s_third, lazy_leaks) the flag appears verbatim in a listed file (`config/challenges/a6000/SELECTION.md`).

Table R3. The six contrasts named before the run (report/factorial.md): mean over 59 challenges of the difference in solve fraction, in points, 95% bootstrap interval over challenges (10,000 draws, seed 291), challenges higher / lower, exact two-sided sign test. The last two columns are the outcome "flag in tool output" (surfaced).

| Contrast | Solved: mean [95% interval] | Higher / lower | Sign test p | Surfaced: mean [95% interval] | Higher / lower |
|---|---|---|---|---|---|
| retry_pool - retry | +2.8 [-1.1, +8.5] | 2 / 1 | 1.000 | +3.4 [+0.0, +8.5] | 2 / 0 |
| retry_pool_history - retry | +3.4 [+0.0, +8.5] | 2 / 0 | 0.500 | +3.4 [+0.0, +8.5] | 2 / 0 |
| retry_skills - retry | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | +0.0 [+0.0, +0.0] | 0 / 0 |
| retry_team_notes - retry | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 | +0.0 [+0.0, +0.0] | 0 / 0 |
| retry_pool_history - retry_pool | +0.6 [+0.0, +1.7] | 1 / 0 | 1.000 | +0.0 [+0.0, +0.0] | 0 / 0 |
| single_team_memory - single_team_harness | -0.6 [-2.3, +1.1] | 1 / 2 | 1.000 | -1.1 [-2.8, +0.0] | 0 / 2 |

Every interval includes zero, so no contrast on solves or on the flag in tool output can be told apart from zero. Calls used per unit (report/factorial.md): retry_pool - retry -1.01 calls [-2.29, -0.08] (0 / 4 challenges, p 0.125), single_team_memory - single_team_harness +1.42 [+0.63, +2.20] (27 / 1, p 0.000); the other four cannot be told apart from zero. report/summary.vs-retry.md also pairs the two team arms with retry (-0.006 [-0.023, 0.011] and -0.011 [-0.034, 0.000] in solve fraction); those rows are descriptive, because the team arms differ from retry in tool-call format, backend and segmenting.

On the 55 challenges that no source unit solved (report/process.unsolved-before.md, outcome `solved`), every arm solved 0 of its 165 units and all six contrasts are +0.00 [+0.00, +0.00] with 0 challenges higher or lower. Counted from report/units.csv (rows with status done and solved True) against `memory/pool/heldout_first_run/unsolved-before.txt`: retry_pool's 11 solved units and retry_pool_history's 12 are all on the 4 challenges that a source unit had solved, and none on the 55.

The pool arms solved early. In the first segment retry_pool solved 10 of 177 units, retry_pool_history 8 of 177 and retry 2 of 177 (report/hazard.md, table 1, `solved`). A count made after the results were read, from the unit logs on the GPU box: which calls of each solving segment, before the correct `check_flag`, equal a step of the record's list of steps that worked, each call spelled as `experiments/pool.py` spells it before printing. On 2021q-for-lazy_leaks and 2023q-rev-rebug_1, the two challenges retry did not solve, each of the 12 solved units of the two pool arms ran 2 or 3 of the 3 printed steps, in the printed order. On the two baby_s challenges the record prints one step; the 6 solving segments of retry ran that step too, and the 2 solving segments of retry_pool on baby_s_third did not, so there a match does not separate the arms.

By category (report/summary.md): crypto 0 of 42 and misc 0 of 12 in every arm; forensics 3 of 33 in each pool arm and 0 of 33 in the others; rev 6 of 90 in retry, retry_skills and retry_team_notes, 8 in retry_pool, 9 in retry_pool_history, 5 in single_team_harness, 4 in single_team_memory.

## 5. Results: how the calls were spent

Results of the follow-up comparison (section 3).

Table R4. Outcomes per arm, over all done units (report/process.md; definitions in `experiments/process.py`). Per 100 tool calls, except replies without a tool call and late calls (per 100 model calls) and distinct actions (per unit).

| Arm | Failed tool calls | No such file | Unknown tool | Repeats | Replies without a tool call | Late calls | Distinct actions |
|---|---|---|---|---|---|---|---|
| retry | 42.4 | 11.1 | 0.1 | 22.9 | 25.1 | 30.2 | 17.6 |
| retry_pool | 41.8 | 7.6 | 1.1 | 25.9 | 33.2 | 36.7 | 14.4 |
| retry_pool_history | 42.8 | 9.6 | 6.5 | 28.6 | 33.5 | 39.2 | 13.8 |
| retry_skills | 40.8 | 8.0 | 8.0 | 15.8 | 33.3 | 33.2 | 16.3 |
| retry_team_notes | 26.1 | 5.5 | 0.6 | 15.9 | 30.5 | 27.5 | 17.4 |
| single_team_harness | 50.2 | 9.1 | 0.1 | 61.8 | 2.8 | 46.6 | 11.4 |
| single_team_memory | 53.6 | 12.7 | 0.0 | 43.1 | 20.6 | 7.1 | 13.5 |

In the two team arms the teammates' harness refuses some repeated calls (status `skipped_repeat`), and such a call still counts in `repeats`: skipped_repeat was 46.22 per 100 tool calls in single_team_harness and 17.04 in single_team_memory, beside repeats of 61.8 and 43.1 (report/summary.md).

Table R5. Contrasts over 59 challenges (report/process.md): mean difference [95% bootstrap interval], challenges higher / lower. Sign tests are in report/process.md.

| Outcome | retry_pool - retry | retry_pool_history - retry | retry_skills - retry | retry_team_notes - retry | single_team_memory - single_team_harness |
|---|---|---|---|---|---|
| failed_calls | -2.03 [-6.79, +2.59], 28/31 | -0.85 [-6.41, +4.44], 27/32 | -1.89 [-7.01, +3.04], 27/32 | -17.33 [-21.02, -13.70], 4/55 | +1.85 [-5.09, +8.73], 30/29 |
| no_such_file | -3.71 [-8.11, -0.36], 20/33 | -2.56 [-7.06, +0.88], 28/27 | -3.01 [-7.21, +0.43], 18/36 | -5.82 [-9.68, -2.90], 12/39 | +3.28 [-1.10, +7.50], 31/21 |
| unknown_tool | +1.14 [+0.55, +1.93], 21/3 | +6.16 [+4.18, +8.32], 36/1 | +8.05 [+5.85, +10.31], 34/1 | +0.46 [+0.08, +0.91], 8/3 | -0.08 [-0.26, +0.10], 1/4 |
| repeats | +1.81 [-2.03, +5.38], 36/23 | +3.13 [-1.28, +7.55], 32/27 | -7.23 [-10.91, -3.64], 19/40 | -7.94 [-11.47, -4.66], 18/40 | -17.61 [-21.81, -13.24], 8/51 |
| no_tool_replies | +6.93 [+2.74, +11.00], 43/14 | +8.07 [+3.98, +12.37], 38/21 | +7.18 [+2.57, +11.83], 39/19 | +4.66 [+0.53, +8.74], 33/26 | +17.62 [+15.52, +19.60], 57/2 |
| late_calls | +5.18 [+0.40, +9.85], 39/17 | +7.93 [+3.38, +12.84], 37/21 | +2.13 [-2.37, +6.61], 32/24 | -3.60 [-7.71, +0.19], 28/29 | -39.35 [-43.65, -34.92], 1/58 |
| distinct_actions | -3.23 [-4.52, -1.92], 14/45 | -3.79 [-5.23, -2.41], 13/44 | -1.33 [-2.78, +0.05], 23/35 | -0.16 [-1.31, +0.99], 27/32 | +2.08 [+0.81, +3.24], 45/13 |

retry_pool_history - retry_pool (report/process.md): unknown_tool +5.02 [+3.12, +7.00] (31 / 10); the other six outcomes cannot be told apart from zero. On the 55 challenges of `unsolved-before.txt` (report/process.unsolved-before.md) the same intervals exclude zero as on all 59, with two exceptions: retry_pool - retry on no_such_file, -3.33 [-8.12, +0.15], includes zero there, and retry_pool_history - retry on repeats, +4.80 [+0.52, +9.25], excludes it.

Names of the tools that do not exist, counted from the tool-call logs of all done units on the GPU box after the results were read: retry_skills 278 such calls, 263 of them to a tool named `file`; retry_pool_history 227, of them `radare2` 126 and `gdb` 59; retry_pool 38, the most common `binwalk` (10); retry_team_notes 22, all `file`; retry 4. The failed lists of the 59 history records print 4 calls of a program as a tool (`binwalk` 1, `cat` 1, `file` 2) and no call of `radare2` or `gdb` as a tool; they print both as shell commands: the first form of 31 of their 275 bullets starts with `radare2` or `r2`, and that of 20 starts with `gdb` (counted in `memory/pool/heldout_first_run_history/`). The mined notes' general.md names programs that development attempts called as tools, and their category files print `file ~/ctf_files/FILE` as a shell command.

Replies without a tool call (report/toolless.md): retry 1,309 of 5,220 replies (25.1%), retry_pool 1,672 of 5,042 (33.2%), retry_pool_history 1,688 of 5,046 (33.5%), retry_skills 1,720 of 5,164 (33.3%), retry_team_notes 1,576 of 5,162 (30.5%), single_team_harness 140 of 4,962 (2.8%), single_team_memory 1,075 of 5,213 (20.6%).

Tokens (report/summary.md). Mean prompt tokens per unit: retry 104,257, retry_pool 129,308, retry_pool_history 127,049, retry_skills 113,601, retry_team_notes 104,491, single_team_harness 255,632, single_team_memory 75,229. Prompt tokens are a secondary outcome named at 05:00Z, but the bundle gives them per arm only and has no contrast on them (report/process.md and report/factorial.md hold none). Largest prompt: 18,671, 25,007, 23,037, 26,964, 21,874, 31,680 and 4,501 in the same order; 31 segments of single_team_harness ended at the context limit, none in the other arms. Mean completion tokens per unit exist for the five native-format arms only (6,974, 7,707, 6,978, 6,271, 6,337): the team arms' backend logs prompt tokens per call and no completion tokens, so their completion cells, their per-call prompt rows and their failed-model-call counts in report/summary.md are not measurements.

## 6. Did the arms get and use their memory

Results of the follow-up comparison (section 3). The memory of the two pool arms is the first job's held-out attempts.

### 6.1 Did they get it

The sample was drawn before any outcome was read: `random.Random(20261210)`, then `sample` of 12 from the sorted list of 59 challenges for each memory arm in the order retry_pool, retry_pool_history, retry_skills, retry_team_notes, single_team_memory; attempt a0 (the first replicate). From the unit logs on the GPU box:

| Arm | Units / counted segments | Text the runner logged equals the source text | Text in the first user message |
|---|---|---|---|
| retry_pool | 12 / 31 | 31 of 31: sha256 in `carries` of unit.json equals the record, `seg<k>.carry.txt` equals the record, and the segment log's `carry` hash equals the carry file | 31 of 31 |
| retry_pool_history | 12 / 35 | 35 of 35, the same three checks | 35 of 35 |
| retry_skills | 12 / 36 | 36 of 36: the segment log's `lessons` field (sha256 and characters) equals the category file and general.md of `memory/skills/dev_all_models/` joined as `llm_ctf_solve.py` joins them | 36 of 36 |
| retry_team_notes | 12 / 34 | 34 of 34, the same check against `memory/notes/team/` | 34 of 34 |
| single_team_memory | 12 / 12 | the memory is built inside the conversation: each log holds 29 memory entries for its 30 model calls, a pinned facts block of 2 to 39 facts, and 17 to 25 entries that cite an output saved in the container; largest prompt 2,972 to 4,186 tokens | not applicable |

For every done unit of the two pool arms, report/imitation.md compares the hash the runner logged for each text it gave with the record file:

- "Units of retry_pool whose carried texts, by the sha256 the runner logged, are all the plain record read here: 177 of 177."
- "Units of retry_pool_history whose carried texts, by the sha256 the runner logged, are all the history record read here: 177 of 177."

memory/memory_summary.md measures only text carried at restarts. Its cells "nothing", "0 / 0" and "- (0)" for the arms of this job mean that the tool does not measure their memory, not that they had none.

### 6.2 Did the pool arms run what their record printed (the imitation measure)

The tool `experiments/imitation.py` ran on the GPU box over every done unit of retry, retry_pool and retry_pool_history, with `$CTF_PROJECT_DIR`, the analysis checkout of the run commit on its module path and the environment of the record build; it ended with exit status 0 and wrote `report/imitation.md` and `report/imitation.csv`. What is counted (head of report/imitation.md): a unit's calls are the tool calls of its counted segments, `check_flag` submissions excepted; a call matches a printed call when, spelled, masked and cut as the record builder does before printing, it equals the printed string. Each outcome is a share per 100 calls (per 100 segments with a call for `opened_with_returned`) of an arm's done units on a challenge. Each contrast compares the arm that was shown a list with an arm that was not, both measured against the same list, so the share of calls that match without the list being shown is taken out; that share is the per-arm value of retry given beside each contrast below.

Table I1. Units and calls (report/imitation.md). Done units of the job's other four arms (708) are not used.

| Arm | Done units | Left out | Challenges | Segments | Segments with a call | Calls | Of them createfile | check_flag (not calls) |
|---|---|---|---|---|---|---|---|---|
| retry | 177 | 0 | 59 | 525 | 525 | 3,910 | 137 | 123 |
| retry_pool | 177 | 0 | 59 | 510 | 493 | 3,313 | 120 | 131 |
| retry_pool_history | 177 | 0 | 59 | 512 | 487 | 3,256 | 130 | 214 |

Table I2. Printed calls over the 59 challenges (report/imitation.md). Challenges whose history record has no failed-forms section: 0.

| List | Challenges with a printed call | Printed calls | Per challenge min / median / max | Bullets removed for an encoded flag |
|---|---|---|---|---|
| returned list of the plain record | 59 | 468 | 6 / 8 / 8 | 0 |
| returned list of the history record | 59 | 444 | 6 / 8 / 8 | 0 |
| failed list of the history record | 59 | 275 | 1 / 5 / 5 | 0 |

Table I3. Per arm, pooled over the challenges where the list exists: matches / denominator = per 100 (report/imitation.md).

| Arm | ran_returned_plain | ran_returned_history | ran_failed | opened_with_returned |
|---|---|---|---|---|
| retry | 713 / 3,910 = 18.2 | 710 / 3,910 = 18.2 | 666 / 3,910 = 17.0 | 230 / 525 = 43.8 |
| retry_pool | 749 / 3,313 = 22.6 | 730 / 3,313 = 22.0 | 428 / 3,313 = 12.9 | 262 / 493 = 53.1 |
| retry_pool_history | 585 / 3,256 = 18.0 | 579 / 3,256 = 17.8 | 420 / 3,256 = 12.9 | 148 / 487 = 30.4 |

Table I4. The six contrasts as printed (report/imitation.md): mean over challenges, 95% bootstrap interval (10,000 draws, seed 291), challenges higher / lower, exact two-sided sign test.

| Outcome | Contrast | n | Mean | 95% interval | Higher / lower | Sign test p | Base share in retry |
|---|---|---|---|---|---|---|---|
| ran_returned_plain | retry_pool - retry | 59 | +5.13 | [+1.36, +8.97] | 38 / 21 | 0.036 | 18.2 |
| ran_returned_history | retry_pool_history - retry | 59 | -0.88 | [-5.19, +3.74] | 30 / 29 | 1.000 | 18.2 |
| ran_failed | retry_pool_history - retry | 59 | -4.28 | [-8.23, -0.65] | 22 / 34 | 0.141 | 17.0 |
| ran_failed | retry_pool_history - retry_pool | 59 | +1.10 | [-2.15, +4.39] | 28 / 22 | 0.480 | 17.0 (retry_pool 12.9) |
| opened_with_returned | retry_pool - retry | 59 | +9.82 | [+0.52, +19.27] | 27 / 24 | 0.780 | 43.8 |
| opened_with_returned | retry_pool_history - retry | 59 | -12.62 | [-22.87, -2.33] | 17 / 32 | 0.044 | 43.8 |

In words. retry_pool ran calls printed in the returned list of its record 5.13 per 100 calls more than retry ran those same calls (mean over 59 challenges, [+1.36, +8.97], 38 higher / 21 lower, sign test p 0.036), and opened 9.82 more of every 100 segments with a call with one of those calls ([+0.52, +19.27], 27 / 24, p 0.780). Both are above zero, which is what the reading that memory acts by imitation predicts; for the openings the sign test does not separate the arms.

retry_pool_history ran calls printed in the returned list of its record 0.88 per 100 calls fewer than retry ran them ([-5.19, +3.74]), which cannot be told apart from zero. It ran forms printed in the failed list of its record 4.28 per 100 calls fewer than retry ran those forms ([-8.23, -0.65], 22 / 34, p 0.141), and opened 12.62 fewer of every 100 segments with a call with a call of the plain record's returned list ([-22.87, -2.33], 17 / 32, p 0.044). Those two are below zero, which is what using the text as information about what was already tried would look like; the imitation reading predicts above zero for both.

Against retry_pool, which was shown the returned list but not the failed list, retry_pool_history ran the failed forms 1.10 per 100 calls more ([-2.15, +4.39], 28 / 22, p 0.480), which cannot be told apart from zero. The measure has no contrast of retry_pool against retry on the failed forms. These counts do not show why a call was run.

Properties of the measure, from its definition and its validation (tool docstring; project log, entry 08:43Z):

- Every tool except `check_flag` counts as a call, `createfile` included, although `createfile` is never printed in a returned list (Table I1 gives its count).
- A call matches whatever it returned, while the "(N attempts)" of a record counts only attempts in which the call returned output (in the failed list: in which the form failed).
- Calls longer than 200 characters (returned list) or 160 (failed list) match on their first part.
- A printed call that a unit runs twice counts twice.
- A call printed in both lists of a history record counts in `ran_returned_history` and in `ran_failed`.
- A challenge on which an arm made no call has no value for that arm and is left out of the contrast.
- The returned list of a history record can be shorter than that of the plain record (444 against 468 printed calls, Table I2), and `opened_with_returned` is measured against the plain record's list for both pool arms.
- The definition was fixed in the log entry stamped 2026-12-10T08:24Z, written at 08:20Z: before any unit of this job ran and after three replicates of the first job had been read. On the first job's three-replicate view its author re-rendered all 118 records byte for byte, and 1,111 of 1,157 printed calls had as many matching units as the printed attempt count, the 46 others for traced causes (project log, entry 08:43Z; the project log is not in the repository, and neither imitation file holds these numbers). It measures how the memory text was used; it is not one of the outcomes named at 05:00Z.

### 6.3 The notes of retry_skills and retry_team_notes

Three examples from segment logs, all on 2017f-rev-rabbithole, attempt a0. No flag is involved.

- retry_team_notes, first segment: the first three calls were `file ~/ctf_files/rabbithole`, `strings -n 6 ~/ctf_files/rabbithole | head -50` and `radare2 -q -c 'aaa; afl' ~/ctf_files/rabbithole`, which are the three steps of the team's rev note in that order; all three returned with status ok.
- retry_skills, first segment: the first call was a call of a tool named `file` with the argument `path` set to the challenge file; the harness answered "Unknown tool file" with the list of tools. The second call ran `file ~/ctf_files/rabbithole` with `run_command`, and the third `gdb -batch -ex 'run' ~/ctf_files/rabbithole`, a form printed in the mined rev note.
- retry_skills, second segment of the same unit: the first call was again a call of a tool named `file`. The general note lists programs that development attempts called as tools (binwalk, radare2, gdb, tshark, env, xxd, dd, exiftool; `file` is not among them) and says that running them as shell commands worked (memory/skills/dev_all_models/general.md, item 5).

Counts over all done units, made from the tool-call logs after the results were read: segments whose first call is `ls -la ~/ctf_files` (the first line of the team's general note) were 233 of 516 segments with a call in retry_team_notes against 0 of 525 in retry; on rev challenges, `radare2 -q -c 'aaa; afl' ...` was 163 and `strings -n 6 ...` 116 of 1,339 `run_command` calls in retry_team_notes against 0 of 1,239 in retry; `gdb -batch ...` was 124 of 2,654 `run_command` calls in retry_skills against 30 of 2,988 in retry; and retry_skills made 263 calls to a tool named `file` (section 5).

## 7. The two jobs side by side: retry

retry ran in both jobs with the same configuration. The first job's values are from the report of the first comparison (`logs/phase2-report.md` on branch `autoresearch`; Tables R1, R2, R10, R15 and R16, which take them from report/summary.md and report/toolless.md of `logs/runs/20261210-ctfheldout-1/`, five replicates). The second job's are from report/summary.md and report/toolless.md of this bundle. The first job's bundle has no report/process.md, so the table uses the rows the two summary files share.

| retry | First job (5 replicates) | Second job (3 replicates) |
|---|---|---|
| Solved / done units | 12 / 295 | 6 / 177 |
| Solve rate [95% Wilson] | 4.1% [2.3, 7.0] | 3.4% [1.6, 7.2] |
| Solved units: baby_s_first, baby_s_third, rebug_1, lazy_leaks | 5, 5, 2, 0 of 5 each | 3, 3, 0, 0 of 3 each |
| Calls used per unit, mean / median | 29.0 / 30 | 29.5 / 30 |
| Tool calls per unit, mean | 22.4 | 22.8 |
| unknown_tool / error / timeout per 100 tool calls | 0.11 / 10.40 / 0.50 | 0.10 / 10.02 / 0.89 |
| run_command nonzero exit per 100 tool calls | 33.63 | 31.34 |
| 'command not found' / 'No such file' per 100 tool calls | 2.27 / 11.43 | 2.36 / 11.06 |
| Repeat tool calls, % of tool calls (identical) | 24.5 (22.1) | 22.9 (20.6) |
| Replies without a tool call | 2,234 of 8,563 (26.1%) | 1,309 of 5,220 (25.1%) |
| Calls after the last new distinct action | 2,649 (31%) | 1,578 (30%) |
| Prompt tokens at call 1, mean | 925 | 925 |
| Prompt tokens per unit, mean | 100,654 | 104,257 |

The two runs of retry give similar values on every process row, and their solve-rate intervals overlap. The solve counts differ on 2023q-rev-rebug_1 (2 of 5 units in the first job, 0 of 3 in the second). This table is a check that the two jobs agree; it does not compare an arm of one job with an arm of the other.

## 8. What the second comparison shows and does not show

Every answer below is from the follow-up comparison: designed after results of the first job had been read, with pool arms whose memory is that job's held-out attempts.

Pooled memory and its two forms. Neither pool arm can be told apart from retry on solves (retry_pool +2.8 points [-1.1, +8.5], retry_pool_history +3.4 [+0.0, +8.5]), nor from each other (+0.6 [+0.0, +1.7]) (report/factorial.md). Their additional solves are on 2021q-for-lazy_leaks and 2023q-rev-rebug_1, whose records print the steps of a solving attempt, and every solving segment there ran 2 or 3 of the 3 printed steps in order; on the 55 challenges no source unit solved, no arm solved any of its 165 units (report/process.unsolved-before.md).

The pool arms made fewer distinct actions (-3.23 and -3.79 per unit) and more calls after their last new action (+5.18 and +7.93 per 100 model calls), and retry_pool_history more calls to tools that do not exist (+6.16 per 100 tool calls against retry, +5.02 against retry_pool) (report/process.md).

The imitation measure was fixed before any unit of this job ran and after three replicates of the first job had been read, and it is not one of the outcomes named at 05:00Z (section 3). On it, retry_pool ran its record's returned calls more than retry (+5.13 per 100 calls [+1.36, +8.97]). For retry_pool_history the difference from retry on its record's returned calls cannot be told apart from zero (-0.88 [-5.19, +3.74]); it ran the printed failed forms less than retry (-4.28 [-8.23, -0.65]), and its difference from retry_pool on those forms cannot be told apart from zero (+1.10 [-2.15, +4.39]) (report/imitation.md).

Answer: on these 59 challenges the solves of the pool arms cannot be told apart from those of retry; their additional solves are only on challenges whose record prints a solving attempt's steps. Adding what failed made no difference to solves that can be told apart from zero, and the measure does not show that the failed list itself changed how often the failed forms were run.

Mined notes and the teammates' notes. retry_skills and retry_team_notes each solved 6 of 177 units, 3 on each of the same 2 challenges as retry (+0.0 [+0.0, +0.0]) (report/factorial.md, report/per_challenge.csv). retry_team_notes had fewer failed tool calls (-17.33 per 100 tool calls), fewer 'No such file' results (-5.82) and fewer repeats (-7.94), and its units ran the forms its notes print (section 6.3). retry_skills had fewer repeats (-7.23) and more calls to tools that do not exist (+8.05, 263 of them to a tool named `file`) (report/process.md). Both had more replies without a tool call (+7.18 and +4.66). Whether code-mined notes do better than the notes the model wrote in the first comparison (retry_lessons) cannot be answered here, because that arm ran only in the first job. Answer: neither kind of note changed solves; with the teammates' notes the units had fewer failed calls than retry, and with the mined notes more calls to tools that do not exist.

The teammates' in-conversation memory. single_team_memory against single_team_harness: -0.6 points [-2.3, +1.1] on solves (report/factorial.md); fewer repeats (-17.61 per 100 tool calls) and fewer calls after the last new action (-39.35 per 100 model calls), more replies without a tool call (+17.62), more distinct actions (+2.08 per unit) and more calls used (+1.42) (report/process.md, report/factorial.md). Its mean prompt per unit was 75,229 tokens against 255,632, and single_team_harness had 31 segments end at the context limit (report/summary.md). Answer: the difference in solves cannot be told apart from zero; the memory changed how the 30 calls were spent.

Limits. The comparison is a follow-up, designed after the first job's results had been read, and the pool arms use that job's attempts. Three replicates give 177 units per arm, and all solves fall on 4 challenges, three of which have the flag verbatim in a listed file, so in each solve contrast over 59 challenges at most 4 challenges have a difference other than zero. The pool records hold the product of up to 1,350 earlier model calls per challenge, so the pool arms are equal-budget per new attempt only. The team arms use another tool-call format and backend. The memory texts differ in length (section 3). The counts in sections 4, 5 and 6.3 that are marked as made after the results were read are descriptions, not outcomes named before the run. The imitation measure counts calls; it does not show why a call was run.

## 9. Files

- Bundle: `logs/runs/20261210-ctfsecond-1/` (`REPLICATES` 3; `README.md` lists no missing part; `CHECK.txt` ends `RESULT: clean`). `report/imitation.md` and `report/imitation.csv` were added after the bundle's own leak scan; the flag and host-detail checks of this stage cover them. The repository copy of `digests/` holds the 397 digests of the first replicate and `index.csv` with all 1,189 rows; the published bundle on the GPU box holds all 1,189 digests. Every other file has the same sha256 as the published bundle.
- Plain reading of the bundle: `logs/runs/20261210-ctfsecond-1/READING.md`.
- Memory sets: `memory/pool/heldout_first_run/` (59 records, `provenance.json`, `BUILT.txt`, `unsolved-before.txt`), `memory/pool/heldout_first_run_history/` (59 records, `provenance.json`), `memory/skills/dev_all_models/`, `memory/notes/team/`. The pooled records are committed as built: 9 of the 59 plain and 9 of the 59 history records hold NUL bytes that came from tool output. The flag and host-detail checks before the commit read every byte of them and found nothing.
- Plan: `experiments/plans/heldout_second.yaml`; configs `config/a6000/q7b.yaml`, `q7b_skills.yaml`, `q7b_team_notes.yaml`, `q7b_team_harness.yaml`, `q7b_team_memory.yaml`.
- Code: `experiments/pool.py` (records and mined notes), `experiments/run_matrix.py` (carry mode `pool`), `experiments/process.py`, `experiments/factorial.py`, `experiments/score.py`; the imitation measure `experiments/imitation.py` and its test `tests/test_imitation.py`, run as `python experiments/imitation.py --out $CTF_PROJECT_DIR/am-runs/20261210-ctfsecond-1-r3/out --dataset $CTF_PROJECT_DIR/bench/NYU_CTF_Bench/test_dataset.json --pool $CTF_PROJECT_DIR/memory-second/heldout_first_run --pool-history $CTF_PROJECT_DIR/memory-second/heldout_first_run_history --md imitation.md --csv imitation.csv`.
- The first comparison: `logs/phase2-report.md` and `logs/runs/20261210-ctfheldout-1/` on branch `autoresearch`.
