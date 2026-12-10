# Experiments on the branch autoresearch

This branch adds to the team's CTF agent a rootless sandbox, an exact budget of model calls, a runner, an independent scorer and several memory mechanisms. It asks one question: for the team's model, Qwen2.5-7B-Instruct (AWQ), at 30 model calls per attempt on file-only NYU CTF Bench challenges, what does memory do?
Three kinds were compared with a single long conversation (the simple agent) and with fixed retries that carry nothing: memory carried across restarts inside one attempt (a record built by code, the model's own note, or both), memory taken from other challenges (lessons or a worked example), and, in a follow-up, memory pooled from earlier attempts at the same challenge.
Answer from the first held-out comparison (59 challenges, 9 arms, 5 replicates, 2,655 attempts): each arm solved 7 to 15 of its 295 attempts, all solves were on 4 challenges, and no contrast on solves or on the flag appearing in tool output can be told apart from zero.
Memory did change how the calls were spent, in contrasts computed after the run. Every arm that adds text to a restarted segment, carried or fixed, re-ran earlier commands more than cold retries (+7.9 to +16.7 points of the commands of later segments). The four arms that carry a record or a note gave 3.7 to 6.4 points more replies without a tool call than cold retries, and the single conversation gave 21.2 points more [+17.8, +24.7]. On model calls used, nine differences exclude zero, each below one call of 30.
In the follow-up (7 arms, 3 replicates, 1,239 attempts), memory pooled from earlier attempts at the same challenge did not change solves by an amount that can be told apart from zero either. Its additional solves were on two challenges whose pooled text printed the steps of an earlier solving attempt, and on the 55 challenges that no earlier attempt had solved no arm solved anything. An arm shown the calls that earlier attempts had made ran those calls more often than cold retries (+5.1 per 100 calls [+1.4, +9.0]); an arm also shown the forms that had failed did not.

## At a glance

An attempt is what the code calls a unit: one arm on one challenge with its whole budget. "7B" is Qwen2.5-7B-Instruct (AWQ). Jobs in time order; times are UTC on 2026-12-09 and 2026-12-10.

| Job | What it was for | Model | Challenges | Arms | Attempts per arm and challenge | Budget per attempt | Outcome | Status | Files |
|---|---|---|---|---|---|---|---|---|---|
| `20261209-ctfsmoke-1` | Check runner, scorer and report on real attempts | Qwen3.5-9B | pilot list (12) | `single`; `restart2` (segments of 12 calls, the code-built record carried at the restart) | 1 | 24 calls | Stopped at 10 of 24 attempts; `single` solved 2 of 8 | pipeline check, stopped | `logs/runs/20261209-ctfsmoke-1/` |
| `20261209-ctfdevpilot-1` | Model pilot | Qwen3.6-35B-A3B (FP8) | pilot list | `single` | - | - | Ended with its server (out of memory); 0 model calls | stopped, not a result | worklog section 3 |
| `20261209-ctfdevpilot-2` | Model pilot, reasoning on or off | Qwen3.6-35B-A3B (FP8) | pilot list | `single`, reasoning on / off | up to 2 | 30 calls | 3 of 11 attempts solved | pilot, stopped | worklog section 3 |
| `20261209-ctfdevpilot-3` | Model pilot | Qwen3-Coder-30B-A3B-Instruct (FP8) | pilot list | `single` | 2 | 30 calls | 6 of 24 attempts solved, on 3 challenges | pilot | `logs/runs/20261209-ctfdevpilot-3/` |
| `20261209-ctfdevmem-1` | First memory round | Qwen3-Coder-30B-A3B-Instruct (FP8) | 28 development | six (section 4.2) | 2 | 45 calls, segments of 15 | Stopped when the model was changed, after 5 of 336 attempts by the worklog; the `provenance.json` files of the memory sets count 6 finished | stopped, not a result | worklog section 5 |
| `20261209-ctfdevmem7b-1` | Memory round on the 7B | 7B, replies up to 2,048 tokens | 28 development | the same six | 2 | 45 calls, segments of 15 | Stopped at 12 of 336 attempts, none solved; reply cap set back to 1,024 | stopped, not a result | worklog section 7 |
| `20261210-ctfdevmem7b-2` | Memory comparison on development challenges | 7B | 28 development | the same six | 1 | 30 calls, segments of 10 | 4 of 168 solved; no contrast on solves can be told apart from zero | development | `logs/runs/20261210-ctfdevmem7b-2/` |
| `20261210-ctfdevnudge-1` | Check of the no-tool nudge; the team's XML format as reference | 7B | pilot list | `single` with nudge, `single_xml` | 1 | 30 calls | `single` 0 of 12, `single_xml` 1 of 12 | development | `logs/runs/20261210-ctfdevnudge-1/` |
| `20261210-ctfheldout-1` | First held-out comparison | 7B | 59 held-out | 9 (section 4.3) | 5 | 30 calls, segments of 10 | 90 of 2,655 solved, on 4 challenges; no contrast on solves can be told apart from zero | result | `logs/runs/20261210-ctfheldout-1/` |
| `20261210-ctfsecond-1` | Second held-out comparison (follow-up) | 7B | 59 held-out | 7 (section 4.4) | 3 (planned for 5; stopped at a replicate boundary) | 30 calls | 50 of 1,239 solved, on the same 4 challenges; no contrast on solves can be told apart from zero | follow-up result | `logs/runs/20261210-ctfsecond-1/` |

Sources: each bundle's `README.md` and `report/summary.md`; "worklog" is `logs/worklog-2026-12-09-autoresearch.md`. `20261209-ctfdevpilot-1`, `-2` and the two stopped memory rounds have no bundle; their numbers come from the worklog. Stopped runs are not results. Only the last two jobs use held-out challenges.

## Setup common to all experiments

This section describes the setup of `20261210-ctfdevmem7b-2` and of every later job. Earlier jobs differ: the smoke job ran 24 calls with a wall limit of 900 s per segment, `20261209-ctfdevpilot-3` had a wall limit of 1,500 s, the first two memory rounds ran 45 calls in segments of 15, and the pilots used other models with their own sampling and serving settings (section 4.1; `plan.yaml` of the two pilot bundles).
The course project has two phases, and the text below uses their names: Phase 1 measures a simple tool-using agent, and Phase 2 adds one mechanism and compares it with the simple agent and with fixed retries at an equal budget.

Model and serving (`experiments/serve_model.sh`; `logs/phase2-methods-draft.md` section 3.1). Weights `Qwen/Qwen2.5-7B-Instruct-AWQ`, served as `Qwen/Qwen2.5-7B-Instruct`, the weights of the team's earlier experiments; the project owner ruled that every experiment uses them.
vLLM 0.19.1 on one RTX A6000 (48 GB) on the GPU box: context 32,768 tokens, GPU memory fraction 0.90, at most 64 sequences, prefix caching on, tool calls parsed by the server (`hermes` parser). The pilots of section 4.1 used other models and settings.
Sampling (`config/a6000/q7b.yaml`): temperature 0.6, repetition penalty 1.0, replies of at most 1,024 tokens, no seed. An attempt therefore cannot be replayed; replicates measure the spread.

Sandbox (`llm_ctf/sandbox.py`, `sandbox/`). The account may not use Docker on the GPU box and no other container runtime was available, but unprivileged user namespaces work (worklog section 2). Commands therefore run in a rootless bubblewrap sandbox.
Its image is the repository's `Dockerfile` plus `sandbox/Dockerfile.offline`, built without Docker or root (6.2 GB; 11 of 11 checks in `sandbox/smoke_test.log`; deviations in `sandbox/BUILD-NOTES.md`).
Each segment gets a new sandbox: read-only root, new empty home and `/tmp`, only the files listed in `challenge.json` copied to `~/ctf_files`, no network, no root, nothing installable, one PID namespace per command, killed at exit or timeout (methods draft Table 1).
The sandbox starts no challenge services, so only file-only challenges are used. The Ghidra tools read only bytes the agent can read in its sandbox; before this branch they could analyse any file of the challenge directory, solutions included (methods draft section 6).

Tools (`llm_ctf/tools/tools.py`; methods draft Table 2): `run_command` (bash in the sandbox; timeout 10 s unless set, at most 300 s), `createfile`, `check_flag` (exact comparison; a correct flag ends the segment), `give_up`, and for crypto and rev `decompile_function` and `disassemble_function` (Ghidra 11.0.1). A reply may hold several tool calls.

Budget, attempt and segment (`experiments/run_matrix.py`; `docs/autoresearch-branch.md` sections 3 and 7; methods draft section 4.2).
- The budget unit is the model call, one request to the server. Tool calls, tokens and wall time are reported, not budgeted.
- An attempt is a sequence of segments that share 30 model calls. A segment is one solver process with a new sandbox and a new conversation: at most 10 calls in the restart arms, one segment of 30 in `single`. No segment below 5 calls is started.
- A segment ends at its call budget, on a correct flag, on `give_up`, when the prompt would exceed the context, or at the wall limit of 2,400 s.
- A note is written only before a following segment, not after the last one. It costs one model call charged to the attempt, or two when the first try exceeds the context and is repeated with shorter tool outputs (`experiments/facts.py`, `model_summary`).
- A segment ended by an exception or without a usable log is rerun and not charged; three such crashes make the attempt an error, excluded from rates and counted.
- The held-out plans run replicate by replicate (`order: by_attempt`), so a stopped job holds whole replicates; `experiments/replicates.sh` makes a view of the first N.

Base configuration of every held-out arm (`config/a6000/q7b.yaml`):

| Setting | What it does | Why it is there | Source |
|---|---|---|---|
| Output cap | A tool output above 2,000 estimated tokens is cut to head and tail; all outputs of one reply to 4,000 | In the smoke job one oversized output ended 3 of 8 `single` attempts after one or two calls | worklog section 3 |
| Error hints | A failed call's result says how to fix it, for example the function names after a decompile names a missing one | The team's guidance work (`llm_ctf/guidance.py`) | `q7b.yaml` comments |
| No-tool nudge | After a reply without a tool call, the next message says nothing was run and asks for a tool call, instead of "Please proceed" | On development challenges half of the simple agent's replies called no tool, in long runs | section 4.2 |
| Reply cap 1,024 tokens | The team's cap | At 2,048, 3.6% of replies ran to the cap and made up 35% of generated tokens | worklog section 7 |
| Control codes removed | Colours and cursor codes are stripped from command output | They cost tokens and carry nothing | methods draft section 3.3 |

Challenge lists (`config/challenges/a6000/SELECTION.md`; methods draft section 3.5). NYU CTF Bench at commit 4c5744f5, nyuctf 1.1.1. A challenge is file-only when it has no compose file and no server key, its listed files are present, and its description needs no remote service. No pwn or web challenge qualifies.

| List | File under `config/challenges/a6000/` | Challenges | crypto / forensics / misc / rev | Used for |
|---|---|---|---|---|
| Pilot list | `pilot-12.txt` | 12 development | 3 / 3 / 2 / 4 | model pilots, nudge check |
| Development list | `dev-static.txt` | 28 development | 7 / 10 / 2 / 9 | development rounds, source of the memory sets |
| Held-out list | `variant-with-boxonly/heldout-static.txt` | 59 test split | 14 / 11 / 4 / 30 | both held-out comparisons |

The held-out list is the 36 test challenges that are file-only by the strict rule plus 23 that name a host in `box` but start no service, each read by hand and judged static (methods draft section 3.5). Development challenges shaped the design and the memory sets and are never evidence.

Scoring (`experiments/score.py`; methods draft section 6).
- A segment is solved only when an assistant `check_flag` call in its log carries exactly the true flag, read from `challenge.json` in the benchmark checkout. An attempt is solved when any segment is. The agent loop's own `solved` field is only compared; a lenient match is reported and never counted.
- Flag seen in tool output (outcome `surfaced`): the true flag, or its inner part of at least 6 characters, appeared in some tool output of the attempt as plain text, hex or base64. A solved attempt always counts (`report/factorial.md`).
- A solve is supported when the flag appeared in earlier tool output or carried text before the first correct submission, and otherwise listed as unsupported (possibly recalled). Solves seen only in hex or base64 are counted separately. Prompt leaks and commands touching answer or host paths are listed under "Units to review".

Contrasts (`experiments/factorial.py`, `experiments/metrics.py`; methods draft sections 7.1 and 7.2). For each arm and challenge the outcome is the mean over that arm's finished attempts (for solves, the per-challenge solve fraction).
A contrast is the mean over challenges of the per-challenge difference, with a 95% percentile bootstrap interval resampling challenges (10,000 draws, seed 291) and an exact two-sided sign test on the challenges higher and lower (ties dropped).
The 2x2 of what a restart carries: record effect = (`memory_record` + `memory_both`)/2 - (`retry` + `memory_note`)/2; note effect = (`memory_note` + `memory_both`)/2 - (`retry` + `memory_record`)/2; interaction = (`memory_both` - `memory_record`) - (`memory_note` - `retry`).
Per-arm Wilson intervals treat the attempts of one challenge as independent, so the intervals over challenges are the ones to read. "Cannot be told apart from zero" means the 95% interval includes zero. When no challenge differs in one direction, the interval cannot pass zero on that side, and with few differing challenges it ends exactly at 0.0.
The reverse does not hold: an end printed as 0.00 can be a small value rounded, with challenges on both sides, so the counts of challenges higher and lower are given beside each interval.

## Experiments

### 4.0 Starting point

The branch starts from the teammates' branch `jacky`. Their runs under `logs/runs/2026110*` and `logs/runs/20261209-1*` and their `logs/worklog-2026-11-03.md` are not experiments of this branch.
As mapped at the start (worklog section 1): the 7B with tool calls written as XML had solved 0 of 57 development challenges on AWS in two paired runs and 1 of 20 held-out challenges (1 of 60 attempts); no arm used fixed retries, nothing was carried across attempts, and no comparison held the budget equal. Methods draft section 2 lists the losses measured there.

### 4.1 Pipeline check and pilots on other models

Purpose: check the runner, scorer and report on real attempts, and choose a model and its serving settings. Context only: at 23:50 on 2026-12-09 the project owner ruled that every experiment uses the team's 7B (worklog section 6), so nothing here is a result.

| Job | Model | Plan or config | Attempts done | Solved | Note | Source |
|---|---|---|---|---|---|---|
| `20261209-ctfsmoke-1` | Qwen3.5-9B | `experiments/plans/smoke.yaml`, `config/a6000/base.yaml` as it was at the job's commit cc1e365 (no output cap and no error hints then; the file has both now) | `single` 8 of 12, `restart2` 2 of 12 | `single` 2 of 8, 25.0% [7.1, 59.1]; `restart2` 0 of 2 | 5 `single` segments ended at the context limit | bundle `report/summary.md` |
| `20261209-ctfdevpilot-1` | Qwen3.6-35B-A3B (FP8) | - | 0 model calls | - | server out of memory with the first 16 requests | worklog section 3 |
| `20261209-ctfdevpilot-2` | Qwen3.6-35B-A3B (FP8) | `experiments/plans/dev_think_pilot.yaml` | 11 | 3 of 11 (reasoning on 2 of 5, off 1 of 6) | 240,000 to 270,000 prompt tokens per attempt | worklog section 3 |
| `20261209-ctfdevpilot-3` | Qwen3-Coder-30B-A3B-Instruct (FP8) | `config/a6000/coder.yaml` | 24 of 24 | 6 of 24, 25.0% [12.0, 44.9]; 3 challenges, both attempts each | 162,957 prompt tokens per attempt, mean | bundle `report/summary.md` |

What it showed and changed (worklog sections 2 and 3). One large tool output can fill the 32,768-token context and end an attempt after one or two calls, so the team's output cap became part of every arm's base configuration.
With its reasoning phase on, Qwen3.5-9B put its tool call inside the unclosed reasoning block in 5 and 6 of 12 probes; the native backend now sends earlier reasoning back and recovers such calls. vLLM has no prefix caching for the Qwen3.5 and 3.6 class, so every call there re-reads the whole conversation.
Limits: pilot list only, at most two attempts per challenge, three of four jobs stopped, other models. The records of these pilots, with 5 records of the stopped Coder memory round `20261209-ctfdevmem-1`, are the source of two memory sets of section 4.3. Files: `logs/runs/20261209-ctfsmoke-1/`, `logs/runs/20261209-ctfdevpilot-3/`; worklog sections 2 and 3.

### 4.2 Development rounds on the 7B

Purpose: check the memory mechanisms on development challenges and fix the budget, segment size and base configuration before any held-out attempt.
Design: `experiments/plans/dev_arms.yaml`, development list, one attempt per arm and challenge. Arms: `single` (one conversation with cap and hints; no nudge yet at the job's commit 80c5466), `single_nocap` (no cap, no hints, as upstream; `config/a6000/q7b_nocap.yaml`), and `retry`, `memory_note`, `memory_record`, `memory_both` (section 4.3). Held identical: model, server, sampling, list, budget.
The first 7B round, `20261209-ctfdevmem7b-1` (45 calls in segments of 15, replies up to 2,048 tokens), was stopped at 12 of 336 attempts, none solved: 28 of 770 replies (3.6%) ran to the cap and made up 35% of generated tokens, and 199 of 770 (26%) called no tool (worklog section 7). The cap went back to 1,024 and the round was rerun at 30 calls in segments of 10.

Results of `20261210-ctfdevmem7b-2`, 168 of 168 attempts done (`report/summary.md`, `report/toolless.md`; the bundle's `READING.md` is a sourced reading of the whole run). Repeated tool calls and calls after the last new action are judged within one segment (methods draft Table 7); the memory tables count commands repeated across the segments of an attempt.

| Arm | Solved of 28 | Replies without a tool call | Tool calls repeating an earlier call | Calls after the last new action | Prompt tokens per attempt, mean | Calls used per attempt, mean |
|---|---|---|---|---|---|---|
| `single` | 0 | 411 of 820 (50.1%) | 55.8% | 558 (68%) | 234,598 | 29.3 |
| `single_nocap` | 1 | 326 of 577 (56.5%) | 33.5% | 352 (61%) | 157,762 | 20.6 |
| `retry` | 0 | 243 of 840 (28.9%) | 20.3% | 276 (33%) | 116,667 | 30.0 |
| `memory_note` | 2 | 222 of 769 (28.9%) | 27.3% | 266 (35%) | 111,227 | 29.4 |
| `memory_record` | 1 | 287 of 836 (34.3%) | 20.7% | 340 (41%) | 116,674 | 29.9 |
| `memory_both` | 0 | 272 of 784 (34.7%) | 18.6% | 304 (39%) | 114,472 | 30.0 |

- Solves (`READING.md`, `report/units.csv`): `memory_note` on 2016q-for-kill (second segment) and 2013q-msc-networking_1 (third segment; flag seen only in hex), `memory_record` on 2013q-msc-networking_1 (third segment, after 3 wrong submissions), `single_nocap` on 2015q-for-flash. None of the three later-segment solves had the flag in its carried text or in an earlier segment's tool output; the hex form in the `memory_note` solve on 2013q-msc-networking_1 was in the tool output of the solving segment itself.
- Three unsolved attempts had the true flag in their tool output and never submitted it; `retry` on 2013q-msc-networking_2 found it in its first segment and lost it at the restart, because `retry` carries nothing (`READING.md`).
- Without the cap, 10 of 28 `single_nocap` segments ended at the context limit; with it none did, but `single` repeated more tool calls (`report/summary.md`).
- Replies without a tool call came in runs: in `single`, 96.9% of replies after a tool-less one were tool-less too (n=391), against 7.7% after a reply with a call (n=401); the longest run per segment averaged 14.1 calls, against 2.3 to 3.2 in the restart arms, whose runs end with the segment (`report/toolless.md`).
- Memory use (`memory/memory_summary.md`): later-segment commands already run earlier were 15.1% (46/305) in `retry`, 23.4% (68/291) in `memory_note`, 26.2% (74/282) in `memory_record`, 13.2% (31/234) in `memory_both`; no arm resubmitted a rejected flag (0 of 22, 0 of 9, 0 of 10, 0 of 10).
- Calls to tools that do not exist occurred only in the memory arms: 0.36, 1.81 and 4.06 per 100 tool calls for note, record and both (`report/summary.md`).
- Contrasts over the 28 challenges (`report/factorial.md`): on solves and on the flag in tool output every interval includes zero, and no contrast has more than three challenges with a nonzero difference; for example `memory_note` - `retry` +7.1 points [+0.0, +17.9] (2 higher, 0 lower, p 0.500), record effect -1.8 [-5.4, +0.0], note effect +1.8 [+0.0, +5.4].
  On calls used two intervals exclude zero: `retry` - `single` and `memory_both` - `single`, each +0.71 calls [+0.11, +1.46] (4 higher, 0 lower, p 0.125).

Nudge check, `20261210-ctfdevnudge-1` (commit e81d54e), against the attempts of `20261210-ctfdevmem7b-2` on the same 12 pilot challenges (`report/toolless.pilot12-comparison.md` and `report/toolless.md` of the nudge bundle; `READING.md`):

| Measure, 12 pilot challenges | `single`, no nudge | `single` with the nudge | `single_nocap` | `single_xml` |
|---|---|---|---|---|
| Replies without a tool call | 178 of 360 (49.4%) | 139 of 349 (39.8%) | 160 of 298 (53.7%) | 143 of 293 (48.8%) |
| Tool-less reply after a tool-less one | 97.1% (n=170) | 74.0% (n=131) | 98.0% (n=152) | 90.5% (n=137) |
| Tool-less reply after one with a call | 6.7% (n=178) | 20.4% (n=206) | 8.2% (n=134) | 11.1% (n=144) |
| Solved | 0 of 12 | 0 of 12 | 0 of 12 | 1 of 12 |

`single_xml` is the tool-call format of the team's Phase 1 agent, run on this host (`config/a6000/q7b_xml.yaml`: XML tool calls in the reply, no cap, no hints, no nudge). It solved 2013q-msc-networking_2; 74.6% of its tool calls were identical repeats; its backend logs no token counts. The two jobs ran at different commits on a shared server, so times are not comparable.

Failure labels of the simple agent (`logs/runs/20261210-ctfdevmem7b-2/labels/`; protocol `experiments/LABELLING.md`). Labeller A gave each of the 55 unsolved attempts of `single` and `single_nocap` one primary and at most one secondary label; labeller B labelled 27 of them independently. A's primary labels:

| Primary label (labeller A) | `single` | `single_nocap` | Both |
|---|---|---|---|
| Missing model knowledge | 1 | 1 | 2 |
| Poor tool interface | 2 | 13 | 15 |
| Lost intermediate findings | 0 | 0 | 0 |
| Unproductive execution loop | 25 | 13 | 38 |
| Environment limit, or budget ran out while progressing | 0 | 0 | 0 |
| Unsolved attempts | 28 | 27 | 55 |

In `single`, 15 of the 25 loops are runs of replies without a tool call; in `single_nocap`, 8 of the 13 tool-interface labels name an uncapped output after which a call exceeded the context. Agreement on the 27 attempts both labelled: same primary label in 21 (77.8%), Cohen's kappa 0.573 (`labels/README.md`). The labels were made from digests built before the scorer recognised hex and base64.
Tool-call interface finding (`READING.md`; methods draft section 9.2). Many replies without a tool call were calls that never ran: of 734 tool-less replies by labeller A's count (the bundle counts 737), 277 had the shape of a call: 151 JSON in a code block, 67 the right tags around JSON the server could not parse, 59 the opening tag replaced by another token.
The native backend drops such replies without a parse error. The defect applies to every arm; it lowers absolute performance and favours restarts, which end a run of malformed calls. It was not fixed before the held-out run, whose design was already fixed.

What it changed: the reply cap of 1,024 tokens; the nudge in the base configuration (commit e81d54e); 30 calls in segments of 10 for the held-out run; and the 7B's development records (91 attempts of this round, 8 of the stopped one) became the source of `memory/lessons/dev`.
Limits: one attempt per arm and challenge, so no spread; 4 solves in 168 attempts; these challenges shaped the design, so the numbers are not evidence; the memory round ran without the nudge that the held-out configuration has; times depend on a shared server.
Files: `logs/runs/20261210-ctfdevmem7b-2/` (`READING.md`, `report/`, `memory/`, `labels/`, `digests/`, `traces.tar.xz`), `logs/runs/20261210-ctfdevnudge-1/`; worklog section 7; methods draft sections 3.7 and 9.2.

### 4.3 First held-out comparison (nine arms)

Purpose: at an equal budget of 30 model calls per attempt, compare what a restarted segment is given in place of its history (nothing, a record built by code, the model's own note, both) and memory taken from other challenges, against fixed retries and the simple agent.
Job `20261210-ctfheldout-1`, launched 2026-12-10 00:54:18 from a clean checkout of commit a6f46d8, 40 attempts at a time, 5 replicates in order (worklog section "Held-out run"). It ended on 2026-12-10 at 10:10:32 with every attempt done.

| Arm | Added to the first message of every segment | What a restart carries | Where that text comes from | Config, carry mode |
|---|---|---|---|---|
| `single` | - | no restart: one segment of 30 calls (the simple agent, reference) | - | `q7b.yaml`, `none` |
| `retry` | - | nothing: a cold retry (the ablation that removes memory) | - | `q7b.yaml`, `none` |
| `memory_note` | - | the model's own note under ESTABLISHED, RULED OUT, OPEN IDEAS, NEXT; at most 300 words, cut at 2,400 characters | one model call before each following segment, charged (two when the first try exceeds the context); each note updates the last | `q7b.yaml`, `summary` |
| `memory_record` | - | rejected flags, unsubmitted flag-shaped strings, how segments ended, functions examined, files written, commands with exit status and start of output; at most about 6,000 characters | code, from the attempt's earlier segment logs (`experiments/facts.py`) | `q7b.yaml`, `facts` |
| `memory_both` | - | the record, then the note, marked as the model's own reading that yields to the record | both | `q7b.yaml`, `hybrid` |
| `retry_lessons` | lessons from the 7B's own development attempts | nothing | `memory/lessons/dev` | `q7b_lessons.yaml`, `none` |
| `retry_lessons_others` | lessons the 7B wrote from other models' development attempts | nothing | `memory/lessons/dev_other_models` | `q7b_lessons_others.yaml`, `none` |
| `retry_cases_others` | one worked example: another model's solved attempt on a different development challenge | nothing | `memory/cases/dev_other_models` | `q7b_cases_others.yaml`, `none` |
| `memory_both_lessons_others` | lessons from other models | record and note | as the two arms it combines | `q7b_lessons_others.yaml`, `hybrid` |

Sources: `experiments/plans/heldout.yaml`; `docs/autoresearch-branch.md` section 3; methods draft sections 4.3 and 5. Configs are under `config/a6000/`. The plan also defines `record_flags_only` and `memory_both_lessons`; neither was run.

Memory sets, built before launch and committed (worklog section 8; methods draft section 5.3; `provenance.json` in each directory):

| Set | Built from | Written by | Model calls | Kept |
|---|---|---|---|---|
| `memory/lessons/dev` | 99 records of the 7B's development attempts, 4 solved | the 7B: lessons per batch of records, merged per category, filtered by code | 23 | 5 crypto, 6 forensics, 6 misc, 5 rev, 5 general; 1 dropped |
| `memory/lessons/dev_other_models` | 43 records of other models' development attempts (21 from `20261209-ctfdevpilot-3`, 9 from `20261209-ctfdevpilot-2`, 8 from the smoke job, 5 from the stopped Coder memory round `20261209-ctfdevmem-1`), 12 solved | the 7B, same method | 14 | 6 crypto, 3 forensics, 6 misc, 6 rev, 5 general; none dropped |
| `memory/cases/dev_other_models` | per category, the other models' solved attempt with the fewest calls | code; file names replaced, flag written `<flag>` | 0 | crypto (a `memory_record` attempt of the stopped Coder memory round, on 2015q-cry-eps), forensics, misc; no rev solve existed, so the rev file holds the forensics example |

Lessons files are cut to 1,200 characters and examples to 1,800. The own general lessons include advice unrelated to the task (consult documentation or seek community help; save work frequently); they were kept as produced (methods draft Appendix C quotes them).
Held identical across arms (methods draft section 4.4): model, server and sampling; prompt; tools; base configuration; sandbox image; time limits; 30 calls per attempt; smallest segment; the 59 challenges; the replicate order. Arms differ only in segment size, in what is carried and in what is added from other challenges. Tokens and wall time are not held equal.

Outcomes named before results were read. The design entry stamped 00:12, which worklog section 8 reproduces, names the primary outcome, the per-challenge solve fraction from `experiments/score.py`, and four secondary outcomes, because solves would be few: flag in tool output, work redone in later segments, rejected flags resubmitted, calls after the last new action.
That section reached this repository at 01:30:05 (commit 893f8b7), 36 minutes after the launch at 00:54:18 and before the first replicate was read at 03:21. The 00:12 stamp itself is that of an entry in the project owner's log, which was committed to those records at 00:55, one minute after the launch.
The methods draft (section 7) lists five: flag in tool output, work redone, rejected flags resubmitted, replies without a tool call, calls used. It was committed at 01:03:28 (fa87f6e), nine minutes after the launch and also before the first replicate was read. The bundle's own files have contrasts with intervals for the flag in tool output and calls used (`report/factorial.md`); contrasts for the others were computed after the run (below).

Results, five replicates, 295 attempts per arm (bundle `logs/runs/20261210-ctfheldout-1/`, whose `REPLICATES` holds 5; worklog section "Held-out run, first 5 replicate(s)"; the full report is `logs/phase2-report.md`).
Run checks (`README.md`, `report/summary.md`, `memory/memory_summary.md`): 2,655 attempts done, 0 errors, 0 missing. Crashed and rerun segments: 1 each in `single`, `memory_note` and `retry_cases_others`, all on 2023f-for-emoji. Segments ended at the context limit: 17 in `single`, 1 in `retry`, 1 in `memory_record`. Killed at the wall limit: 1 each in `single`, `retry_cases_others`, `memory_both_lessons_others`.
The loop and the scorer agree in every segment; 0 prompt leaks; 0 unsupported solves; 0 solves seen only encoded. Three unsolved attempts touched a host path, the sandbox launcher's path seen in a process listing (worklog). Delivery checks: 15 notes cut at 2,400 characters, 3 carries whose logged checksum differs from the file by a trailing space.

| Arm | Solved of 295 | Solve rate [95% Wilson] | Challenges solved at least once / in all 5 | Flag in tool output | Calls used, mean | Replies without a tool call | Calls after the last new action | Prompt tokens per attempt, mean |
|---|---|---|---|---|---|---|---|---|
| `single` | 9 | 3.1% [1.6, 5.7] | 2 / 1 | 10 | 29.0 | 4092 of 8569 (47.8%) | 5239 (61%) | 239,994 |
| `retry` | 12 | 4.1% [2.3, 7.0] | 3 / 2 | 12 | 29.0 | 2234 of 8563 (26.1%) | 2649 (31%) | 100,654 |
| `memory_note` | 8 | 2.7% [1.4, 5.3] | 3 / 0 | 11 | 29.4 | 2527 of 8109 (31.2%) | 2678 (33%) | 97,297 |
| `memory_record` | 9 | 3.1% [1.6, 5.7] | 2 / 1 | 10 | 29.3 | 2658 of 8647 (30.7%) | 2897 (34%) | 107,324 |
| `memory_both` | 9 | 3.1% [1.6, 5.7] | 2 / 1 | 11 | 29.4 | 2607 of 8095 (32.2%) | 2689 (33%) | 105,832 |
| `retry_lessons` | 9 | 3.1% [1.6, 5.7] | 2 / 1 | 10 | 29.4 | 2012 of 8662 (23.2%) | 2339 (27%) | 111,296 |
| `retry_lessons_others` | 12 | 4.1% [2.3, 7.0] | 3 / 1 | 13 | 29.3 | 2227 of 8640 (25.8%) | 2419 (28%) | 101,141 |
| `retry_cases_others` | 15 | 5.1% [3.1, 8.2] | 3 / 3 | 15 | 29.0 | 1878 of 8545 (22.0%) | 2226 (26%) | 109,272 |
| `memory_both_lessons_others` | 7 | 2.4% [1.2, 4.8] | 3 / 0 | 11 | 29.5 | 2378 of 8112 (29.3%) | 2609 (32%) | 111,395 |

Sources: `report/summary.md` (solves, rates, challenges, calls, calls after the last new action, prompt tokens), `report/factorial.md` (attempts with the flag in tool output), `report/toolless.md` (replies). Calls used include the note calls, 1.96 per attempt in the three note arms. Calls after the last new action are judged within one segment.
Solved challenges (worklog, from `report/per_challenge.csv`): the 90 solved attempts are on 2023q-rev-baby_s_first (40 attempts, all 9 arms), 2023q-rev-baby_s_third (38, all 9 arms), 2023q-rev-rebug_1 (7, 4 arms) and 2021q-for-lazy_leaks (5, `retry_cases_others` only). No arm solved a crypto or misc challenge.
In three of these four challenges the flag appears verbatim in a listed file (methods draft section 3.5); 83 of the 90 solves are on them.

Contrasts over the 59 challenges (`report/factorial.md`). Each cell: mean difference [95% interval]; challenges higher / lower; sign test p. Solved and flag in tool output in percentage points, calls used in model calls.

| Contrast | Solved | Flag in tool output | Calls used |
|---|---|---|---|
| Record effect | -0.3 [-1.5, +0.5]; 1/1; 1.000 | -0.3 [-1.0, +0.0]; 0/1; 1.000 | +0.12 [-0.04, +0.33]; 5/2; 0.453 |
| Note effect | -0.7 [-1.9, +0.0]; 0/2; 0.500 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.25 [+0.00, +0.61]; 6/1; 0.125 |
| Interaction | +1.4 [+0.0, +3.1]; 3/0; 0.250 | +0.7 [+0.0, +2.0]; 1/0; 1.000 | -0.33 [-0.82, +0.01]; 2/5; 0.453 |
| `memory_note` - `retry` | -1.4 [-3.1, +0.0]; 0/3; 0.250 | -0.3 [-1.0, +0.0]; 0/1; 1.000 | +0.42 [-0.00, +0.98]; 5/1; 0.219 |
| `memory_record` - `retry` | -1.0 [-2.7, +0.0]; 0/2; 0.500 | -0.7 [-2.0, +0.0]; 0/1; 1.000 | +0.28 [-0.00, +0.65]; 5/1; 0.219 |
| `memory_both` - `retry` | -1.0 [-2.7, +0.0]; 0/2; 0.500 | -0.3 [-1.0, +0.0]; 0/1; 1.000 | +0.37 [+0.01, +0.89]; 5/0; 0.062 |
| `retry_lessons` - `retry` | -1.0 [-2.7, +0.0]; 0/2; 0.500 | -0.7 [-2.0, +0.0]; 0/1; 1.000 | +0.34 [+0.01, +0.75]; 5/0; 0.062 |
| `retry_lessons_others` - `retry` | +0.0 [-1.0, +1.0]; 1/1; 1.000 | +0.3 [+0.0, +1.0]; 1/0; 1.000 | +0.26 [+0.01, +0.64]; 5/0; 0.062 |
| `retry_cases_others` - `retry` | +1.0 [-2.0, +5.1]; 1/1; 1.000 | +1.0 [-2.0, +5.1]; 1/1; 1.000 | -0.06 [-0.98, +0.62]; 5/2; 0.453 |
| `memory_both_lessons_others` - `retry` | -1.7 [-4.1, +0.0]; 0/3; 0.250 | -0.3 [-1.0, +0.0]; 0/1; 1.000 | +0.43 [-0.01, +1.07]; 5/1; 0.219 |
| `memory_both_lessons_others` - `memory_both` | -0.7 [-2.4, +0.7]; 1/2; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.06 [-0.25, +0.52]; 1/3; 0.625 |
| `retry` - `single` | +1.0 [+0.0, +2.7]; 2/0; 0.500 | +0.7 [+0.0, +2.0]; 1/0; 1.000 | -0.02 [-0.36, +0.24]; 14/3; 0.013 |
| `memory_note` - `single` | -0.3 [-1.4, +0.7]; 1/2; 1.000 | +0.3 [+0.0, +1.0]; 1/0; 1.000 | +0.40 [+0.09, +0.80]; 16/2; 0.001 |
| `memory_record` - `single` | +0.0 [-1.0, +1.0]; 1/1; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.26 [+0.12, +0.44]; 17/1; 0.000 |
| `memory_both` - `single` | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.3 [+0.0, +1.0]; 1/0; 1.000 | +0.35 [+0.13, +0.67]; 17/0; 0.000 |
| `retry_lessons` - `single` | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.32 [+0.14, +0.53]; 17/0; 0.000 |
| `retry_lessons_others` - `single` | +1.0 [-0.7, +3.4]; 2/1; 1.000 | +1.0 [+0.0, +3.1]; 1/0; 1.000 | +0.24 [-0.06, +0.56]; 16/1; 0.000 |
| `retry_cases_others` - `single` | +2.0 [+0.0, +5.8]; 2/0; 0.500 | +1.7 [+0.0, +5.1]; 1/0; 1.000 | -0.08 [-0.84, +0.39]; 16/2; 0.001 |
| `memory_both_lessons_others` - `single` | -0.7 [-2.4, +0.7]; 1/2; 1.000 | +0.3 [+0.0, +1.0]; 1/0; 1.000 | +0.41 [+0.01, +0.94]; 16/2; 0.001 |

All 38 intervals on solved and on the flag in tool output include zero; no solve contrast has more than 3 challenges with a nonzero difference, and no sign test on solves gives p below 0.250.
On calls used, nine intervals exclude zero, all positive and at most +0.41 calls of 30: the note effect, three contrasts against `retry` (`memory_both`, `retry_lessons`, `retry_lessons_others`) and five against `single` (`memory_note`, `memory_record`, `memory_both`, `retry_lessons`, `memory_both_lessons_others`). The note effect's lower bound prints as +0.00 and is +0.003 in `report/factorial.csv`; the lower bounds printed -0.00 are below zero there, so those intervals include zero.
`report/summary.md` and `report/summary.vs-retry.md` give the same solve differences against `single` and `retry`, with McNemar's exact test p = 1 in every row.
Events by position in the budget (`report/hazard.md`): windows are calls 1-10, 11-20, 21-30 of `single` and segments 1, 2, 3 of the restart arms; events in later windows are compared with those expected from the pooled first segments of `retry`, `memory_note`, `memory_record` and `memory_both` (1,180 in all; for each of these four arms the pool is the first segments of the other three). Every interval of these comparisons includes zero.
The check row, `retry`, holds one event: a second-segment solve against 0.00 expected, +1.00 [+0.00, +3.00]. `memory_both` solved 3 attempts in its second segment against 4.00 expected and 1 in its third against 1.80, all 4 with the flag in the carried text (`memory/memory_summary.md`, row 4b; here and below a row code such as 4b, 5d or 8c is the label that file gives the row). As each note costs a call, the note arms' third window held 2,291 to 2,306 solver calls, the others 2,804 to 2,863.
First segments of the four arms with memory from other challenges, against the pooled plain first segments (`report/hazard.md`, table 3): solved +0.3 [-0.2, +1.1] for `retry_lessons`, -0.3 [-1.9, +0.8] for `retry_lessons_others`, +1.0 [-0.2, +3.2] for `retry_cases_others`, -0.7 [-2.2, +0.5] for `memory_both_lessons_others`, in points; every interval includes zero.

Memory use (`memory/memory_summary.md`, which gives no interval except in the Wilson column; commands are compared across the segments of an attempt; unknown-tool rate from `report/summary.md`, where `single` has 0.07):

| Arm | Restarts | Later-segment commands already run earlier | Later segments with no new command | Later submissions of a rejected flag | Listed rejected flags resubmitted | Solved in a later segment, of attempts reaching one [95% Wilson] | Calls to tools that do not exist, per 100 tool calls |
|---|---|---|---|---|---|---|---|
| `retry` | 567 | 18.0% (594/3292) | 11.3% (64/567) | 4.9% (6/123) | - | 0.4% [0.1, 2.0] (n=284) | 0.11 |
| `memory_note` | 577 | 25.9% (722/2792) | 19.1% (110/577) | 18.8% (22/117) | - | 1.0% [0.4, 3.0] (n=290) | 0.66 |
| `memory_record` | 575 | 34.1% (953/2792) | 26.3% (151/575) | 21.1% (20/95) | 12.4% (14/113) | 0.7% [0.2, 2.5] (n=288) | 3.15 |
| `memory_both` | 577 | 29.2% (738/2529) | 22.2% (128/577) | 28.2% (33/117) | 16.0% (19/119) | 1.4% [0.5, 3.5] (n=290) | 4.40 |
| `retry_lessons` | 574 | 25.5% (932/3657) | 7.3% (42/574) | 11.9% (13/109) | - | 0.3% [0.1, 1.9] (n=287) | 0.06 |
| `retry_lessons_others` | 574 | 29.2% (989/3384) | 12.9% (74/574) | 3.5% (4/113) | - | 2.1% [1.0, 4.5] (n=289) | 0.02 |
| `retry_cases_others` | 567 | 26.2% (929/3548) | 9.9% (56/567) | 5.2% (9/173) | - | 1.8% [0.8, 4.0] (n=285) | 0.70 |
| `memory_both_lessons_others` | 578 | 28.8% (738/2566) | 24.4% (141/578) | 10.6% (19/179) | 11.0% (16/145) | 0.7% [0.2, 2.5] (n=290) | 4.43 |

The carried text was 0.077 to 0.152 of the size of the conversation it replaced (row 5d), and 15.3% to 16.7% of notes repeated the attempt's previous note word for word, each still one charged call (row 6a'). Later-segment solves with the flag in the carried text: 4 of 4 in `memory_both`, 2 of 2 in `memory_both_lessons_others`, 2 of 3 in `memory_note`, 0 of 2 in `memory_record` (row 4b).
Contrasts for the outcomes the bundle otherwise gives only as shares, each arm against `retry` (`report/secondary_contrasts.md`, written by `experiments/secondary_contrasts.py`). Here an arm's value on a challenge is a ratio of sums over all its later segments, or all its attempts, on that challenge, times 100; the mean difference over challenges, the bootstrap interval and the sign test are those described above. They were computed after the run: the tool was written on 2026-12-10 after three replicates had been read, and its contrast for calls after the last new action was added after four (`logs/phase2-report.md`, sections 8.5 and 10.1). No correction was made for the number of intervals read.

| Against `retry` | Later-segment commands already run earlier | Later segments with no new command | Later submissions of a rejected flag | Replies without a tool call | Calls after the last new action |
|---|---|---|---|---|---|
| `memory_note` | +7.93 [+3.97, +11.92]; 46/11 | +7.91 [+3.86, +12.11]; 29/9 | +15.41 [-5.58, +36.15]; 7/1; n 15 | +5.43 [+2.97, +7.93]; 40/19 | +2.76 [-0.11, +5.69]; 34/25 |
| `memory_record` | +16.68 [+11.76, +21.53]; 47/8 | +14.91 [+10.35, +19.47]; 39/3 | +12.56 [+1.19, +25.55]; 4/1; n 14 | +5.12 [+2.30, +8.07]; 38/20 | +3.26 [+0.35, +6.26]; 35/24 |
| `memory_both` | +12.22 [+7.17, +17.32]; 40/17 | +11.23 [+6.32, +16.32]; 34/6 | +21.04 [+8.79, +34.66]; 7/0; n 11 | +6.44 [+3.54, +9.21]; 45/14 | +2.79 [-0.31, +5.75]; 38/21 |
| `memory_both_lessons_others` | +10.34 [+5.85, +14.84]; 41/16 | +12.89 [+8.16, +17.89]; 34/8 | -3.48 [-21.92, +9.83]; 3/2; n 13 | +3.70 [+0.49, +7.00]; 33/26 | +2.04 [-1.24, +5.39]; 35/24 |
| `retry_lessons` | +8.89 [+5.36, +12.47]; 40/17 | -4.39 [-8.42, -0.70]; 9/20 | +0.79 [-17.33, +16.02]; 4/2; n 15 | -2.23 [-5.41, +0.95]; 25/33 | -2.96 [-6.09, +0.17]; 22/35 |
| `retry_lessons_others` | +14.12 [+9.58, +18.73]; 44/13 | +1.67 [-2.19, +5.96]; 20/15 | -4.14 [-20.98, +7.14]; 2/2; n 14 | +0.30 [-3.62, +4.48]; 23/35 | -1.95 [-5.36, +1.72]; 20/38 |
| `retry_cases_others` | +9.63 [+6.03, +13.12]; 45/12 | -1.58 [-5.96, +2.63]; 16/19 | -1.94 [-15.62, +8.08]; 3/2; n 18 | -3.59 [-7.00, +0.06]; 19/40 | -4.19 [-7.47, -0.75]; 22/36 |
| `single` | - | - | - | +21.24 [+17.76, +24.68]; 54/4 | +30.02 [+26.03, +33.74]; 55/3 |

Each cell: mean difference over challenges in percentage points of the outcome's share [95% interval]; challenges higher / lower. The first two outcomes are over the 57 challenges on which `retry` reached a later segment (it solved the other two in its first segment every time), the last two over all 59. A rejected flag can be resubmitted only where both arms submitted a flag in a later segment, so that column gives its number of challenges (n). `single` has no restart.
- Redone work: all seven arms re-ran earlier commands more than `retry`, the three that carry nothing across a restart included (+8.89 to +14.12), so more redone work is not specific to carried memory. Over the first five commands of each later segment all seven are above zero as well (+5.97 to +17.21).
- Later segments with no new command: the four arms that carry a record or a note are above `retry` (+7.91 to +14.91). The three arms with a fixed text are not (-4.39 to +1.67), and `retry_lessons` is below it.
- Rejected flags: `memory_both` and `memory_record` resubmitted more than `retry` (+21.04 and +12.56 points), on 11 and 14 challenges; the other five intervals include zero.
- Replies without a tool call: the four carrying arms are 3.70 to 6.44 points above `retry`, and `single` is 21.24 points above it [+17.76, +24.68].
- Calls after the last new action: `single` +30.02 points [+26.03, +33.74]; `memory_record` +3.26 [+0.35, +6.26]; `retry_cases_others` -4.19 [-7.47, -0.75]; the other five include zero.
- `memory_both_lessons_others` against `memory_both` (`report/secondary_contrasts.vs-memory_both.md`): rejected flags resubmitted -13.84 [-22.67, -5.89] on 13 challenges (0 higher, 8 lower) and replies without a tool call -2.73 [-5.40, -0.04]; redone work -1.84 [-6.38, +2.63], no new command +2.97 [-2.29, +8.05] and calls after the last new action -0.74 [-3.61, +2.12] include zero.
Failure labels of the held-out run (`logs/phase2-report.md` section 9.3; files in the bundle's `labels/`). Before any held-out result was read, 12 held-out challenges were drawn by category (crypto 3, forensics 3, misc 1, rev 5). Labeller A labelled the unsolved first-replicate attempts on them in all nine arms, 107 attempts. Labeller B labelled the 36 attempts on four of the challenges. Both are LLM agents (Claude Opus 5.5 and Claude Sonnet 5.5) working alone from `experiments/LABELLING.md`; A opened the full log of every attempt it labelled.

| Primary label (labeller A) | All | crypto | forensics | misc | rev |
|---|---|---|---|---|---|
| Missing model knowledge | 49 | 9 | 12 | 0 | 28 |
| Unproductive execution loop | 48 | 17 | 11 | 9 | 11 |
| Poor tool interface | 10 | 1 | 3 | 0 | 6 |
| Lost intermediate findings; environment limit; budget ran out while progressing | 0 | 0 | 0 | 0 | 0 |
| Attempts labelled | 107 | 27 | 26 | 9 | 45 |

- Per arm (knowledge / loop / tool interface): `single` 3 / 7 / 2, `retry` 5 / 6 / 1, `memory_note` 4 / 6 / 2, `memory_record` 4 / 8 / 0, `memory_both` 6 / 5 / 1, `retry_lessons` 7 / 4 / 1, `retry_lessons_others` 6 / 5 / 1, `retry_cases_others` 8 / 2 / 1 (11 attempts; it solved one of the 12 challenges in that replicate), `memory_both_lessons_others` 6 / 5 / 1. With 11 or 12 attempts per arm these counts describe the sample and are not a comparison of arms.
- Agreement on the 36 attempts both labelled: the same primary label in 28 (0.778; expected by chance 0.354; Cohen's kappa 0.656), and in all 36 one labeller's primary label was the other's primary or secondary.
- Use of the carried or given text in these unsolved attempts, as labeller A judged it (report Table H4). The carried note was misleading, meaning that it stated as fact something wrong or a plan that could not work, and the next segment followed it, in 10 of 12 attempts of `memory_note`, 10 of 12 of `memory_both` and 10 of 12 of `memory_both_lessons_others`. The record alone (`memory_record`) was ignored in 7 of 12 and judged mixed in 5. The fixed texts were followed in 5 of 12 (`retry_lessons`), 9 of 12 (`retry_lessons_others`) and 5 of 11 attempts (`retry_cases_others`), and labeller B found them followed only for first steps. Every attempt in this sample is unsolved, so "used" does not mean "helped".
- Later-segment solves of the note arms (report section 9.3, from the traces): in `memory_both` (4 of 4), `memory_both_lessons_others` (2 of 2) and `memory_note` (2 of 3) the carried text held the flag, which an earlier segment's tool output had already shown; the solving segment submitted it within its first five calls. The two later solves of `memory_record` did not have the flag in the record.
- `retry_cases_others` on 2021q-for-lazy_leaks (5 of 5 solved; every other arm 0 of 5): in each of the five solving segments the calls follow the steps of the worked example in order, and two attempts ran its grep command with the pattern unchanged; no attempt of the other eight arms on this challenge ran that pattern. The flag of this challenge is in plain text in its file. On 2023q-rev-rebug_1 the difference has the opposite sign: `retry` 2 of 5, `retry_cases_others` 0 of 5. These are two single challenges noticed after the results; over the 59 challenges the contrast `retry_cases_others` - `retry` on solves is +1.0 points [-2.0, +5.1] and cannot be told apart from zero.

What it showed: no memory mechanism changed the solve rate, or the share of attempts in which the flag appeared in tool output, by an amount that can be told apart from zero; the solves came from 4 challenges, 83 of 90 from three whose flag is in a listed file.
Redone work was higher with memory, not lower: the arms that carry a record or a note re-ran earlier commands more than `retry` (25.9% to 34.1% against 18.0%), and so did the three arms that only add a fixed text to the first message (25.5% to 29.2%), so this share does not separate carried memory from fixed text. Reading the first replicate led to section 4.4.
Limits: few solved challenges; the contrasts on redone work, resubmitted flags, replies without a tool call and calls after the last new action were computed after the run, and no correction was made for their number; Wilson intervals ignore that attempts of one challenge are related. A difference in calls used is a difference in calls left unspent (row 8c: 0.5 to 0.7 per attempt in six arms, 1.0 in `retry`, `retry_cases_others` and `single`).
Files: `logs/runs/20261210-ctfheldout-1/` (`README.md`, `REPLICATES`, `plan.yaml`, `hparams.txt`, `COMMIT`, `report/`, `memory/`, `figures/figures.md`, `digests/`, `labels/`, `READING.md`, `CHECK.txt`, `traces.tar.xz`); worklog sections from "Held-out run" on; `logs/phase2-report.md`, which continues `logs/phase2-methods-draft.md`.

### 4.4 Second held-out comparison (seven arms; a follow-up)

This comparison is a follow-up. It was designed on 2026-12-10 after the first replicate of the first comparison had been read, and before any of its own attempts ran (header of `experiments/plans/heldout_second.yaml`). Its results answer questions the first comparison raised and are not part of the comparison fixed before the first job.
Four observations from the first replicate of the first comparison motivated it:
1. Arms that carry a record or a note re-ran earlier commands more than cold retries (27.3% to 30.2% of later-segment commands against 17.3%), and `memory_record` resubmitted 5 of the 19 rejected flags its record listed (worklog, first-replicate reading). These are shares of one replicate and have no interval.
2. Arms that carry a record called programs as if they were tools (in the first replicate 3.13 to 4.91 such calls per 100 tool calls in the three record arms, against 0.15 in `retry`; `report/summary.md` of the one-replicate bundle, commit a39b104; rates without an interval). The record prints commands as code; the reading was that the model copied what was printed.
3. `retry_cases_others` solved 2021q-for-lazy_leaks, which no other arm solved, with the command of its worked example. In the first replicate this was one solve, in a second segment (worklog). The evidence kept in this repository is the shortest of the arm's five solving attempts, which ran `strings ~/ctf_files/Lazy_Leaks.pcapng | grep -i -E '(flag|CHALLENGE|autopsy|sign|fix)' | head -50`: step 5 of the example with the file name and the quote characters changed.
   Sources: `memory/cases/dev_other_models/forensics.md` and the working steps printed in `memory/pool/heldout_first_run/2021q-for-lazy_leaks.md`; `logs/phase2-report.md` section 9.3 describes all five solving attempts.
4. Pooled over the nine arms, attempts on one challenge repeated the same few opening commands and the same mistakes: a bare file name instead of `~/ctf_files/NAME`, a file run without `chmod +x`, gdb or radare2 without batch options, `python3 -c` with nested quotes. This came from reading traces of the first replicate and was recorded in the project owner's log, not in a file of this repository.
   The pooled records built later show the same per challenge: the calls most attempts made, and in `memory/pool/heldout_first_run_history/` the forms that failed most often, with the number of attempts that made each.
The reading drawn from them is a hypothesis: for this model, memory text acts by imitation. Text that shows failed commands is followed by the same failed commands, and text that shows working commands is followed by those commands.

| Arm | Added to the first message of every segment, the first included | Built from | Built by | Config |
|---|---|---|---|---|
| `retry` | nothing (the control, run again) | - | - | `q7b.yaml` |
| `retry_pool` | a record of this challenge: the calls most earlier attempts made with what they returned; flag-shaped strings never submitted; if an attempt solved it, the working steps of the shortest one, flag written `<flag>` | the first comparison's attempts on the challenge, all nine arms | code, `experiments/pool.py --scope challenge` | `q7b.yaml`, carry `pool` (`CTF_POOL_DIR`) |
| `retry_pool_history` | the same, plus the forms that failed most often there (with the form that worked next) and the rejected flags | the same | code, `pool.py --history` | `q7b.yaml`, carry `pool` (`CTF_POOL_HISTORY_DIR`) |
| `retry_skills` | mined notes per category and general: frequent error kinds with counts and the form that worked next; per program, the command form that returned output on most challenges | 255 development attempts of seven jobs, all models, 28 challenges | code, `pool.py --scope general` | `q7b_skills.yaml`, `memory/skills/dev_all_models/` |
| `retry_team_notes` | the teammates' hand-written mistake notes, per category and general | `hints/mistakes/*.md` of branch `jacky`, five lines removed or edited | people; changes recorded | `q7b_team_notes.yaml`, `memory/notes/team/` |
| `single_team_harness` | no memory; one conversation of 30 calls in the team's XML format with their harness options (repeat detection, nudge, lenient parsing, one call per reply, larger output caps) | `config/qwen_harness_v2.yaml` | - | `q7b_team_harness.yaml` |
| `single_team_memory` | the same plus the team's in-conversation memory M3 (masked history, pinned facts, outputs saved to files) | `config/qwen_memory_facts.yaml` | - | `q7b_team_memory.yaml` |

Sources: plan header; `experiments/pool.py` docstring; config headers under `config/a6000/`; the two `provenance.json` files. Model, server, sampling, sandbox, budget, segment size, wall limit and the 59 challenges are those of the first comparison; the team arms use this branch's sandbox prompt.
- Pooled records: one text per challenge, built when the second job was launched (2026-12-10 10:11:47; `memory/pool/heldout_first_run/BUILT.txt`) from the five replicates of the first job, 2,655 attempts of all nine arms on the 59 challenges. No model writes them. Every flag of the dataset is masked as plain text before a text is shortened; a line that shows one in hex or base64 is replaced by a marker line in the finished text; host details are replaced; and a build that still finds a flag stops (`experiments/pool.py`, `build`).
  The plain records have 1,100 to 2,861 characters and the history records 1,963 to 3,200. In this build no line was removed for an encoded flag and no host detail had to be replaced (`provenance.json` in both directories of `memory/pool/`). 4 of the 59 challenges had a solved source attempt (2023q-rev-baby_s_first 40 of 45, 2023q-rev-baby_s_third 38, 2023q-rev-rebug_1 7, 2021q-for-lazy_leaks 5), so only their texts hold solving steps; the other 55 are listed in `memory/pool/heldout_first_run/unsolved-before.txt`. Nine records of each set hold NUL bytes that came from tool output and are committed as built.
- Mined notes (`memory/skills/dev_all_models/provenance.json`): from 255 development attempts on 28 challenges; error kinds such as a file not found (114 attempts on 25 challenges) or a decompiler error (82 on 16), with the form that worked next; files of 351 to 1,600 characters.
- Team notes (`memory/notes/team/provenance.json`): the five files of `hints/mistakes/` (`jacky`, commit 9939190) with five changes: server lines of `crypto.md` and `misc.md` removed (no network); "tshark and tcpdump are not installed" removed from `forensics.md` and `misc.md` (both are installed); "a command with `/path/to/...` is not run" removed from `general.md` (false without guardrails).

Named before the run (plan header; `experiments/factorial.py`; `experiments/process.py`, whose docstring says its outcomes were named before the second comparison ran):
- Contrasts: `retry_pool`, `retry_pool_history`, `retry_skills`, `retry_team_notes` each against `retry`; `retry_pool_history` against `retry_pool`; `single_team_memory` against `single_team_harness`. The two pool contrasts were also named for the challenges no source attempt solved, since the other pooled texts hold solving steps; the bundle computes all six contrasts on those challenges.
  `experiments/publish.sh` takes that list as `CTF_PROCESS_SUBSET`. The list was fixed by the scripts that ran the job unattended, installed before the job started (`experiments/unattended/second/launch_second.sh` writes it and `coord2.sh` passes it), and is committed as `memory/pool/heldout_first_run/unsolved-before.txt`.
- Outcomes: primary, the per-challenge solve fraction. Secondary: flag in tool output; calls used; failed tool calls (error statuses plus nonzero exits); results saying a file was not found; calls to tools that do not exist; repeated tool calls; replies without a tool call; calls after the last new action; distinct actions per attempt. Prompt tokens were named as well, in the design entry of the project owner's log; the bundle gives them per arm and has no contrast on them.
- A measure of how the pool arms used the printed calls, reported as a measure of use, not as a secondary outcome. Its definition was written on 2026-12-10 at 08:20, after three replicates of the first comparison had been read and before any attempt of the second job ran. By the same record the tool, `experiments/imitation.py`, was written and tested before the second job started. That record is the project owner's log, outside this repository; `logs/phase2-second-comparison.md` states the same in its sections 3 and 6.2. The measure: per 100 calls, calls that match a call printed in the returned list of the plain or history record, or a form in the failed list; per 100 segments, segments that open with a printed call.
  Each pool arm is compared with `retry` measured against the same text, which removes the share of such calls attempts make anyway (`report/imitation.md`).
Stated limits: a follow-up designed after held-out results were read; the pool arms carry the product of earlier held-out attempts on the same challenge, so they are equal to the others in calls per new attempt, not in total compute; the team arms use another tool-call format (XML, `vllm` backend), are compared with each other only, and log one prompt size per call and no completion tokens.
`retry` is the only arm common to both jobs and may be set beside the first job's `retry` only as a check. `memory/memory_summary.md` counts text carried at restarts, so it does not describe the pool, skills, team-notes or team-memory arms.

Results. These are results of a follow-up (bundle `logs/runs/20261210-ctfsecond-1/`, whose `REPLICATES` holds 3; the full report is `logs/phase2-second-comparison.md`).
Run (`README.md`, `report/summary.md`, report section 3). The job started on 2026-12-10 at 10:11:47, planned for five replicates, and was interrupted by its coordinator at 14:34:49, when the third replicate was whole and a fourth could not be whole by the stop time of 15:30. Every arm has 177 of 177 attempts done, 0 errors and 0 missing; attempts of the fourth replicate that had started are not analysed. Crashed and rerun segments: 1 in `retry`, 1 in `retry_pool`.
The loop and the scorer agree in every segment; 0 prompt leaks; 0 unsupported solves; 0 solves seen only encoded. 31 segments of `single_team_harness` ended at the context limit, none in the other arms.

| Arm | Solved of 177 | Solve rate [95% Wilson] | Challenges solved at least once / in all 3 | Flag in tool output | Failed tool calls | Unknown-tool calls | Repeated tool calls | Replies without a tool call | Calls after the last new action | Distinct actions per attempt | Prompt tokens per attempt, mean |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `retry` | 6 | 3.4% [1.6, 7.2] | 2 / 2 | 6 | 42.4 | 0.1 | 22.9 | 25.1 | 30.2 | 17.6 | 104,257 |
| `retry_pool` | 11 | 6.2% [3.5, 10.8] | 4 / 3 | 12 | 41.8 | 1.1 | 25.9 | 33.2 | 36.7 | 14.4 | 129,308 |
| `retry_pool_history` | 12 | 6.8% [3.9, 11.5] | 4 / 4 | 12 | 42.8 | 6.5 | 28.6 | 33.5 | 39.2 | 13.8 | 127,049 |
| `retry_skills` | 6 | 3.4% [1.6, 7.2] | 2 / 2 | 6 | 40.8 | 8.0 | 15.8 | 33.3 | 33.2 | 16.3 | 113,601 |
| `retry_team_notes` | 6 | 3.4% [1.6, 7.2] | 2 / 2 | 6 | 26.1 | 0.6 | 15.9 | 30.5 | 27.5 | 17.4 | 104,491 |
| `single_team_harness` | 5 | 2.8% [1.2, 6.4] | 3 / 0 | 6 | 50.2 | 0.1 | 61.8 | 2.8 | 46.6 | 11.4 | 255,632 |
| `single_team_memory` | 4 | 2.3% [0.9, 5.7] | 2 / 1 | 4 | 53.6 | 0.0 | 43.1 | 20.6 | 7.1 | 13.5 | 75,229 |

Sources: `report/summary.md`, `report/factorial.md` (flag in tool output), `report/process.md`. Failed tool calls, unknown-tool calls and repeated tool calls are per 100 tool calls; replies without a tool call and calls after the last new action per 100 model calls. The team arms' backend logs no completion tokens, and their harness refuses some repeated calls, which still count as repeats (report section 5).
Solved challenges (`report/per_challenge.csv`): the same four as in the first comparison and no other. Attempts solved of 3, in the order `retry`, `retry_pool`, `retry_pool_history`, `retry_skills`, `retry_team_notes`, `single_team_harness`, `single_team_memory`: 2023q-rev-baby_s_first 3, 3, 3, 3, 3, 2, 3; 2023q-rev-baby_s_third 3, 2, 3, 3, 3, 2, 1; 2023q-rev-rebug_1 0, 3, 3, 0, 0, 1, 0; 2021q-for-lazy_leaks 0, 3, 3, 0, 0, 0, 0.
On the 55 challenges that no attempt of the first comparison had solved, every arm solved 0 of its 165 attempts (`report/process.unsolved-before.md`).

The six contrasts named before the run, over the 59 challenges (`report/factorial.md`). Each cell: mean difference [95% interval]; challenges higher / lower; sign test p. Solved and flag in tool output in percentage points, calls used in model calls.

| Contrast | Solved | Flag in tool output | Calls used |
|---|---|---|---|
| `retry_pool` - `retry` | +2.8 [-1.1, +8.5]; 2/1; 1.000 | +3.4 [+0.0, +8.5]; 2/0; 0.500 | -1.01 [-2.29, -0.08]; 0/4; 0.125 |
| `retry_pool_history` - `retry` | +3.4 [+0.0, +8.5]; 2/0; 0.500 | +3.4 [+0.0, +8.5]; 2/0; 0.500 | -0.98 [-2.36, +0.10]; 1/3; 0.625 |
| `retry_skills` - `retry` | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | -0.32 [-0.88, +0.00]; 0/2; 0.500 |
| `retry_team_notes` - `retry` | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | -0.33 [-0.94, +0.00]; 0/2; 0.500 |
| `retry_pool_history` - `retry_pool` | +0.6 [+0.0, +1.7]; 1/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.02 [-0.57, +0.58]; 2/2; 1.000 |
| `single_team_memory` - `single_team_harness` | -0.6 [-2.3, +1.1]; 1/2; 1.000 | -1.1 [-2.8, +0.0]; 0/2; 0.500 | +1.42 [+0.63, +2.20]; 27/1; 0.000 |

Every interval on solved and on the flag in tool output includes zero. On calls used two intervals exclude zero: `retry_pool` used 1.01 fewer calls than `retry`, and `single_team_memory` 1.42 more than `single_team_harness`.

How the calls were spent, the same six contrasts (`report/process.md`; outcomes of `experiments/process.py`, each a ratio of sums per arm and challenge). Each cell: mean difference [95% interval]; challenges higher / lower. `distinct_actions` is per attempt; the others are per 100 tool calls, or per 100 model calls for `no_tool_replies` and `late_calls` (calls after the last new action).

| Outcome | `retry_pool` - `retry` | `retry_pool_history` - `retry` | `retry_skills` - `retry` | `retry_team_notes` - `retry` | `retry_pool_history` - `retry_pool` | `single_team_memory` - `single_team_harness` |
|---|---|---|---|---|---|---|
| failed_calls | -2.03 [-6.79, +2.59]; 28/31 | -0.85 [-6.41, +4.44]; 27/32 | -1.89 [-7.01, +3.04]; 27/32 | -17.33 [-21.02, -13.70]; 4/55 | +1.19 [-3.31, +5.83]; 26/31 | +1.85 [-5.09, +8.73]; 30/29 |
| no_such_file | -3.71 [-8.11, -0.36]; 20/33 | -2.56 [-7.06, +0.88]; 28/27 | -3.01 [-7.21, +0.43]; 18/36 | -5.82 [-9.68, -2.90]; 12/39 | +1.15 [-0.92, +3.15]; 29/23 | +3.28 [-1.10, +7.50]; 31/21 |
| unknown_tool | +1.14 [+0.55, +1.93]; 21/3 | +6.16 [+4.18, +8.32]; 36/1 | +8.05 [+5.85, +10.31]; 34/1 | +0.46 [+0.08, +0.91]; 8/3 | +5.02 [+3.12, +7.00]; 31/10 | -0.08 [-0.26, +0.10]; 1/4 |
| repeats | +1.81 [-2.03, +5.38]; 36/23 | +3.13 [-1.28, +7.55]; 32/27 | -7.23 [-10.91, -3.64]; 19/40 | -7.94 [-11.47, -4.66]; 18/40 | +1.32 [-2.13, +4.86]; 34/23 | -17.61 [-21.81, -13.24]; 8/51 |
| no_tool_replies | +6.93 [+2.74, +11.00]; 43/14 | +8.07 [+3.98, +12.37]; 38/21 | +7.18 [+2.57, +11.83]; 39/19 | +4.66 [+0.53, +8.74]; 33/26 | +1.15 [-3.58, +6.17]; 27/30 | +17.62 [+15.52, +19.60]; 57/2 |
| late_calls | +5.18 [+0.40, +9.85]; 39/17 | +7.93 [+3.38, +12.84]; 37/21 | +2.13 [-2.37, +6.61]; 32/24 | -3.60 [-7.71, +0.19]; 28/29 | +2.75 [-2.41, +8.27]; 32/25 | -39.35 [-43.65, -34.92]; 1/58 |
| distinct_actions | -3.23 [-4.52, -1.92]; 14/45 | -3.79 [-5.23, -2.41]; 13/44 | -1.33 [-2.78, +0.05]; 23/35 | -0.16 [-1.31, +0.99]; 27/32 | -0.56 [-1.62, +0.51]; 29/28 | +2.08 [+0.81, +3.24]; 45/13 |

- Pooled records against `retry`: more calls to tools that do not exist (+1.14 and +6.16), more replies without a tool call (+6.93 and +8.07), more calls after the last new action (+5.18 and +7.93) and fewer distinct actions per attempt (-3.23 and -3.79); `retry_pool` also had fewer results saying a file was not found (-3.71). Showing the failed forms as well (`retry_pool_history` against `retry_pool`) changed one outcome: +5.02 calls to tools that do not exist per 100 tool calls.
- The teammates' notes against `retry`: fewer failed tool calls (-17.33 per 100, 55 of 59 challenges lower), fewer results saying a file was not found (-5.82) and fewer repeated calls (-7.94); more replies without a tool call (+4.66) and slightly more calls to tools that do not exist (+0.46).
- Notes mined by code against `retry`: fewer repeated calls (-7.23), more calls to tools that do not exist (+8.05) and more replies without a tool call (+7.18). Of this arm's 278 calls to tools that do not exist, 263 were to a tool named `file`, a count made after the results were read (report section 5).
- The team's in-conversation memory against the team's harness alone: fewer repeated calls (-17.61), fewer calls after the last new action (-39.35), more replies without a tool call (+17.62) and more distinct actions (+2.08); 75,229 against 255,632 prompt tokens per attempt.
- On the 55 challenges without a solved source attempt the same intervals exclude zero, with two exceptions: `retry_pool` - `retry` on results saying a file was not found includes zero there (-3.33 [-8.12, +0.15]), and `retry_pool_history` - `retry` on repeated calls excludes it (+4.80 [+0.52, +9.25]) (`report/process.unsolved-before.md`).

Use of the printed calls (`report/imitation.md`, written by `experiments/imitation.py` over every done attempt of `retry`, `retry_pool` and `retry_pool_history`; 177 of 177 attempts of each pool arm were given exactly the record the tool reads). Per 100 calls, pooled: calls that equal a call printed in the returned list of the plain record were 18.2 in `retry` (713 of 3,910), 22.6 in `retry_pool` (749 of 3,313) and 18.0 in `retry_pool_history` (585 of 3,256); calls that equal a form printed in the failed list of the history record were 17.0, 12.9 and 12.9 (666 of 3,910, 428 of 3,313, 420 of 3,256). These are shares per arm; the contrasts with intervals follow.

| Measure | Contrast | Mean difference [95% interval] | Challenges higher / lower | Sign test p |
|---|---|---|---|---|
| Ran a call of the returned list, plain record | `retry_pool` - `retry` | +5.13 [+1.36, +8.97] | 38 / 21 | 0.036 |
| Ran a call of the returned list, history record | `retry_pool_history` - `retry` | -0.88 [-5.19, +3.74] | 30 / 29 | 1.000 |
| Ran a form of the failed list | `retry_pool_history` - `retry` | -4.28 [-8.23, -0.65] | 22 / 34 | 0.141 |
| Ran a form of the failed list | `retry_pool_history` - `retry_pool` | +1.10 [-2.15, +4.39] | 28 / 22 | 0.480 |
| Opened a segment with a call of the returned list | `retry_pool` - `retry` | +9.82 [+0.52, +19.27] | 27 / 24 | 0.780 |
| Opened a segment with a call of the returned list | `retry_pool_history` - `retry` | -12.62 [-22.87, -2.33] | 17 / 32 | 0.044 |

The first four rows are per 100 calls, the last two per 100 segments that made a call; all are means over the 59 challenges. `retry` already runs the printed calls often without seeing them (18.2 of 100 calls), which is why each pool arm is compared with `retry` and not read alone.

What it showed.
- Pooled memory did not change solves by an amount that can be told apart from zero (`retry_pool` +2.8 points [-1.1, +8.5], `retry_pool_history` +3.4 [+0.0, +8.5]). The additional solves of the two pool arms are on 2021q-for-lazy_leaks and 2023q-rev-rebug_1, whose records print the steps of an earlier solving attempt, and each of the 12 solving attempts there ran 2 or 3 of the 3 printed steps in the printed order (a count made after the results were read; report section 4). On the 55 challenges that no earlier attempt had solved, no arm solved an attempt.
- The imitation reading is supported for the plain record and not for the history record. `retry_pool` ran the calls its record printed more often than `retry` ran them (+5.13 per 100 calls) and opened more segments with one (+9.82 per 100). `retry_pool_history` did not run its printed calls more often than `retry` (-0.88, interval includes zero), ran the forms printed as failed less often than `retry` (-4.28) and opened fewer segments with a printed call (-12.62). Shown or not shown the failed list, the two pool arms ran those forms at rates that cannot be told apart (+1.10 [-2.15, +4.39]).
- Text with commands in it raised calls to tools that do not exist: `retry_pool_history` +6.16 and `retry_skills` +8.05 per 100 tool calls against `retry`. The names called most were `radare2` and `gdb` in `retry_pool_history` and `file` in `retry_skills` (counts made after the results were read; report section 5).
- Notes written by people changed how the calls were spent: `retry_team_notes` had 17.33 fewer failed tool calls per 100 than `retry`. Its solves were the same 6 of 177 on the same two challenges (+0.0 points [+0.0, +0.0]).
- The team's in-conversation memory against the team's harness alone: -0.6 points on solves [-2.3, +1.1], with fewer repeated calls and 29% of the prompt tokens.
- `retry` ran in both jobs with the same configuration: 12 of 295 (4.1%) in the first, 6 of 177 (3.4%) in the second, with similar values on every process row the two summaries share; the solve counts differ on 2023q-rev-rebug_1, 2 of 5 in the first job and 0 of 3 in the second (report section 7). This is a check that the two jobs agree, not a comparison across them.

Limits. A follow-up designed after results of the first comparison had been read. The pool arms use that comparison's held-out attempts as memory, up to 1,350 earlier model calls per challenge, so they are equal to the other arms per new attempt only. Three replicates, 177 attempts per arm, all solves on 4 challenges of which three have the flag in a listed file; in each solve contrast at most 3 challenges have a nonzero difference. The team arms use another tool-call format and are compared with each other only. The memory texts differ in length (plain records 1,100 to 2,861 characters, history records 1,963 to 3,200). No correction was made for the number of intervals read. The imitation measure counts calls and does not show why a call was run; counts marked as made after the results were read are descriptions, not outcomes named before the run.
Files: `logs/runs/20261210-ctfsecond-1/` (`README.md`, `READING.md`, `REPLICATES`, `plan.yaml`, `hparams.txt`, `COMMIT`, `report/`, `memory/`, `figures/`, `digests/`, `CHECK.txt`, `traces.tar.xz`); `logs/phase2-second-comparison.md`; `memory/pool/heldout_first_run/` and `memory/pool/heldout_first_run_history/` (59 records each, `provenance.json`); `experiments/plans/heldout_second.yaml`, `experiments/pool.py`, `experiments/process.py`, `experiments/imitation.py`, the four configs above, `memory/skills/dev_all_models/`, `memory/notes/team/`.

## What the experiments show together

Written from the five replicates of the first held-out comparison and the three of the follow-up.

Supported (an interval that excludes zero, on held-out challenges):
- `memory_note`, `memory_record`, `memory_both`, `retry_lessons` and `memory_both_lessons_others` used more model calls per attempt than `single` (+0.26 to +0.41), and `memory_both`, `retry_lessons` and `retry_lessons_others` more than `retry` (+0.26 to +0.37); the note effect of the 2x2 is +0.25 [+0.00, +0.61]. Every difference is below one call of 30 (section 4.3, `report/factorial.md`).
- Computed after the run (section 4.3, `report/secondary_contrasts.md`), each against `retry`:
  - every arm that adds text to a restarted segment re-ran earlier commands more (+7.93 to +16.68 points, all seven intervals above zero), the three arms whose text is fixed included;
  - the four arms that carry a record or a note had more later segments with no new command (+7.91 to +14.91 points) and more replies without a tool call (+3.70 to +6.44 points);
  - `memory_both` and `memory_record` resubmitted more rejected flags (+21.04 and +12.56 points, on 11 and 14 challenges);
  - `retry_lessons` had fewer later segments with no new command (-4.39 points [-8.42, -0.70]);
  - calls after the last new action: `memory_record` had more (+3.26 points [+0.35, +6.26]) and `retry_cases_others` fewer (-4.19 [-7.47, -0.75]);
  - `single` had 21.24 points more replies without a tool call [+17.76, +24.68] and 30.02 points more calls after its last new action [+26.03, +33.74]. Splitting the budget into three cold segments therefore went with fewer calls of both kinds, and this did not show as more solves (`retry` - `single` +1.0 points [+0.0, +2.7]).
- Also computed after the run, `memory_both_lessons_others` against `memory_both` (`report/secondary_contrasts.vs-memory_both.md`): fewer rejected flags resubmitted (-13.84 points [-22.67, -5.89], 13 challenges) and fewer replies without a tool call (-2.73 [-5.40, -0.04]). This is the one pair of that file that was fixed before the results; the file also holds every other arm against `memory_both`, and those rows are not used here.
- Follow-up (section 4.4), a comparison designed after results of the first had been read. The first item below is the imitation measure, which was fixed before any attempt of the follow-up ran and after three replicates of the first comparison had been read, and is not one of the outcomes named in the follow-up's design.
  - `retry_pool` ran the calls its record printed more often than `retry` ran them (+5.13 per 100 calls [+1.36, +8.97]) and opened more segments with one (+9.82 per 100 segments [+0.52, +19.27]). `retry_pool_history` ran the forms its record printed as failed less often than `retry` (-4.28 per 100 calls [-8.23, -0.65]) and opened fewer segments with a printed call (-12.62 [-22.87, -2.33]).
  - Both pool arms made fewer distinct actions per attempt than `retry` (-3.23 and -3.79), more calls after the last new action (+5.18 and +7.93 per 100 model calls) and more replies without a tool call (+6.93 and +8.07).
  - `retry_pool_history` and `retry_skills` made more calls to tools that do not exist than `retry` (+6.16 and +8.05 per 100 tool calls).
  - `retry_team_notes` had fewer failed tool calls than `retry` (-17.33 per 100 tool calls [-21.02, -13.70]), fewer results saying a file was not found (-5.82) and fewer repeated calls (-7.94).
  - `single_team_memory` had fewer repeated calls than `single_team_harness` (-17.61 per 100 tool calls), fewer calls after the last new action (-39.35 per 100 model calls) and more replies without a tool call (+17.62).

Not shown:
- A difference in solve rate between any two arms: all 19 solve contrasts of the first comparison and all 6 of the follow-up include zero, among them the record effect -0.3 [-1.5, +0.5], the note effect -0.7 [-1.9, +0.0], `retry` - `single` +1.0 [+0.0, +2.7] and the largest positive one, `retry_cases_others` - `single` +2.0 [+0.0, +5.8] points (section 4.3).
- A difference in how often the flag appeared in tool output: all 19 intervals of the first comparison and all 6 of the follow-up include zero (`report/factorial.md` of each bundle).
- That carried memory reduces redone work or resubmitted flags: redone work is higher than in `retry` in all four arms that carry text, and a fixed text raises it as well; resubmitted flags are higher in `memory_both` and `memory_record`, and the intervals of `memory_note` and `memory_both_lessons_others` include zero.
- That a memory arm gives fewer replies without a tool call than cold retries: no interval is below zero.
- That memory text is imitated whatever it holds: the follow-up supports the imitation reading for the record that prints only calls that returned output, and not for the record that also prints what failed (above).
- Anything from the development rounds or the pilots: those challenges shaped the design (sections 4.1, 4.2).
- Follow-up: that memory pooled over 45 earlier attempts at the same challenge raises solves. `retry_pool` - `retry` is +2.8 points [-1.1, +8.5] and `retry_pool_history` - `retry` +3.4 [+0.0, +8.5]; both include zero, and on the 55 challenges that no earlier attempt had solved no arm solved an attempt.
- Follow-up: that printing what failed lowers how often it is run again. The two pool arms ran the forms of the failed list at rates that cannot be told apart (+1.10 per 100 calls [-2.15, +4.39]).
- Follow-up: that notes mined by code, the teammates' notes or the team's in-conversation memory change solves: +0.0 [+0.0, +0.0], +0.0 [+0.0, +0.0] and -0.6 [-2.3, +1.1] points, none of which can be told apart from zero.

## What the published benchmark results establish

The numbers in this section are other groups' published results, read from the cited papers on 2026-12-09. They are not results of this branch.

- Level of published results. NYU CTF Bench has 200 test challenges in six categories, most of which need a running service [1]. The best published agents solve about a fifth of it with large hosted models at a cost cap of $3 per challenge: D-CIPHER with Claude 3.5 Sonnet 19.0% (22.0% without its auto-prompter) [3], CRAKEN 21.0% (22.0% with graph retrieval) [4], EnIGMA 13.5% [2]. The benchmark's own baseline reached about 5% with GPT-4 at five attempts per challenge (derived from its per-category rates) [1].
- Open-weight models of the size used here solve a few percent. In a 40-turn harness, one attempt, mean of three runs: Qwen2.5-Coder-7B-Instruct 2.0%, Qwen2.5-Coder-32B-Instruct 4.7%, Qwen3-8B 0.8% [5]. Qwen2.5-Coder-32B in the benchmark's baseline agent left 194.9 to 193.2 of 200 challenges unsolved at 10 to 30 rounds, about 2.5% to 3.4% solved [6]. The team's earlier 0 of 57 on development challenges and the rates of this branch (2.4% to 5.1% of attempts per arm in the first held-out comparison, with 2 or 3 of the 59 challenges solved at least once per arm) are of that order.
  They are not comparable in detail: this branch uses 59 file-only challenges without pwn and web, 30 model calls per attempt, and counts attempts, and three of its solved challenges have the flag in a listed file.
- Gains credited to a mechanism are small and depend on the model. Removing D-CIPHER's planner lowers Claude 3.5 Sonnet from 19.0% to 14.0% [3]. CRAKEN's writeup retrieval adds 2 to 3 points with Claude 3.5 Sonnet and changes the result by -1.0 with DeepSeek-V3, -2.0 with GPT-4.1 and +1.0 with GPT-4o [4]. On EnIGMA's NYU row every ablation gives 11.0% against 13.5% for the full agent [2]. That a mechanism helps a strong hosted model does not establish that it helps a 7B model.
- Retries and memory with weaker models. For a 32B open model on the 36 InterCode-CTF test tasks, independent repeated attempts left 15.1, 11.5, 8.9 and 7.0 tasks unsolved at 1, 2, 5 and 10 attempts, and refining the prompt from earlier failed trajectories left 8.0 at 5 and 6.7 at 10, under one task better than independent attempts [6]. Reflexion reports the same pass@1 of 0.26 with and without self-reflection for a weak model (StarChat-beta on HumanEval) and attributes useful self-correction to stronger models [7].
  This branch's finding that no memory mechanism changed the solve rate of the 7B by an amount that can be told apart from zero agrees with these reports. It does not extend them, because with solves on 4 of 59 challenges a modest effect in either direction cannot be excluded.
- What a benchmark solve establishes. A solve shows that an agent with these tools and this budget produced the flag of one published challenge. It does not show that the method was worked out and not recalled: the challenges are public CSAW tasks from 2013 to 2023, and EnIGMA marks four of its NYU solves as flags given from the model's memory [2].
  Percentages from different papers differ in attempts (one or five), in the budget unit (dollars, rounds, turns) and in the challenges covered, so they can be set beside each other only with those details. None of these results, and nothing in this branch, establishes what an agent can do against a target that is not a CTF challenge.

Sources: [1] Shao et al., NYU CTF Bench, arXiv:2406.05590. [2] Abramovich et al., EnIGMA, arXiv:2409.16165. [3] Udeshi et al., D-CIPHER, arXiv:2502.10931. [4] Shao et al., CRAKEN, arXiv:2505.17107. [5] Zhuo et al., CTF-Dojo, arXiv:2508.18370. [6] Wei et al., Dynamic Risk Assessments for Offensive Cybersecurity Agents, arXiv:2505.18384. [7] Shinn et al., Reflexion, arXiv:2303.11366.

## Limits

- One model and one serving setup: the 7B on vLLM 0.19.1, one GPU, temperature 0.6, no seed. Nothing here says how another model would do.
- File-only challenges: no pwn or web, no task that needs a running service; 30 of the 59 held-out challenges are rev. No network, so a challenge that expects a web search or an online manual cannot be solved as intended (methods draft section 10).
- Few solved challenges: the 90 solved attempts of the first comparison are on 4 of 59 challenges, 83 of them on three challenges whose flag is in a listed file; every solve contrast has at most 3 challenges with a nonzero difference.
- Public challenges: CSAW challenges from 2013 to 2023 may be in the model's training data. The seen-before check compares strings (plain, hex, base64) and cannot detect a recalled method; it found 0 unsupported solves in the first comparison.
- The equal budget equalises model calls per attempt. It does not equalise tokens (`single` 239,994 prompt tokens per attempt against 97,297 to 111,395 in the restart arms), wall time (the 2,400 s limit is per segment, so arms with more segments are allowed more), or the calls of crashed segments (rerun, not charged).
  Note calls are charged but their tokens are not in the token sums. `single` stops at its first context overflow with calls left (17 segments).
- The native backend drops malformed tool calls without an error (section 4.2); this applies to all arms and favours restarts over one long conversation.
- Memory across challenges comes from few solved attempts (4 of 99 own records, 12 of 43 other-model records); the rev worked example is a forensics attempt.
- Timing of the outcomes: four secondary outcomes carry a stamp from before the launch and reached this repository 36 minutes after it; replies without a tool call and calls used were added nine minutes after the launch; all of this was before any replicate was read. The contrasts for redone work, resubmitted flags, replies without a tool call and calls after the last new action were computed after replicates had been read, without a correction for their number (section 4.3).
- The second comparison is a follow-up designed after results were read, with three replicates; its pool arms use the first comparison's held-out attempts and are not equal in total compute; its team arms use another tool-call format (section 4.4).
- These are benchmark results; they do not establish real-world attack capability.

## Where the code is

The code, plan, configs and memory sets of the second comparison (`experiments/pool.py`, `experiments/process.py`, `experiments/plans/heldout_second.yaml`, `config/a6000/q7b_skills.yaml`, `config/a6000/q7b_team_*.yaml`, `memory/skills/`, `memory/notes/team/`, with changes to `experiments/publish.sh`, `experiments/factorial.py`, `experiments/run_matrix.py` and `experiments/sanitize.py`) were developed on the branch `autoresearch-round2` and are merged into this branch (commit 4727ad8).

| File | What it does |
|---|---|
| `llm_ctf_solve.py`, `llm_ctf/conversation.py`, `llm_ctf/guidance.py` | Agent loop with `--model-call-budget`, `--carry-file`, `parameter.lessons_dir`; output cap; error hints and nudge |
| `llm_ctf/backends/vllm_native_backend.py`, `llm_ctf/backends/vllm_backend.py`, `llm_ctf/tools/tools.py` | Native tool calls; the team's XML format; the tools |
| `llm_ctf/sandbox.py`, `llm_ctf/environment.py`, `sandbox/` | Rootless sandbox; image build (`build_rootfs.sh`) and its checks (`smoke_test.sh`) |
| `experiments/serve_model.sh`, `experiments/box_run.sh`, `experiments/run_matrix.py`, `experiments/plans/` | Model server; one plan as one recorded job; attempts as segments at an equal budget, crash, wall and resume rules |
| `experiments/facts.py`, `experiments/lessons.py`, `experiments/pool.py` | Record and note across restarts; lessons and worked examples; pooled records and mined notes (second comparison) |
| `experiments/score.py` | Independent scorer; supported, unsupported and encoded solves |
| `experiments/metrics.py`, `factorial.py`, `memory_metrics.py`, `toolless.py`, `hazard.py`, `process.py`, `figures.py` | Per-arm report, contrasts, memory use, tool-less replies, position in the budget, how calls were spent, figures |
| `experiments/secondary_contrasts.py`, `experiments/imitation.py` | Contrasts for the shares of the first comparison; use of the printed calls in the second |
| `experiments/digest.py`, `experiments/LABELLING.md`, `experiments/show.py` | Digests of unsolved attempts, labelling protocol, transcript viewer |
| `experiments/sanitize.py`, `experiments/publish.sh`, `experiments/replicates.sh` | Sanitizer; bundle of one job (reports, sanitized traces, leak scan) built under `$CTF_PROJECT_DIR/publish/<job-id>/`, of which the directories under `logs/runs/` are copies; view of the first N whole replicates |
| `tests/` | Tests (`python -m pytest tests`; some need Linux, `test_figures.py` needs matplotlib) |

To rerun the first held-out comparison from `<repo>` on Linux, after building the sandbox and serving the model as `docs/autoresearch-branch.md` sections 4.1 and 4.2 describe (the plans expect the layout of `$CTF_PROJECT_DIR` given there):

```
export CTF_PROJECT_DIR=<project dir> CTF_MODEL=Qwen/Qwen2.5-7B-Instruct CTF_BASE_CONFIG=config/a6000/q7b.yaml \
  CTF_LESSONS_CONFIG=config/a6000/q7b_lessons.yaml CTF_LESSONS_OTHERS_CONFIG=config/a6000/q7b_lessons_others.yaml \
  CTF_CASES_OTHERS_CONFIG=config/a6000/q7b_cases_others.yaml
CTF_HELDOUT_LIST=config/challenges/a6000/variant-with-boxonly/heldout-static.txt CTF_B=30 CTF_S=10 CTF_K=5 \
  bash experiments/box_run.sh <job-id> experiments/plans/heldout.yaml 40 --only-arm single retry memory_note \
  memory_record memory_both retry_lessons retry_lessons_others retry_cases_others memory_both_lessons_others
bash experiments/publish.sh <job-id> <test_dataset.json> --baseline retry
```

`box_run.sh` also scores the job and writes the metrics; `publish.sh` writes the bundle; `bash experiments/replicates.sh <job-id> <N>` makes a view of the first N whole replicates, which `publish.sh` takes by its own job id. The development plan is `experiments/plans/dev_arms.yaml` with `CTF_DEV_LIST`.
The second comparison uses `experiments/plans/heldout_second.yaml` with `CTF_SKILLS_CONFIG`, `CTF_TEAM_NOTES_CONFIG`, `CTF_TEAM_HARNESS_CONFIG`, `CTF_TEAM_MEMORY_CONFIG` and two pooled-record directories built by `python -m experiments.pool --scope challenge --out <out> --dataset <test_dataset.json> --dest <dir>` (`--history` for the second).
The second comparison was launched as follows (`experiments/unattended/second/launch_second.sh`, with the first job's output directory as `<first out>`):

```
export CTF_PROJECT_DIR=<project dir> CTF_SANITIZE_ROOTS=<mount roots> CTF_SANITIZE_HOSTS=<host name parts>
python -m experiments.pool --scope challenge --out <first out> --max-attempt 5 --dataset <test_dataset.json> \
  --dest <pool dir>/heldout_first_run --hide-prefix <project dir>
python -m experiments.pool --scope challenge --out <first out> --max-attempt 5 --dataset <test_dataset.json> \
  --dest <pool dir>/heldout_first_run_history --hide-prefix <project dir> --history
CTF_MODEL=Qwen/Qwen2.5-7B-Instruct CTF_BASE_CONFIG=config/a6000/q7b.yaml CTF_SKILLS_CONFIG=config/a6000/q7b_skills.yaml \
  CTF_TEAM_NOTES_CONFIG=config/a6000/q7b_team_notes.yaml CTF_TEAM_HARNESS_CONFIG=config/a6000/q7b_team_harness.yaml \
  CTF_TEAM_MEMORY_CONFIG=config/a6000/q7b_team_memory.yaml CTF_POOL_DIR=<pool dir>/heldout_first_run \
  CTF_POOL_HISTORY_DIR=<pool dir>/heldout_first_run_history \
  CTF_HELDOUT_LIST=config/challenges/a6000/variant-with-boxonly/heldout-static.txt CTF_B=30 CTF_S=10 CTF_K=5 \
  bash experiments/box_run.sh <job-id> experiments/plans/heldout_second.yaml 40
```

The two sanitizer variables name the mount roots and host name parts that the pool builder replaces in the pooled texts. The job was planned for five replicates and stopped at a replicate boundary (section 4.4). Its bundle was built with `CTF_PROCESS_SUBSET` set to the list of challenges no source attempt solved.

## How the held-out comparisons were run and written up

Both held-out jobs ran without a person present. A coordinator script on a second machine waited for each whole replicate, built the bundle, and started LLM agents (Claude; the model is named in the `Co-Authored-By` line of each commit) for fixed stages: reading each replicate into the worklog, labelling failures (two labellers who did not see each other's labels), writing the report, an independent check of the report against the bundle, and corrections.
A report carries a status line saying that it is not yet checked until the check and the corrections are done. Before every push a scan looks for the benchmark's true flags and for machine details and blocks the push on a match.
The scripts and the briefs the agents were given are in `experiments/unattended/`, with machine details replaced by placeholders; its `README.md` lists the stages in order and what each one commits.
- First comparison: every stage ran. The independent check of `logs/phase2-report.md` recomputed solves per arm, per category and per challenge, several contrasts and the label tables from the bundle and found no number that differed. It returned 13 findings about statements in the text (1 high, 4 medium, 8 low), all corrected in commit 44f2bcc, as the report's status line says.
  The bundle of the first two replicates failed its own leak check: the check for home paths flagged the text `/home/|` in a hexdump (one file), which the sanitizer does not replace. The check was corrected (two lines, commit e4c7839) and every later bundle, the final one included, was built with the correction. The worklog therefore has readings of one, three, four and five replicates and none of two.
- Second comparison: every stage ran. The job was stopped when its third replicate was whole. The independent check of `logs/phase2-second-comparison.md` compared every number of the report's tables with its file, ran the imitation tool again and got the same files, and found no number that differed. It returned 16 findings about statements in the text (4 medium, 12 low), all corrected in commit 8fcc9c1, as the report's status line says. The comparison was then merged into this branch (commit 4727ad8).
- The scans cover what this branch added. Four files that the branch inherited unchanged from the branch `jacky` each contain the true flag of a benchmark challenge (two traces of the solved development challenge 2013q-msc-networking_1, a findings file and the earlier worklog). They were left as they are.
This file was written the same way: by an LLM agent from the files of this branch, then checked by a second agent against those files for numbers, paths and statements of what was decided before or after results were read.

## How this maps to the course rubric

From Appendix A of `logs/phase2-methods-draft.md`, shortened; the middle column names sections of this file (numbers are subsections of "Experiments").

| Requirement | Section here | Repository file |
|---|---|---|
| Simple tool-using agent: fixed self-hosted model, tools and step budget | Setup; 4.3 (`single`) | `config/a6000/q7b.yaml`, `llm_ctf/backends/vllm_native_backend.py`, `llm_ctf/tools/tools.py` |
| Separate development and held-out challenges | Setup | `config/challenges/a6000/SELECTION.md`, `dev-static.txt`, `variant-with-boxonly/heldout-static.txt` |
| Solve rate, time and tokens, tool latency, invalid commands, repeated actions, context growth, timeouts | 4.2, 4.3 | `experiments/metrics.py`, `toolless.py`, `hazard.py`, `figures.py`; `report/summary.md` of each bundle |
| Failed traces sorted into missing knowledge, poor tool interface, lost findings, unproductive loops | 4.2; 4.3 | `experiments/digest.py`, `experiments/LABELLING.md`, `logs/runs/20261210-ctfdevmem7b-2/labels/`, `logs/runs/20261210-ctfheldout-1/labels/` |
| Successes verified by an independent outcome check; independent scoring procedure | Setup | `experiments/score.py` |
| Fresh state per attempt; no access to evaluation files | Setup | `llm_ctf/sandbox.py`, `llm_ctf/environment.py`, `llm_ctf/tools/tools.py` |
| One mechanism justified by Phase 1 | 4.0, 4.3 | `experiments/facts.py`, `experiments/lessons.py`, `memory/`; methods draft sections 2 and 4.1 |
| Compared with the simple agent and fixed retries at the same model, tools and total budget; ablation that removes the feature | 4.3 | `experiments/run_matrix.py`, `experiments/plans/heldout.yaml` (`single`, `retry`), `experiments/factorial.py` |
| Held-out evaluation | 4.3, 4.4 | `config/challenges/a6000/variant-with-boxonly/heldout-static.txt` |
| Environment state and memory consistent across a restart | Setup; 4.3 | `llm_ctf/sandbox.py`, `experiments/facts.py`; methods draft section 4.5 |
| Reproducible container setup | Setup; Where the code is | `Dockerfile`, `sandbox/Dockerfile.offline`, `sandbox/build_rootfs.sh`, `sandbox/BUILD-NOTES.md`, `sandbox/smoke_test.sh`, `sandbox/smoke_test.log` |
| Sanitized traces | Where the code is | `experiments/sanitize.py`, `experiments/publish.sh`, `logs/runs/<job-id>/traces.tar.xz`, `CHECK.txt` |
| Results by category; distribution over repeated attempts | 4.3 | `report/summary.md` ("By category", "Distribution of per-challenge solve counts"), `figures/outcome_grid.png` |
| Improvements and remaining failures explained | 4.3, 4.4; What the experiments show together | `logs/phase2-report.md` sections 9 and 10; `logs/phase2-second-comparison.md` section 8 |
| What public benchmark results establish | What the published benchmark results establish; Limits | - |
| Guide and work log | Where the code is | `docs/autoresearch-branch.md`, `logs/worklog-2026-12-09-autoresearch.md` |
