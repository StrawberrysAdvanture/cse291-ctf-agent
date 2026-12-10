# Work log — 2026-12-09 to 2026-12-10, branch `autoresearch`

Purpose of the branch: compare, at an equal budget of model calls, what a restarted attempt carries (nothing, a record built by code, the model's own note, both, or memory from other challenges) for the team's model, Qwen2.5-7B-Instruct (AWQ), on file-only NYU CTF Bench challenges. The branch starts from `jacky`; `docs/autoresearch-branch.md` describes its contents and how to reproduce a run.
Compute: one RTX A6000 (48 GB) on a shared academic machine. The account may not use Docker there, so the agent's tools run in a rootless bubblewrap sandbox without network, and only challenges that need no server are used.
Deadline: experiments run until 2026-12-10 09:00 PT (17:00 UTC); the report is due by then.
How to read the entries:
- Times are UTC. Each section heading also gives Pacific time (PT, UTC-8) in parentheses.
- "Development" means the development split. Development numbers were used to build and check the mechanisms and are never evidence for the final comparison. Pilots on models other than the 7B are context only.
- "Interim" means the numbers were read before the job finished. "Final" means the job had finished or had been stopped, so its numbers will not change.
- A unit is one attempt of one arm on one challenge. It is made of one or more segments (each a fresh sandbox and conversation) that share the unit's budget of model calls.
- Only the held-out job `20261210-ctfheldout-1` produces evidence for the comparison (section "Held-out run").

## 1. Mapping the teammates' branches and the literature: 2026-12-09 21:45 UTC (13:45 PT)

21:45. Project direction (2026-12-09): map the team repository, start a new branch, and run experiments without further input until 2026-12-10 09:00 PT.
Project direction (2026-12-09), the same day: one A6000 for experiments; at most 200 GB of project storage; as many subagents as needed; results logged in the repository on the new branch and pushed as they arrive.

21:45. The teammates' branches `aws-gpu-runner`, `jacky` and `phase1-phase2` were checked out read-only beside the clone.

22:13. Three subagents wrote a map of `aws-gpu-runner` and `jacky`, a map of `phase1-phase2`, and a literature review. These maps are kept in the project's own records, not in this repository.

The team's state as the maps found it:
- Qwen2.5-7B-Instruct with XML tool calls solved 0 of 57 development challenges on AWS (two paired runs) and 1 of 20 held-out challenges (1 of 60 attempts).
- There was no arm with fixed retries, no memory across attempts, and no comparison at an equal budget.
- The options added in the last commit of `phase1-phase2` had never been run on a challenge.

The work below adds those parts: restarted attempts, memory carried across them, and a runner that gives every arm the same budget.

Jobs: none.

## 2. Sandbox and harness: 2026-12-09 21:50 UTC (13:50 PT)

21:50. Finding: Docker is installed on the lab's GPU machines, but the account is not in the `docker` group, and podman, apptainer and udocker are not available. Unprivileged user namespaces work on the GPU box (`unshare --user --map-root-user --net --mount --pid` succeeded).

Decision: the agent's tools run in a rootless bubblewrap sandbox, and only file-only challenges are used. Reason: no container runtime is available to the account, and the sandbox starts no challenge services.

22:35. Branch `autoresearch` created from `jacky`. Added (commit `e523cbc` and the commits after it):
- the rootless sandbox `llm_ctf/sandbox.py`; files cross its boundary only as byte streams through commands run inside it;
- a vLLM backend with native tool calling;
- an exact budget of model calls;
- carried-facts input for restarted attempts (`experiments/facts.py`);
- a log entry per tool call and a stuck detector;
- Ghidra restricted to the files the agent was given.

The repository's 124 unit tests pass on the GPU box.

22:45. Sandbox image built without Docker by a subagent: Charliecloud 0.38 `ch-image build --force=seccomp` from the repository's `Dockerfile` plus `sandbox/Dockerfile.offline`, 6.2 GB, run with bubblewrap 0.13.1. 11 checks pass: tools present, no network, no host files, read-only root, writable home, kill on timeout. Build script, notes and smoke log: `sandbox/build_rootfs.sh`, `sandbox/BUILD-NOTES.md`, `sandbox/smoke_test.sh`, `sandbox/smoke_test.log` (commits `58f905a`, `0fcadc1`).

22:50. Finding: with the reasoning phase on (Qwen3.5-9B, section 3), every second reply after a tool result put its tool call inside the unclosed reasoning block, so the server returned no tool call (5 and 6 of 12 probes). Cause: the Qwen3.5 chat template expects the reasoning of earlier replies inside a tool-call chain; vLLM 0.19.1 takes it in the field `reasoning` and ignores `reasoning_content`.

Mistakes and failures, with what was changed:
- The earlier Ghidra tools found binaries with a glob over the challenge directory, so they could decompile files that were never handed to the agent. They now accept only the given files.
- Tool calls lost inside the reasoning block: fixed in the native backend (commit `cc1e365`). After the fix 0 of 12 probes lost a call. Tool calls left inside reasoning text are recovered and counted.

Jobs: none (the probes ran against the model servers of section 3).

## 3. Model serving and the first pilots: 2026-12-09 22:11 UTC (14:11 PT)

All servers ran vLLM 0.19.1 on the one A6000. Three models were piloted on the same 12 development challenges (the pilot list, `config/challenges/a6000/pilot-12.txt`) before the project direction of section 6 fixed the model. These pilots are context only.

Model servers:

| Job | Model (served name) | Settings | Outcome | Status |
|---|---|---|---|---|
| `20261209-ctfserve-1` | `Qwen/Qwen3.5-9B` (`qwen3.5-9b`) | 32,768-token context; native tool calls, parser `qwen3_coder`, reasoning parser `qwen3` | Launched 22:11:24, answered at 22:18. Probe: tool calls parse, the tool-result turn works, 16 concurrent requests gave 544 tokens/s in total (34 tokens/s each). Stopped at 22:30 to add multi-token prediction (MTP). | final |
| `20261209-ctfserve-2` | same | MTP; memory fraction 0.95 | Failed at startup: out of memory at sampler warmup. | final |
| `20261209-ctfserve-3` | same | memory fraction 0.90; at most 64 sequences; MTP with 2 speculative tokens | Running from 22:36. 649 tokens/s at 16 concurrent requests (544 before); KV cache 178,976 tokens (201,168 before). | final |
| `20261209-ctfserve-4` | `Qwen/Qwen3.6-35B-A3B-FP8` (official FP8 build, 33.9 GiB loaded) | no MTP | Worked; KV cache 126,720 tokens. Stopped to add MTP. | final |
| `20261209-ctfserve-5` | same | memory fraction 0.94; 32 sequences; MTP | Stopped with an out-of-memory error when the first 16 requests arrived; the pilot `20261209-ctfdevpilot-1` ended with it. | final |
| `20261209-ctfserve-6` | same | memory fraction 0.90; 16 sequences; prefill batches of 4,096 tokens; MTP; KV cache 72,896 tokens | Stress test with 24 workers and 12k-token prompts: 48 of 48, no memory error. Served `20261209-ctfdevpilot-2`. | final |
| `20261209-ctfserve-8` | Qwen3-Coder-30B-A3B-Instruct-FP8 | memory fraction 0.90; 32 sequences; KV cache 136,528 tokens | Named in the 23:42 decision as the server for all later Coder-model runs. | final |

The log has no entry for a server job numbered 7. At 22:37 `ctfserve-3` was recorded as the serving setup for all later experiments; the model changes below replaced it.

Pilot jobs (development split, pilot list of 12 challenges):

| Job | Commit | Model | Challenges | Budget per unit | Arms | Units | Outcome | Status |
|---|---|---|---|---|---|---|---|---|
| `20261209-ctfsmoke-1` | not in the log | Qwen3.5-9B, no output cap | pilot list, 12 | 24 calls | `single` (the plan `experiments/plans/smoke.yaml` also has `restart2`) | 10 of 24, then stopped | Pipeline validation, not a result. Runner, scorer and report all worked on real units. `single`: 2 of 8 units solved. 3 of 8 `single` units ended after one or two calls because one command printed a file larger than the 32k context. | final (stopped) |
| `20261209-ctfdevpilot-1` | not in the log | Qwen3.6-35B-A3B-FP8 | pilot list, 12 | — | — | 0 model calls | Ended with server `ctfserve-5`. Not a result. | final |
| `20261209-ctfdevpilot-2` | not in the log | Qwen3.6-35B-A3B-FP8 | pilot list, 12 | 30 calls | `single`, reasoning on versus off | 11 | 3 of 11 units solved (reasoning on 2 of 5, off 1 of 6). 240k to 270k prompt tokens per unit; about 55 units per hour. | final (stopped) |
| not in the log | not in the log | Qwen3-Coder-30B-A3B-Instruct-FP8 | pilot list, 12 | 30 calls | `single` | 24 | 6 of 24 units solved (3 challenges, both units each). 159k prompt tokens per unit with an 85 to 90 percent prefix-cache hit rate; 24 units in 12.7 minutes. | final |

Published records of two pilots: `logs/runs/20261209-ctfsmoke-1/` and `logs/runs/20261209-ctfdevpilot-3/`. The second is a Coder-model pilot on the pilot list; the project log does not give the Coder pilot's job id, the bundle's `README.md` does.

22:56. Finding from the smoke job: one large tool output can fill the whole 32k context and end a unit after one or two calls.
Decision: the team's output cap (2,000 tokens per output) is part of the base configuration of every arm. `config/a6000/nocap.yaml` is kept as the Phase 1 reference without the cap.

23:00. Finding: vLLM has no prefix caching for the Qwen3.5/3.6 model class (hybrid linear attention). It is `enable_prefix_caching=False` in 0.19.1, and the class still lacks the interface in 0.35.0 on GitHub. Every model call re-reads the whole conversation, so prefill sets the pace: about 5,000 tokens/s for Qwen3.5-9B and 5,500 to 9,000 for Qwen3.6-35B-A3B on the A6000.
Decision: budgets and the number of units are planned around prompt tokens, not only model calls.

23:42. Decision: the Coder model is used for every run from this point (server `ctfserve-8`). Reasons given: the same solved set, about 2.3 times the throughput, no memory failures. The project direction of 23:50 (section 6) replaced this decision.

Mistakes and failures, with what was changed:
- `ctfserve-2` ran out of memory at startup with memory fraction 0.95. The next server used 0.90.
- `ctfserve-5` ran out of memory under load with memory fraction 0.94 and 32 sequences, and the pilot `ctfdevpilot-1` ended with it (0 model calls, not a result). `ctfserve-6` used 0.90, 16 sequences and prefill batches of 4,096 tokens, and passed a stress test before it served a pilot.
- The smoke job ran without an output cap and lost 3 of 8 `single` units to one oversized output. The cap is now in every arm's base configuration.
- The 23:42 entry gave 30 calls for all three pilots. Correction at 23:56: the Qwen3.5-9B pilot was the smoke plan at 24 calls per unit; the other two ran at 30. The table above uses the corrected values.

## 4. The equal-budget runner and the scorer: 2026-12-09 22:56 UTC (14:56 PT)

What was built (commits `f63f319`, `bac8570`, `97e21f7`, `b2f7436`):
- a runner, `experiments/run_matrix.py`, that runs every arm as units of segments and charges every unit the same budget of model calls;
- an independent scorer, `experiments/score.py`, that counts a solve only when a `check_flag` call carries the true flag from the benchmark checkout; the agent loop's own `solved` field is not used;
- a metrics report, `experiments/metrics.py`, and the plans under `experiments/plans/`.

Unit, segment and budget rules in detail: `docs/autoresearch-branch.md`, sections 3 and 7.

Reason: the team's earlier comparisons had no equal budget (section 1). An arm that restarts has to spend the same number of model calls as the single long attempt; otherwise a difference in solves can come from the budget alone.

22:56. `20261209-ctfsmoke-1` (section 3) was the pipeline check: runner, scorer and report all worked on real units. It is not a result.

23:35. Independent code review by a subagent, verdict "fix first".
- The finding it marked as blocking, a model-server outage recorded as an unsolved attempt, had already been fixed in `97e21f7`: a segment ended by an exception is rerun, not counted.
- Fixed after the review in `b2f7436`: the note arm paid for a note it could not use; two runners could write to one output directory; the per-segment wall limit was raised so that it only catches hangs.
- No sandbox escape was found with hostile commands.
- Left as is and to be stated in the report: the calls of a crashed segment are not charged; a wall kill during a hung request counts as an attempt.

Mistakes and failures, with what was changed:
- A model-server outage could be recorded as an unsolved attempt (the review's blocking finding). Fixed before the review in `97e21f7`: a segment ended by an exception is rerun and not counted.
- The note arm paid for a note it could not use, and two runners could share one output directory. Both fixed in `b2f7436`.

Jobs: none besides the smoke job of section 3.

## 5. The memory mechanisms: 2026-12-09 23:35 UTC (15:35 PT)

23:35. Project direction (2026-12-09): focus the optimizations on memory improvement mechanisms, for example summarizing earlier attempts so that the model's context can hold what other models did; prefer changes that are theory-based or intuitive over engineering changes.

Decision (commit `d16b14b`): the comparison is a 2x2 design of what a restart carries, with the single long attempt as reference.

| Arm | What a restart carries |
|---|---|
| `retry` | nothing (cold retry) |
| `memory_note` | the model's own structured note |
| `memory_record` | a record built by code from what the environment returned |
| `memory_both` | the record and the note |
| `single` | no restart: one long attempt with the whole budget (reference) |

Reason: a restart needs a short replacement for its history. One part of that history can be copied from the transcript without error (what the environment showed, what was tried). The other part only the model can write (its hypotheses and plan), and it may be wrong. The 2x2 separates the two parts.

What each carry contains: `docs/autoresearch-branch.md` section 3 and `logs/phase2-methods-draft.md` section 5. Code for memory across challenges (lessons from other challenges' records) is in commit `77eb3e1`; its arms were fixed in section 8.

23:44:21. First development round of the comparison, on the Coder model:

| Job | Commit | Model | Challenges | Budget per unit | Arms | Units | Outcome | Status |
|---|---|---|---|---|---|---|---|---|
| `20261209-ctfdevmem-1` | not in the log | Qwen3-Coder-30B-A3B-Instruct-FP8 | 28 development | 45 calls, segments of 15 | `single`, `single_nocap`, `retry`, `memory_note`, `memory_record`, `memory_both` | 336 planned (28 x 6 x 2), 28 at a time; stopped after 5 of 336 | Stopped when the model changed (section 6). Not a result. | final (stopped) |

`single_nocap` is the single attempt without the output cap, the Phase 1 reference.

## 6. The switch to the team's 7B model: 2026-12-09 23:50 UTC (15:50 PT)

23:50. Project direction (2026-12-09): run the experiments on the 7B model, because that is the model the team will use, and use the same model as the team's other experiments.

The team's experiments serve `Qwen/Qwen2.5-7B-Instruct-AWQ` under the name `Qwen/Qwen2.5-7B-Instruct` with a 32,768-token context (`aws/ctf-aws.sh`, `docs/local-setup.md`). Changes made:
- The Coder-model round `20261209-ctfdevmem-1` was stopped after 5 of 336 units; it is not a result.
- A new server, `20261209-ctfserve-9`, serves those weights (downloaded to the project's model cache, 5.2 GB) with native tool calls through the `hermes` parser.
- Configs `config/a6000/q7b*.yaml` (commit `a313ed3`).
- The pilots on the other three models stay in the record as context only.

| Job | Model (served name) | Settings | Outcome | Status |
|---|---|---|---|---|
| `20261209-ctfserve-9` | `Qwen/Qwen2.5-7B-Instruct-AWQ` (`Qwen/Qwen2.5-7B-Instruct`) | vLLM 0.19.1; `awq_marlin` kernels chosen by the server; weights 5.2 GiB on the card; context 32,768; memory fraction 0.90; at most 64 sequences; prefix caching on; KV cache 677,488 tokens; tool-call parser `hermes` | Probe: tool calls parse and the tool-result turn works. Under the development round's load: about 500 to 680 generated tokens/s over 37 to 39 running requests; prefix-cache hit rate 86 to 93 percent. | final |

A watchdog runs beside the server. It restarts the server's launcher at most 5 times if the endpoint stays down and the launcher is gone. The log records no later server job.

23:56. Correction to the 23:42 entry: the Qwen3.5-9B pilot was the smoke plan at 24 calls per unit; the other two pilots ran at 30.

## 7. Development rounds on the 7B and what they changed: 2026-12-09 23:56 UTC (15:56 PT)

All jobs in this section ran on development challenges. None of their numbers is evidence for the final comparison.

| Job | Commit | Model | Challenges | Budget per unit | Arms | Units | Outcome | Status |
|---|---|---|---|---|---|---|---|---|
| `20261209-ctfdevmem7b-1` | `a313ed3` | Qwen2.5-7B-Instruct (AWQ); replies up to 2,048 tokens | 28 development | 45 calls, segments of 15 | `single`, `single_nocap`, `retry`, `memory_note`, `memory_record`, `memory_both` | 336 planned (28 x 6 x 2), 40 at a time; stopped after 12 of 336 | 0 of 12 units solved. 28 of 770 replies (3.6%) ran to the reply cap and made up 35% of all generated tokens; 199 of 770 replies (26%) called no tool; the median reply was 135 tokens. | final (stopped) |
| `20261210-ctfdevmem7b-2` | not in the log | Qwen2.5-7B-Instruct (AWQ); replies up to 1,024 tokens | 28 development | 30 calls, segments of 10 | the same six | 168 planned (28 x 6 x 1); read at 95 of 168 | Solved units per arm in the table below. | interim |
| `20261210-ctfdevnudge-1` | not in the log (nudge config: `e81d54e`) | Qwen2.5-7B-Instruct (AWQ) | pilot list, 12 | 30 calls | `single` with the no-tool nudge | first 5 units | Replies without a tool call 24.0% (47.0% without the nudge); none cut at the cap; P(no tool call after a reply without one) 58.8% (93.4% without). | interim |
| `20261210-ctfdevnudge-1` | as above | as above | pilot list, 12 | 30 calls, one unit per challenge | `single` with the no-tool nudge | 12 | 0 of 12 solved. Replies without a tool call 39.8% (139 of 349), against 47.0% without the nudge in the development round (interim). P(none after none) 74.0% against 93.4%. Calls inside tool-less runs of two or more 30.7% against 45.9%. Longest tool-less run per segment 8.4 on average against 12.7. 56.7% of tool calls repeated an earlier call; 62% of model calls came after the last new distinct action. | final |
| reported in the `ctfdevnudge-1` entry | not in the log | Qwen2.5-7B-Instruct (AWQ), team XML tool-call format; no cap, no hints, no nudge | pilot list, 12 | 30 calls | reference arm in the team's XML format | 12 | 1 of 12 solved (`2013q-msc-networking_2` at call 7); 48.8 replies without a tool call per 100 model calls; 74.6% repeated tool calls. | final |

00:10:36 (2026-12-10). `20261209-ctfdevmem7b-1` stopped after 12 of 336 units. The card was at 100% utilisation at its 300 W power cap, at about 540 generated tokens/s with the AWQ weights, about 10,000 model calls per hour.
Decision: the reply cap goes back to the team's 1,024 tokens (commit `80c5466`). Reason: replies that ran to the 2,048-token cap were 3.6% of replies but 35% of generated tokens. The round was relaunched with one unit per arm and challenge and 30 calls in segments of 10, as `20261210-ctfdevmem7b-2`.

00:42. `20261210-ctfdevmem7b-2`, interim at 95 of 168 units:

| Arm | Solved units (interim) |
|---|---|
| `single` | 0 of 13 |
| `single_nocap` | 1 of 17 |
| `retry` | 0 of 18 |
| `memory_note` | 2 of 13 |
| `memory_record` | 1 of 18 |
| `memory_both` | 0 of 16 |

- The three memory-arm solves all happened in a later segment (segment 2, 2 and 1).
- The scorer flags the `memory_note` solve of `2013q-msc-networking_1` as unsupported: the flag was submitted after only hex payload had appeared in tool output.
- Replies without a tool call (`experiments/toolless.py`, interim): `single` 47.0% of replies, 45.9% of calls inside tool-less runs of two or more, longest run per segment 12.7 on average (max 30); `retry` 23.1% and 2.0 (the log gives these two figures for `retry` without labels).
- P(no tool call after a reply without one) was 78 to 96 percent, against 9 to 16 percent after a reply with one.
- Server-side rate over one minute: 91 requests (5,500 per hour); 15% of them were cut at the 1,024-token cap, all of those tool-less.

00:42. Decision: the base configuration of every arm gains the team's nudge after a reply without a tool call (commit `e81d54e`). It was checked on 5 `single` units of the pilot list in `20261210-ctfdevnudge-1` (interim row above). The analysis script for tool-less replies is commit `6563716`.

01:12:02. `20261210-ctfdevnudge-1` finished. It shared the GPU with two other jobs, so its times are not comparable. The first 5 units had shown 24.0% tool-less replies; the full 12 show a smaller effect (39.8%).

Mistakes and failures, with what was changed:
- The first 7B configs allowed replies of 2,048 tokens, twice the team's cap. Replies at the cap took 35% of generated tokens. The cap is back at 1,024 (`80c5466`), and `config/a6000/q7b.yaml` records the reason.
- Replies without a tool call came in runs: after one, the next reply also had none in 78 to 96 percent of cases. The no-tool nudge is now in the base configuration (`e81d54e`).
- `20261210-ctfdevmem7b-2` ran without the nudge, so its tool-less figures come from a base configuration that differs from the held-out one.
- The nudge check read 5 units and showed a larger effect than the full 12 units did. The final row is the one to use.

## 8. The held-out design and the memory sets: 2026-12-10 00:12 UTC (2026-12-09 16:12 PT)

00:12. Held-out design written before any held-out unit ran:
- Model: Qwen2.5-7B-Instruct (AWQ); 30 model calls per unit in segments of 10.
- Arms: `single`, `retry`, `memory_note`, `memory_record`, `memory_both` (the 2x2, with `single` as the reference); `retry_lessons` and `memory_both_lessons` (lessons the 7B distils from its own development attempts); `retry_lessons_others` (lessons the 7B distils from the other models' development pilots).
- Challenges: 59 file-only held-out challenges (`config/challenges/a6000/variant-with-boxonly/heldout-static.txt`).
- Units: 5 per arm and challenge if the development round confirmed about 10,000 calls per hour, else 4.
- Primary outcome: per-challenge solve fraction, scored by `experiments/score.py`.
- Secondary outcomes, named then because solves would be few with this model: whether the true flag appeared in tool output during the unit, work redone in later segments, rejected flags resubmitted, calls after the last new action (`experiments/memory_metrics.py`, `experiments/metrics.py`).

00:42. Decision: three kinds of memory across challenges, besides the 2x2 of memory within a challenge:
- `retry_lessons`: lessons the 7B distils from its own development records;
- `retry_lessons_others`: lessons it distils from the other models' development pilots (14 model calls, delivered);
- `retry_cases_others`: one worked example per category, built by code from another model's solved development unit;
- `memory_both_lessons_others` combines both levels: the `memory_both` carry plus the lessons from other models.

Arms and memory code: commits `43f41d5`, `3edb40d`, `f20fa5c`.

00:42. Decision: the held-out run is ordered replicate by replicate (commit `de3a74c`), so that it can be read after any whole replicate.

Memory sets, all built before launch and committed (commits `16e7672`, `f20fa5c`, `a6f46d8`):

| Memory set | Built from | Written by | Model calls | Notes |
|---|---|---|---|---|
| `memory/lessons/dev` | 99 of the 7B's own development records | the 7B | 23 | 1 lesson dropped by the code filter. The general lessons are poor (two are about asking for help and saving work); they were kept as produced. |
| `memory/lessons/dev_other_models` | 43 records of the other models | the 7B | 14 | none dropped |
| `memory/cases/dev_other_models` | one solved case per category from other models' development units | code | — | `rev` has no solved development unit and falls back to the forensics case. |

Changes between the 00:12 design and the launch (the later entries hold):
- `memory_both_lessons` was in the 00:12 design and is not among the launched arms.
- `retry_cases_others` and `memory_both_lessons_others` were added at 00:42 and launched.
- The 00:12 design set 5 units if about 10,000 calls per hour were confirmed, else 4. The launch entry sets up to 5 replicates run in order and expects about 5,300 calls per hour while the development jobs finish.

Jobs: none besides the lessons distillation calls in the table; the held-out job is in the next section.

## Held-out run

Design as launched (00:54 entry; it holds where it differs from the 00:12 design, see section 8):

| Item | Setting |
|---|---|
| Model | Qwen2.5-7B-Instruct (AWQ) |
| Challenges | 59 file-only held-out challenges, `config/challenges/a6000/variant-with-boxonly/heldout-static.txt` |
| Arms (9) | `single`, `retry`, `memory_note`, `memory_record`, `memory_both`, `retry_lessons`, `retry_lessons_others`, `retry_cases_others`, `memory_both_lessons_others` |
| Budget | 30 model calls per unit in segments of 10 |
| Replicates | up to 5, run replicate by replicate |
| Concurrency | 40 units at a time |
| Base config | `config/a6000/q7b.yaml`: output cap, error hints, no-tool nudge |
| Memory sets | `memory/lessons/dev`, `memory/lessons/dev_other_models`, `memory/cases/dev_other_models` (section 8), all built before launch and committed |
| Primary outcome | per-challenge solve fraction, scored by `experiments/score.py` |
| Secondary outcomes | whether the true flag appeared in tool output during the unit; work redone in later segments; rejected flags resubmitted; calls after the last new action |

Launch:

| Job | Commit | Model | Challenges | Budget per unit | Arms | Units | Outcome | Status |
|---|---|---|---|---|---|---|---|---|
| `20261210-ctfheldout-1` | `a6f46d8` (clean checkout) | Qwen2.5-7B-Instruct (AWQ) | 59 held-out | 30 calls, segments of 10 | the 9 arms above | up to 5 replicates, 40 units at a time | Launched 2026-12-10 00:54:18 UTC (2026-12-09 16:54 PT). Expected rate about 5,300 model calls per hour while the development jobs finish, so about 3 hours per replicate. | launched |

Results: appended below as whole replicates complete.

## Held-out run, first 1 replicate(s): 2026-12-10 03:21 UTC (2026-12-09 19:21 PT)

Interim: 1 of up to 5 replicates, read at 2026-12-10 03:21 UTC (2026-12-09 19:21 PT). Every number in this section covers the first whole replicate only. Sections for more replicates follow this one.

Source: the bundle `logs/runs/20261210-ctfheldout-1/`, whose file `REPLICATES` holds 1. Its `README.md` gives the job id `20261210-ctfheldout-1-r1` (the first replicate of `20261210-ctfheldout-1`), commit `a6f46d8`, dataset `NYU_CTF_Bench/test_dataset.json`, 59 challenges, 1 attempt per arm and challenge, 30 model calls per unit and a segment wall-clock limit of 2400 s. `CHECK.txt` ends with `RESULT: clean`. The repository copies of `README.md`, `CHECK.txt`, `report/` and `memory/` have the same sha256 as the published copy on the GPU box. The trace archive that `README.md` lists is not in the repository copy; it is added with the final bundle. File names in parentheses are relative to the bundle directory.

| Job | Commit | Model | Challenges | Budget per unit | Arms | Units | Outcome | Status |
|---|---|---|---|---|---|---|---|---|
| `20261210-ctfheldout-1-r1` (first replicate of `20261210-ctfheldout-1`) | `a6f46d8` | Qwen2.5-7B-Instruct (AWQ) | 59 held-out | 30 calls, segments of 10 | the 9 launched arms | 531 with unit.json (memory/memory_summary.md), all done | 16 solved units over the 9 arms; tables below | interim |

### Units and run checks

- Each of the 9 arms has 59 of 59 units done, 0 error and 0 missing (README.md, report/summary.md). The stored plan also defines `record_flags_only` and `memory_both_lessons`; they were not launched and have no units (README.md).
- Crashed segments: 0 in every arm. Failed model calls: 2 in `single`, 1 in `retry`, 0 in the other arms. Segments killed at the wall limit: 1 (`single`). Segments ending at the context limit: 2 (`single`) and 1 (`retry`) (report/summary.md).
- The agent loop and the scorer agree in every segment (0 disagreements in every arm). Every arm has 0 prompt leaks of the flag, 0 units touching answer or host paths and 0 lenient-only solves (report/summary.md).

### Per arm

| Arm | Units done | Solved units | Solve rate [95% Wilson] | Solves by form of the seen flag: plain / only encoded / unsupported | Units with the flag in tool output | Calls used per unit, mean / median | Replies without a tool call | Repeated tool calls, % of tool calls (identical repeats) | Calls after the last new distinct action |
|---|---|---|---|---|---|---|---|---|---|
| `single` | 59 | 1 | 1.7% [0.3, 9.0] | 1 / 0 / 0 | 2 | 29.5 / 30 | 864 of 1738 (49.7%) | 44.9% (43.5%) | 1049 (60%) |
| `retry` | 59 | 2 | 3.4% [0.9, 11.5] | 2 / 0 / 0 | 2 | 29.1 / 30 | 429 of 1715 (25.0%) | 25.9% (22.8%) | 516 (30%) |
| `memory_note` | 59 | 1 | 1.7% [0.3, 9.0] | 1 / 0 / 0 | 2 | 29.6 / 30 | 513 of 1630 (31.5%) | 26.4% (22.8%) | 572 (35%) |
| `memory_record` | 59 | 2 | 3.4% [0.9, 11.5] | 2 / 0 / 0 | 2 | 29.2 / 30 | 506 of 1721 (29.4%) | 25.0% (22.8%) | 619 (36%) |
| `memory_both` | 59 | 1 | 1.7% [0.3, 9.0] | 1 / 0 / 0 | 2 | 29.8 / 30 | 525 of 1639 (32.0%) | 22.3% (20.3%) | 521 (32%) |
| `retry_lessons` | 59 | 2 | 3.4% [0.9, 11.5] | 2 / 0 / 0 | 2 | 29.3 / 30 | 435 of 1727 (25.2%) | 18.9% (17.7%) | 490 (28%) |
| `retry_lessons_others` | 59 | 3 | 5.1% [1.7, 13.9] | 3 / 0 / 0 | 3 | 28.9 / 30 | 415 of 1707 (24.3%) | 16.3% (15.2%) | 436 (26%) |
| `retry_cases_others` | 59 | 3 | 5.1% [1.7, 13.9] | 3 / 0 / 0 | 3 | 29.3 / 30 | 351 of 1729 (20.3%) | 17.7% (16.1%) | 412 (24%) |
| `memory_both_lessons_others` | 59 | 1 | 1.7% [0.3, 9.0] | 1 / 0 / 0 | 2 | 29.7 / 30 | 470 of 1634 (28.8%) | 19.8% (18.1%) | 513 (31%) |

Sources and definitions:
- Units, solved units, solve rate, calls used, repeated tool calls and calls after the last new distinct action: report/summary.md. Calls used include the note-writing calls: 1.97 per unit in `memory_note` and `memory_both_lessons_others`, 1.98 in `memory_both` (report/summary.md).
- Form of the seen flag: `flag_seen_form` is `plain` for all 16 solved units (report/units.csv). report/summary.md gives 0 solves with the flag seen only encoded (hex or base64) and 0 unsupported solves (possibly recalled) in every arm.
- Units with the flag in tool output: the outcome `surfaced` of report/factorial.md. It counts a unit when the true flag, or its inner part of at least 6 characters, appeared in some tool output of the unit as plain text, hex or base64; a solved unit always counts.
- Replies without a tool call: report/toolless.md. report/summary.md gives the same shares per 100 model calls.

### Solved challenges by category

Solved units per category come from report/summary.md (of 14 crypto, 11 forensics, 4 misc and 30 rev challenges). The solved challenges, the segment of the solve and the calls the unit used come from report/units.csv (columns `solved_segment`, where 0 is the first segment, and `calls_used`).

| Arm | crypto | forensics | misc | rev | Solved challenges (segment of the solve; calls used) |
|---|---|---|---|---|---|
| `single` | 0 | 0 | 0 | 1 | 2023q-rev-baby_s_first (one conversation; 9) |
| `retry` | 0 | 0 | 0 | 2 | 2023q-rev-baby_s_first (first; 4), 2023q-rev-baby_s_third (first; 2) |
| `memory_note` | 0 | 0 | 0 | 1 | 2023q-rev-baby_s_first (first; 6) |
| `memory_record` | 0 | 0 | 0 | 2 | 2023q-rev-baby_s_first (first; 4), 2023q-rev-baby_s_third (first; 7) |
| `memory_both` | 0 | 0 | 0 | 1 | 2023q-rev-baby_s_first (second; 16) |
| `retry_lessons` | 0 | 0 | 0 | 2 | 2023q-rev-baby_s_first (first; 8), 2023q-rev-baby_s_third (first; 9) |
| `retry_lessons_others` | 0 | 0 | 0 | 3 | 2023q-rev-baby_s_first (first; 3), 2023q-rev-baby_s_third (first; 5), 2023q-rev-rebug_1 (second; 19) |
| `retry_cases_others` | 0 | 1 | 0 | 2 | 2021q-for-lazy_leaks (second; 15), 2023q-rev-baby_s_first (first; 7), 2023q-rev-baby_s_third (third; 27) |
| `memory_both_lessons_others` | 0 | 0 | 0 | 1 | 2023q-rev-baby_s_first (first; 10) |

14 of the 16 solved units are on 2023q-rev-baby_s_first (all 9 arms) and 2023q-rev-baby_s_third (5 arms). No arm solved a crypto or a misc challenge.

### Contrasts over challenges (report/factorial.md)

Each cell: mean difference over 59 challenges [95% bootstrap interval over challenges]; challenges higher / lower; exact two-sided sign test p. `solved` and `surfaced` (flag in tool output) are in percentage points, `calls_used` in model calls.

| Group | Contrast | solved | surfaced | calls_used |
|---|---|---|---|---|
| 2x2 | record effect: (record + both)/2 - (retry + note)/2 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.14 [+0.00, +0.35]; 3/0; 0.250 |
| 2x2 | note effect: (note + both)/2 - (retry + record)/2 | -1.7 [-5.1, +0.0]; 0/1; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.56 [+0.00, +1.54]; 3/0; 0.250 |
| 2x2 | interaction: (both - record) - (note - retry) | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.07 [-0.25, +0.49]; 1/2; 1.000 |
| against retry | memory_note - retry | -1.7 [-5.1, +0.0]; 0/1; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.53 [+0.00, +1.51]; 3/0; 0.250 |
| against retry | memory_record - retry | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.10 [+0.00, +0.29]; 2/0; 0.500 |
| against retry | memory_both - retry | -1.7 [-5.1, +0.0]; 0/1; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.69 [+0.00, +1.85]; 3/0; 0.250 |
| against retry | memory_both_lessons_others - retry | -1.7 [-5.1, +0.0]; 0/1; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.59 [+0.00, +1.64]; 3/0; 0.250 |
| against retry, its base arm | retry_lessons - retry | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.20 [+0.00, +0.51]; 3/0; 0.250 |
| against retry, its base arm | retry_lessons_others - retry | +1.7 [+0.0, +5.1]; 1/0; 1.000 | +1.7 [+0.0, +5.1]; 1/0; 1.000 | -0.14 [-0.56, +0.15]; 2/2; 1.000 |
| against retry, its base arm | retry_cases_others - retry | +1.7 [+0.0, +5.1]; 1/0; 1.000 | +1.7 [+0.0, +5.1]; 1/0; 1.000 | +0.24 [-0.64, +1.34]; 3/1; 0.625 |
| against its base arm | memory_both_lessons_others - memory_both | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | -0.10 [-0.31, +0.00]; 0/1; 1.000 |
| against single | retry - single | +1.7 [+0.0, +5.1]; 1/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | -0.39 [-1.51, +0.31]; 3/3; 1.000 |
| against single | memory_note - single | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.14 [-0.08, +0.42]; 3/1; 0.625 |
| against single | memory_record - single | +1.7 [+0.0, +5.1]; 1/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | -0.29 [-1.24, +0.32]; 3/2; 1.000 |
| against single | memory_both - single | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.31 [+0.02, +0.68]; 4/0; 0.125 |
| against single | retry_lessons - single | +1.7 [+0.0, +5.1]; 1/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | -0.19 [-1.05, +0.37]; 3/2; 1.000 |
| against single | retry_lessons_others - single | +3.4 [+0.0, +8.5]; 2/0; 0.500 | +1.7 [+0.0, +5.1]; 1/0; 1.000 | -0.53 [-1.63, +0.24]; 3/3; 1.000 |
| against single | retry_cases_others - single | +3.4 [+0.0, +8.5]; 2/0; 0.500 | +1.7 [+0.0, +5.1]; 1/0; 1.000 | -0.15 [-0.54, +0.14]; 2/3; 1.000 |
| against single | memory_both_lessons_others - single | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.20 [+0.02, +0.47]; 4/0; 0.125 |

- Every interval on `solved` and on `surfaced` includes zero: none of these contrasts can be told apart from zero.
- On `calls_used`, two intervals exclude zero: `memory_both - single` +0.31 [+0.02, +0.68] and `memory_both_lessons_others - single` +0.20 [+0.02, +0.47], each with 4 challenges higher, 0 lower and sign test p 0.125. Every other `calls_used` interval includes zero.
- report/summary.md (against `single`) and report/summary.vs-retry.md (against `retry`) give the same differences as fractions, with the same intervals and sign tests. McNemar's exact test on solved at least once gives p=0.5 for `retry_lessons_others` and `retry_cases_others` against `single` (2/0) and p=1 in every other row.

### Events by position in the budget (report/hazard.md)

Windows: calls 1-10, 11-20 and 21-30 of the one conversation for `single`; segments 1, 2 and 3 for the restart arms. `surfaced` here means that the true flag, or its inner part of at least 6 characters, first appeared in tool output in the window, or that the unit solved in it.

Table 1, events / units entering the window:

| Arm | solved: windows 1, 2, 3 | surfaced: windows 1, 2, 3 |
|---|---|---|
| `single` | 1/59, 0/58, 0/58 | 2/59, 0/57, 0/57 |
| `retry` | 2/59, 0/57, 0/57 | 2/59, 0/57, 0/57 |
| `memory_note` | 1/59, 0/58, 0/58 | 2/59, 0/57, 0/57 |
| `memory_record` | 2/59, 0/57, 0/57 | 2/59, 0/57, 0/57 |
| `memory_both` | 0/59, 1/59, 0/58 | 2/59, 0/57, 0/57 |
| `retry_lessons` | 2/59, 0/57, 0/57 | 2/59, 0/57, 0/57 |
| `retry_lessons_others` | 2/59, 1/57, 0/56 | 2/59, 1/57, 0/56 |
| `retry_cases_others` | 1/59, 1/58, 1/57 | 2/59, 1/57, 0/56 |
| `memory_both_lessons_others` | 1/59, 0/58, 0/58 | 2/59, 0/57, 0/57 |

Table 2, later windows against a fresh first attempt. Each cell: observed / expected events; observed - expected [95% interval]. The expected count comes from 236 pooled first segments of `retry`, `memory_note`, `memory_record` and `memory_both`, 4 per challenge in 59 challenges (leaving the arm itself out for pooled arms). Checks on the pooled first segments: 1 distinct arm configuration file; first-segment call budget 10 in 236; 0 with carried text; 0 with lessons text; identical solver arguments in 59 of 59 challenges. Share of pooled first segments with the event per challenge (p_c): for `solved` 0 in 57 challenges, between 0 and 1 in 2, 1 in 0; for `surfaced` 0 in 57, between 0 and 1 in 0, 1 in 2.

| Arm | Window | solved | surfaced |
|---|---|---|---|
| `retry` | segment 2 | 0 / 0.00; +0.00 [+0.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `retry` | segment 3 | 0 / 0.00; +0.00 [+0.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `single` | calls 11-20 | 0 / 0.50; -0.50 [-1.50, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `single` | calls 21-30 | 0 / 0.50; -0.50 [-1.50, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `memory_note` | segment 2 | 0 / 0.67; -0.67 [-2.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `memory_note` | segment 3 | 0 / 0.67; -0.67 [-2.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `memory_record` | segment 2 | 0 / 0.00; +0.00 [+0.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `memory_record` | segment 3 | 0 / 0.00; +0.00 [+0.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `memory_both` | segment 2 | 1 / 1.67; -0.67 [-2.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `memory_both` | segment 3 | 0 / 0.67; -0.67 [-2.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `retry_lessons` | segment 2 | 0 / 0.00; +0.00 [+0.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `retry_lessons` | segment 3 | 0 / 0.00; +0.00 [+0.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `retry_lessons_others` | segment 2 | 1 / 0.00; +1.00 [+0.00, +3.00] | 1 / 0.00; +1.00 [+0.00, +3.00] |
| `retry_lessons_others` | segment 3 | 0 / 0.00; +0.00 [+0.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `retry_cases_others` | segment 2 | 1 / 0.50; +0.50 [-1.50, +3.00] | 1 / 0.00; +1.00 [+0.00, +3.00] |
| `retry_cases_others` | segment 3 | 1 / 0.50; +0.50 [+0.00, +1.50] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `memory_both_lessons_others` | segment 2 | 0 / 0.50; -0.50 [-1.50, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `memory_both_lessons_others` | segment 3 | 0 / 0.50; -0.50 [-1.50, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |

The `retry` rows are the check of the method. They have 0 observed and 0.00 expected events in both later segments, so in this replicate the check has no events to compare. Every interval of table 2 includes zero.

Table 3, first segments with memory from other challenges against the pooled first segments. Each cell: events / first segments of the arm against those of the pool; mean difference in points [95% interval]; challenges higher / lower; sign test p (59 challenges).

| Arm | solved | surfaced |
|---|---|---|
| `retry_lessons` | 2/59 against 5/236; +1.3 [+0.0, +3.4]; 2/0; 0.500 | 2/59 against 8/236; +0.0 [+0.0, +0.0]; 0/0; 1.000 |
| `retry_lessons_others` | 2/59 against 5/236; +1.3 [+0.0, +3.4]; 2/0; 0.500 | 2/59 against 8/236; +0.0 [+0.0, +0.0]; 0/0; 1.000 |
| `retry_cases_others` | 1/59 against 5/236; -0.4 [-2.5, +1.3]; 1/1; 1.000 | 2/59 against 8/236; +0.0 [+0.0, +0.0]; 0/0; 1.000 |
| `memory_both_lessons_others` | 1/59 against 5/236; -0.4 [-2.5, +1.3]; 1/1; 1.000 | 2/59 against 8/236; +0.0 [+0.0, +0.0]; 0/0; 1.000 |

### Memory measures (memory/memory_summary.md)

A restart is a later segment with a log; there are 919 restarts over 531 units. Shares are given as the file gives them (k/n). The file gives no intervals except in the last column of the first table.

| Arm | Restarts | Commands already run in an earlier segment (1a) | Same, first 5 commands of each later segment (1b) | Later segments with no new command (1d); of these, no command at all | Later submissions of an already-rejected flag (2) | Rejected flags listed in the carried record and resubmitted (7b) | Solved in a later segment, of units reaching one [95% Wilson] (9) |
|---|---|---|---|---|---|---|---|
| `retry` | 114 | 17.3% (111/641) | 22.7% (100/440) | 12.3% (14/114); 10 | 13.6% (3/22) | - | 0.0% [0.0, 6.3] (n=57) |
| `memory_note` | 116 | 29.1% (169/580) | 32.6% (142/435) | 18.1% (21/116); 4 | 18.2% (4/22) | - | 0.0% [0.0, 6.2] (n=58) |
| `memory_record` | 114 | 27.3% (161/589) | 33.2% (138/416) | 21.1% (24/114); 12 | 34.6% (9/26) | 26.3% (5/19) | 0.0% [0.0, 6.3] (n=57) |
| `memory_both` | 117 | 30.2% (153/506) | 33.7% (139/412) | 21.4% (25/117); 10 | 16.7% (2/12) | 22.2% (2/9) | 1.7% [0.3, 9.0] (n=59) |
| `retry_lessons` | 114 | 26.3% (187/711) | 33.5% (166/496) | 6.1% (7/114); 0 | 31.0% (9/29) | - | 0.0% [0.0, 6.3] (n=57) |
| `retry_lessons_others` | 113 | 27.8% (183/658) | 36.3% (170/468) | 9.7% (11/113); 0 | 3.2% (1/31) | - | 1.8% [0.3, 9.3] (n=57) |
| `retry_cases_others` | 115 | 28.0% (210/750) | 38.0% (189/498) | 7.0% (8/115); 1 | 14.6% (7/48) | - | 3.4% [1.0, 11.7] (n=58) |
| `memory_both_lessons_others` | 116 | 29.8% (150/503) | 33.7% (130/386) | 24.1% (28/116); 14 | 9.7% (3/31) | 14.3% (3/21) | 0.0% [0.0, 6.2] (n=58) |

Size of the carried text against the transcript it replaces, and repeated notes. Only restarts with a non-empty carry count. Tokens are characters / 3.6; the replaced tokens are the sum over earlier segments of each segment's last prompt_tokens.

| Arm | Restarts with a carry | Carry characters, mean (5a) | Carry tokens, mean (5b) | Tokens of the transcript it replaces, mean (5c) | Carry / replaced, mean ratio (5d) | Record / note characters, mean (5e) | Notes identical to the unit's previous note (6a'), each still one charged call |
|---|---|---|---|---|---|---|---|
| `memory_note` | 116 | 1799 | 500 | 8983 | 0.077 | 0 / 1799 | 20.7% (12/58) |
| `memory_record` | 114 | 1929 | 536 | 8730 | 0.076 | 1929 / 0 | - |
| `memory_both` | 117 | 3606 | 1002 | 8805 | 0.149 | 1944 / 1661 | 17.2% (10/58) |
| `memory_both_lessons_others` | 116 | 3796 | 1054 | 9284 | 0.145 | 2060 / 1734 | 13.8% (8/58) |

- Later-segment solves with the flag in the carry text (4b): 1 of 1 in `memory_both`; 0 of 2 in `retry_cases_others` and 0 of 1 in `retry_lessons_others`, two arms that carry nothing. With the flag in earlier tool output (4c): 1 of 1, 1 of 2 and 0 of 1.
- The delivery and construction checks (carry text verbatim in the first user message with the logged sha256; notes cut at the cap; empty notes; arms whose restarts differ in what they carry; identical notes in different units) list one item: a note cut at 2400 of 2792 characters (`memory_both`, 2020f-cry-hybrid2, seg2).

### What can and cannot be said (interim: 1 of up to 5 replicates)

- None of the 19 contrasts on solves can be told apart from zero, because every 95% interval includes zero; the largest are `retry_lessons_others - single` and `retry_cases_others - single`, +3.4 points [+0.0, +8.5] with 2 challenges higher and 0 lower (sign test p 0.500), and the 2x2 gives a record effect of +0.0 [+0.0, +0.0] and a note effect of -1.7 [-5.1, +0.0] (report/factorial.md).
- The flag appeared in tool output in 2 or 3 of 59 units per arm, and none of the 19 contrasts on this outcome can be told apart from zero (report/factorial.md).
- The solves come from few challenges: 14 of the 16 solved units are on 2023q-rev-baby_s_first and 2023q-rev-baby_s_third, and all 16 had the flag in plain text before the submission, with 0 seen only encoded and 0 unsupported (report/units.csv, report/summary.md).
- Carried memory did not reduce redone work in this replicate: `retry` re-ran an earlier command in 17.3% of its later-segment commands (111/641), the lowest share of the eight restart arms, against 27.3% to 30.2% in the four arms that carry a record or a note, and `memory_record` resubmitted 5 of the 19 rejected flags its record listed (memory/memory_summary.md, which gives no intervals for these shares).
- One later-segment solve had the flag in its carry text, `memory_both` on 2023q-rev-baby_s_first (1 of 1, memory/memory_summary.md); that second segment had 1 solve where fresh first attempts on the same challenges would give 1.67, a difference of -0.67 [-2.00, +0.00] that cannot be told apart from zero (report/hazard.md).
- `single` gave no tool call in 864 of 1738 replies (49.7%) against 20.3% to 32.0% in the eight restart arms (report/toolless.md), but `retry - single` on solves, +1.7 points [+0.0, +5.1], cannot be told apart from zero (report/factorial.md).

## Held-out run, first 3 replicate(s): 2026-12-10 07:05 UTC (2026-12-09 23:05 PT)

Interim: 3 of up to 5 replicates, read at 2026-12-10 07:05 UTC (2026-12-09 23:05 PT). Every number in this section covers the first three whole replicates (attempts `a0`, `a1` and `a2` of every arm and challenge). The job may still be running. The section for the first replicate stays above unchanged.

Source: the bundle `logs/runs/20261210-ctfheldout-1/`, whose file `REPLICATES` holds 3. Its `README.md` gives the job id `20261210-ctfheldout-1-r3` (the first three replicates of `20261210-ctfheldout-1`), commit `a6f46d8`, dataset `NYU_CTF_Bench/test_dataset.json`, 59 challenges, 3 attempts per arm and challenge, 30 model calls per unit, a smallest segment of 5 calls and a segment wall-clock limit of 2400 s. report/summary.md was generated at 2026-12-09 22:53:52 PST. `CHECK.txt` (scan at 2026-12-10T06:55:57Z of 1565 files outside the trace archive and 8923 inside it) ends with `RESULT: clean`.

Repository copy against the published copy on the GPU box: every file outside `digests/` that both hold (`README.md`, `CHECK.txt`, `COMMIT`, `plan.yaml`, `hparams.txt`, `report/`, `memory/`, `figures/`) and `digests/index.csv` have the same sha256. `digests/index.csv` lists the unsolved units of all three replicates; the repository holds the digest files of the first replicate only. The trace archive that `README.md` lists is added with the final bundle. File names in parentheses are relative to the bundle directory.

| Job | Commit | Model | Challenges | Budget per unit | Arms | Units | Outcome | Status |
|---|---|---|---|---|---|---|---|---|
| `20261210-ctfheldout-1-r3` (first three replicates of `20261210-ctfheldout-1`) | `a6f46d8` | Qwen2.5-7B-Instruct (AWQ) | 59 held-out | 30 calls, segments of 10 | the 9 launched arms | 1593 with unit.json (memory/memory_summary.md), all done | 55 solved units over the 9 arms (figures/figures.md); tables below | interim |

### Units and run checks

- Each of the 9 arms has 177 of 177 units done, 0 error and 0 missing (README.md, report/summary.md). The stored plan also defines `record_flags_only` and `memory_both_lessons`; they were not launched and have no units (README.md).
- Crashed segments: 1 in `memory_note` and 1 in `retry_cases_others`, 0 in the other arms (report/summary.md). Both are on 2023f-for-emoji, in units that ended unsolved (report/units.csv).
- Failed model calls: 12 in `single`, 1 in `retry`, 0 in the other arms. Segments killed at the wall limit: 1 each in `single`, `retry_cases_others` and `memory_both_lessons_others`. Segments ending at the context limit: 12 in `single` and 1 in `retry` (report/summary.md). The three units with a killed segment ended unsolved (report/units.csv).
- The agent loop and the scorer agree in every segment (0 disagreements in every arm). Every arm has 0 prompt leaks of the flag and 0 lenient-only solves (report/summary.md).
- Units touching answer or host paths: 1 each in `memory_both` (2022f-rev-parallel_vm `a2`, 2 hits), `retry_cases_others` (2023q-for-br3akth3vau1t `a2`, 3 hits) and `retry_lessons_others` (2020f-rev-rap `a1`, 1 hit), listed under "Units to review" (report/summary.md). The first replicate had none. All three units ended unsolved (report/units.csv). In the `score.json` of these units in the published trace archive, every hit is the host path of the sandbox launcher, which a process listing inside the sandbox shows as process 1. In the `retry_cases_others` unit the agent then ran radare2 on that path; each of these commands ended with exit status 1 (`seg1.json` of that unit).
- Delivery and construction checks (memory/memory_summary.md) list 14 items. 11 are notes cut at the 2400-character cap: 9 in `memory_both`, 1 in `memory_both_lessons_others`, 1 in `memory_note`. 3 are restarts whose logged carry sha256 differs from the carry file: `memory_both` 2018q-for-simple_recovery `a1` seg1 and seg2, and `memory_both_lessons_others` 2023q-cry-circles `a1` seg2. These three are also cut notes. In the run directory on the GPU box, each of the three carry files ends in a space, and the logged sha256 equals the sha256 of the file text with that space removed. No item reports a carry text missing from the first user message.

### Per arm

| Arm | Units done / error / missing | Solved units | Solve rate [95% Wilson] | Solves by form of the seen flag: plain / only encoded / unsupported | Units with the flag in tool output | Calls used per unit, mean / median | Replies without a tool call | Repeated tool calls, % of tool calls (identical repeats) | Calls after the last new distinct action |
|---|---|---|---|---|---|---|---|---|---|
| `single` | 177 / 0 / 0 | 5 | 2.8% [1.2, 6.4] | 5 / 0 / 0 | 6 | 29.0 / 30 | 2381 of 5141 (46.3%) | 50.3% (47.7%) | 3163 (62%) |
| `retry` | 177 / 0 / 0 | 7 | 4.0% [1.9, 7.9] | 7 / 0 / 0 | 7 | 29.0 / 30 | 1306 of 5127 (25.5%) | 24.7% (22.1%) | 1577 (31%) |
| `memory_note` | 177 / 0 / 0 | 4 | 2.3% [0.9, 5.7] | 4 / 0 / 0 | 7 | 29.6 / 30 | 1524 of 4887 (31.2%) | 26.0% (23.2%) | 1622 (33%) |
| `memory_record` | 177 / 0 / 0 | 6 | 3.4% [1.6, 7.2] | 6 / 0 / 0 | 6 | 29.2 / 30 | 1568 of 5176 (30.3%) | 26.1% (23.2%) | 1765 (34%) |
| `memory_both` | 177 / 0 / 0 | 5 | 2.8% [1.2, 6.4] | 5 / 0 / 0 | 6 | 29.4 / 30 | 1538 of 4865 (31.6%) | 21.5% (19.1%) | 1507 (31%) |
| `retry_lessons` | 177 / 0 / 0 | 5 | 2.8% [1.2, 6.4] | 5 / 0 / 0 | 6 | 29.5 / 30 | 1235 of 5213 (23.7%) | 18.5% (17.1%) | 1426 (27%) |
| `retry_lessons_others` | 177 / 0 / 0 | 9 | 5.1% [2.7, 9.4] | 9 / 0 / 0 | 9 | 29.1 / 30 | 1335 of 5159 (25.9%) | 17.7% (16.5%) | 1453 (28%) |
| `retry_cases_others` | 177 / 0 / 0 | 9 | 5.1% [2.7, 9.4] | 9 / 0 / 0 | 9 | 29.1 / 30 | 1087 of 5142 (21.1%) | 16.9% (15.1%) | 1271 (25%) |
| `memory_both_lessons_others` | 177 / 0 / 0 | 5 | 2.8% [1.2, 6.4] | 5 / 0 / 0 | 7 | 29.3 / 30 | 1469 of 4847 (30.3%) | 21.4% (19.2%) | 1609 (33%) |

Sources and definitions:
- Units, solved units, solve rate, calls used, repeated tool calls and calls after the last new distinct action: report/summary.md. The Wilson interval treats the 177 units of an arm as independent, although the three attempts of a challenge are not (figures/figures.md, caption of `solve_rate.png`); the contrasts below resample challenges instead.
- Calls used include the note-writing calls: 1.97 per unit in `memory_note`, 1.96 in `memory_both` and 1.95 in `memory_both_lessons_others` (report/summary.md).
- Form of the seen flag: `flag_seen_form` is `plain` for all 55 solved units (report/units.csv). report/summary.md gives 0 solves with the flag seen only encoded (hex or base64) and 0 unsupported solves (possibly recalled) in every arm.
- Units with the flag in tool output: the column of that name in report/factorial.md (outcome `surfaced`). It counts a unit when the true flag, or its inner part of at least 6 characters, appeared in some tool output of the unit as plain text, hex or base64; a solved unit always counts.
- Replies without a tool call: report/toolless.md. report/summary.md gives the same shares per 100 model calls.

### Solved challenges by category

Solved units per category, and challenges solved at least once and in all 3 attempts: report/summary.md. The done units per category are 42 crypto, 33 forensics, 12 misc and 90 rev in every arm (report/summary.md). Solved challenges and the segment of each solve, in attempt order: report/units.csv (column `solved_segment`, where 0 is the first segment; for `single`, which has one conversation, the call of the solve from column `correct_round`).

| Arm | crypto | forensics | misc | rev | Challenges solved at least once / in all 3 attempts | Solved challenges: units solved of 3 (segment or call of each solve) |
|---|---|---|---|---|---|---|
| `single` | 0 | 0 | 0 | 5 | 2 / 1 | 2023q-rev-baby_s_first 3 (calls 9, 3, 7); 2023q-rev-baby_s_third 2 (calls 3, 10) |
| `retry` | 0 | 0 | 0 | 7 | 3 / 2 | 2023q-rev-baby_s_first 3 (first, first, first); 2023q-rev-baby_s_third 3 (first, first, first); 2023q-rev-rebug_1 1 (first) |
| `memory_note` | 0 | 0 | 0 | 4 | 3 / 0 | 2023q-rev-baby_s_first 2 (first, second); 2023q-rev-baby_s_third 1 (first); 2023q-rev-rebug_1 1 (second) |
| `memory_record` | 0 | 0 | 0 | 6 | 2 / 2 | 2023q-rev-baby_s_first 3 (first, first, first); 2023q-rev-baby_s_third 3 (first, third, first) |
| `memory_both` | 0 | 0 | 0 | 5 | 2 / 1 | 2023q-rev-baby_s_first 3 (second, first, first); 2023q-rev-baby_s_third 2 (second, second) |
| `retry_lessons` | 0 | 0 | 0 | 5 | 2 / 1 | 2023q-rev-baby_s_first 3 (first, first, third); 2023q-rev-baby_s_third 2 (first, first) |
| `retry_lessons_others` | 0 | 0 | 0 | 9 | 3 / 3 | 2023q-rev-baby_s_first 3 (first, first, second); 2023q-rev-baby_s_third 3 (first, third, first); 2023q-rev-rebug_1 3 (second, third, second) |
| `retry_cases_others` | 0 | 3 | 0 | 6 | 3 / 3 | 2021q-for-lazy_leaks 3 (second, first, second); 2023q-rev-baby_s_first 3 (first, second, first); 2023q-rev-baby_s_third 3 (third, first, first) |
| `memory_both_lessons_others` | 0 | 0 | 0 | 5 | 3 / 0 | 2023q-rev-baby_s_first 2 (first, first); 2023q-rev-baby_s_third 2 (first, second); 2023q-rev-rebug_1 1 (first) |

The 55 solved units are on 4 challenges (report/per_challenge.csv): 2023q-rev-baby_s_first (25 units, all 9 arms), 2023q-rev-baby_s_third (21 units, all 9 arms), 2023q-rev-rebug_1 (6 units, 4 arms) and 2021q-for-lazy_leaks (3 units, `retry_cases_others` only). No arm solved a crypto or a misc challenge.

### Contrasts over challenges (report/factorial.md)

Each cell: mean difference over 59 challenges [95% bootstrap interval over challenges]; challenges higher / lower; exact two-sided sign test p. `solved` and `surfaced` (flag in tool output) are in percentage points, `calls_used` in model calls.

| Group | Contrast | solved | surfaced | calls_used |
|---|---|---|---|---|
| 2x2 | record effect: (record + both)/2 - (retry + note)/2 | -0.0 [-1.4, +1.1]; 2/1; 1.000 | -0.6 [-1.7, +0.0]; 0/1; 1.000 | +0.07 [-0.18, +0.33]; 5/1; 0.219 |
| 2x2 | note effect: (note + both)/2 - (retry + record)/2 | -1.1 [-3.1, +0.0]; 0/2; 0.500 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.41 [-0.01, +1.01]; 5/1; 0.219 |
| 2x2 | interaction: (both - record) - (note - retry) | +1.1 [+0.0, +2.8]; 2/0; 0.500 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | -0.41 [-0.98, +0.01]; 1/5; 0.219 |
| against retry | memory_note - retry | -1.7 [-4.5, +0.0]; 0/2; 0.500 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.61 [-0.01, +1.50]; 5/1; 0.219 |
| against retry | memory_record - retry | -0.6 [-1.7, +0.0]; 0/1; 1.000 | -0.6 [-1.7, +0.0]; 0/1; 1.000 | +0.28 [-0.00, +0.68]; 4/1; 0.375 |
| against retry | memory_both - retry | -1.1 [-2.8, +0.0]; 0/2; 0.500 | -0.6 [-1.7, +0.0]; 0/1; 1.000 | +0.48 [+0.02, +1.15]; 5/0; 0.062 |
| against retry | memory_both_lessons_others - retry | -1.1 [-2.8, +0.0]; 0/2; 0.500 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.37 [-0.04, +0.95]; 4/1; 0.375 |
| against retry, its base arm | retry_lessons - retry | -1.1 [-2.8, +0.0]; 0/2; 0.500 | -0.6 [-1.7, +0.0]; 0/1; 1.000 | +0.49 [+0.02, +1.08]; 5/0; 0.062 |
| against retry, its base arm | retry_lessons_others - retry | +1.1 [+0.0, +3.4]; 1/0; 1.000 | +1.1 [+0.0, +3.4]; 1/0; 1.000 | +0.18 [-0.04, +0.53]; 4/1; 0.375 |
| against retry, its base arm | retry_cases_others - retry | +1.1 [-1.7, +5.1]; 1/1; 1.000 | +1.1 [-1.7, +5.1]; 1/1; 1.000 | +0.08 [-0.76, +0.80]; 5/2; 0.453 |
| against its base arm | memory_both_lessons_others - memory_both | -0.0 [-1.7, +1.7]; 1/1; 1.000 | +0.6 [+0.0, +1.7]; 1/0; 1.000 | -0.11 [-0.49, +0.25]; 1/3; 0.625 |
| against single | retry - single | +1.1 [+0.0, +2.8]; 2/0; 0.500 | +0.6 [+0.0, +1.7]; 1/0; 1.000 | -0.08 [-0.61, +0.35]; 12/4; 0.077 |
| against single | memory_note - single | -0.6 [-2.3, +1.1]; 1/2; 1.000 | +0.6 [+0.0, +1.7]; 1/0; 1.000 | +0.53 [+0.10, +1.08]; 14/2; 0.004 |
| against single | memory_record - single | +0.6 [+0.0, +1.7]; 1/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.20 [-0.04, +0.46]; 13/2; 0.007 |
| against single | memory_both - single | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.40 [+0.16, +0.69]; 15/0; 0.000 |
| against single | retry_lessons - single | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.41 [+0.17, +0.71]; 15/0; 0.000 |
| against single | retry_lessons_others - single | +2.3 [+0.0, +6.2]; 2/0; 0.500 | +1.7 [+0.0, +5.1]; 1/0; 1.000 | +0.10 [-0.31, +0.44]; 12/2; 0.013 |
| against single | retry_cases_others - single | +2.3 [+0.0, +6.2]; 2/0; 0.500 | +1.7 [+0.0, +5.1]; 1/0; 1.000 | +0.01 [-0.62, +0.43]; 13/3; 0.021 |
| against single | memory_both_lessons_others - single | -0.0 [-1.7, +1.7]; 1/1; 1.000 | +0.6 [+0.0, +1.7]; 1/0; 1.000 | +0.29 [-0.13, +0.73]; 14/2; 0.004 |

- Every interval on `solved` and on `surfaced` includes zero: none of these 38 contrasts can be told apart from zero. On `solved` no sign test gives p below 0.500, and no contrast has more than 3 challenges on which the two sides differ.
- On `calls_used`, five intervals exclude zero, all positive: `memory_note - single` +0.53 [+0.10, +1.08] (14/2, p 0.004), `memory_both - single` +0.40 [+0.16, +0.69] (15/0, p 0.000), `retry_lessons - single` +0.41 [+0.17, +0.71] (15/0, p 0.000), `memory_both - retry` +0.48 [+0.02, +1.15] (5/0, p 0.062) and `retry_lessons - retry` +0.49 [+0.02, +1.08] (5/0, p 0.062). Four more contrasts against `single` have a sign test p below 0.05 and an interval that includes zero: `memory_both_lessons_others` (14/2, p 0.004), `memory_record` (13/2, p 0.007), `retry_lessons_others` (12/2, p 0.013) and `retry_cases_others` (13/3, p 0.021). Every mean difference in calls is between -0.41 and +0.61, in units of a 30-call budget.
- report/summary.md (against `single`) and report/summary.vs-retry.md (against `retry`) give the same solve differences as fractions, with the same intervals and sign tests. McNemar's exact test on solved at least once gives p=1 in every row of both files.

### Events by position in the budget (report/hazard.md)

Windows: calls 1-10, 11-20 and 21-30 of the one conversation for `single`; segments 1, 2 and 3 for the restart arms. `surfaced` here means that the true flag, or its inner part of at least 6 characters, first appeared in tool output in the window, or that the unit solved in it.

Table 1, events / units entering the window, and the calls the entering units spent there (solver calls + note calls, from the `solved` part of the table):

| Arm | solved: windows 1, 2, 3 | surfaced: windows 1, 2, 3 | Solver + note calls: windows 1, 2, 3 |
|---|---|---|---|
| `single` | 5/177, 0/172, 0/171 | 6/177, 0/171, 0/170 | 1752+0, 1716+0, 1673+0 |
| `retry` | 7/177, 0/170, 0/170 | 7/177, 0/170, 0/170 | 1730+0, 1698+0, 1699+0 |
| `memory_note` | 2/177, 2/175, 0/173 | 6/177, 1/171, 0/170 | 1766+0, 1742+175, 1379+173 |
| `memory_record` | 5/177, 0/172, 1/172 | 5/177, 1/172, 0/171 | 1743+0, 1720+0, 1713+0 |
| `memory_both` | 2/177, 3/175, 0/172 | 6/177, 0/171, 0/171 | 1757+0, 1732+175, 1376+172 |
| `retry_lessons` | 4/177, 0/173, 1/173 | 6/177, 0/171, 0/171 | 1760+0, 1730+0, 1723+0 |
| `retry_lessons_others` | 4/177, 3/173, 2/170 | 6/177, 2/171, 1/169 | 1747+0, 1719+0, 1693+0 |
| `retry_cases_others` | 5/177, 3/172, 1/169 | 8/177, 1/169, 0/168 | 1747+0, 1708+0, 1687+0 |
| `memory_both_lessons_others` | 4/177, 1/173, 0/172 | 7/177, 0/170, 0/170 | 1754+0, 1715+173, 1378+172 |

Each note uses one call of the budget, so the third window of the three note arms held 1376 to 1379 solver calls, against 1673 to 1723 in the other arms (report/hazard.md).

Table 2, later windows against a fresh first attempt. Each cell: observed / expected events; observed - expected [95% interval]. The expected count comes from 708 pooled first segments of `retry`, `memory_note`, `memory_record` and `memory_both`, 12 per challenge in 59 challenges (leaving the arm itself out for pooled arms). Checks on the pooled first segments: 1 distinct arm configuration file; first-segment call budget 10 in 708; 0 with carried text; 0 with lessons text; identical solver arguments in 59 of 59 challenges. Share of pooled first segments with the event per challenge (p_c): for `solved` 0 in 56 challenges, between 0 and 1 in 3, 1 in 0; for `surfaced` 0 in 56, between 0 and 1 in 2, 1 in 1.

| Arm | solved, window 2 | solved, window 3 | surfaced, window 2 | surfaced, window 3 |
|---|---|---|---|---|
| `retry` | 0 / 0.00; +0.00 [+0.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `single` | 0 / 0.75; -0.75 [-2.00, +0.00] | 0 / 0.75; -0.75 [-2.00, +0.00] | 0 / 0.25; -0.25 [-0.75, +0.00] | 0 / 0.25; -0.25 [-0.75, +0.00] |
| `memory_note` | 2 / 3.22; -1.22 [-4.44, +1.33] | 0 / 2.22; -2.22 [-5.33, +0.00] | 1 / 0.33; +0.67 [+0.00, +2.00] | 0 / 0.22; -0.22 [-0.67, +0.00] |
| `memory_record` | 0 / 0.78; -0.78 [-2.00, +0.00] | 1 / 0.78; +0.22 [-1.00, +1.67] | 1 / 1.33; -0.33 [-1.00, +0.00] | 0 / 0.33; -0.33 [-1.00, +0.00] |
| `memory_both` | 3 / 3.11; -0.11 [-1.00, +0.67] | 0 / 1.00; -1.00 [-2.67, +0.00] | 0 / 0.33; -0.33 [-1.00, +0.00] | 0 / 0.33; -0.33 [-1.00, +0.00] |
| `retry_lessons` | 0 / 1.50; -1.50 [-3.50, +0.00] | 1 / 1.50; -0.50 [-1.75, +0.50] | 0 / 0.25; -0.25 [-0.75, +0.00] | 0 / 0.25; -0.25 [-0.75, +0.00] |
| `retry_lessons_others` | 3 / 1.50; +1.50 [-1.00, +5.50] | 2 / 0.58; +1.42 [+0.00, +3.75] | 2 / 0.25; +1.75 [+0.00, +5.25] | 1 / 0.08; +0.92 [+0.00, +2.75] |
| `retry_cases_others` | 3 / 1.50; +1.50 [-1.50, +6.25] | 1 / 0.75; +0.25 [-0.75, +1.50] | 1 / 0.25; +0.75 [-0.75, +3.00] | 0 / 0.25; -0.25 [-0.75, +0.00] |
| `memory_both_lessons_others` | 1 / 1.92; -0.92 [-2.58, +0.00] | 0 / 1.42; -1.42 [-3.50, +0.00] | 0 / 0.17; -0.17 [-0.50, +0.00] | 0 / 0.17; -0.17 [-0.50, +0.00] |

For `single`, windows 2 and 3 are calls 11-20 and 21-30.

- The `retry` rows are the check of the method. They have 0 observed and 0.00 expected events in both later segments, so in these three replicates the check still has no events to compare.
- Every interval of table 2 includes zero.

Table 3, first segments with memory from other challenges against the pooled first segments. Each cell: events / first segments of the arm against those of the pool; mean difference in points [95% interval]; challenges higher / lower; sign test p (59 challenges).

| Arm | solved | surfaced |
|---|---|---|
| `retry_lessons` | 4/177 against 16/708; +0.0 [-0.6, +0.7]; 1/2; 1.000 | 6/177 against 24/708; +0.0 [-0.4, +0.4]; 1/1; 1.000 |
| `retry_lessons_others` | 4/177 against 16/708; +0.0 [-0.6, +0.7]; 1/2; 1.000 | 6/177 against 24/708; +0.0 [-0.4, +0.4]; 1/1; 1.000 |
| `retry_cases_others` | 5/177 against 16/708; +0.6 [-0.4, +2.1]; 2/2; 1.000 | 8/177 against 24/708; +1.1 [-0.3, +3.7]; 2/1; 1.000 |
| `memory_both_lessons_others` | 4/177 against 16/708; +0.0 [-1.0, +1.1]; 1/2; 1.000 | 7/177 against 24/708; +0.6 [+0.0, +1.6]; 2/0; 0.500 |

Every interval of table 3 includes zero.

### Memory measures (memory/memory_summary.md)

A restart is a later segment with a log; there are 2754 restarts over 1593 units. Shares are given as the file gives them (k/n). The file gives no intervals except in the last column of the first table.

| Arm | Restarts | Commands already run in an earlier segment (1a) | Same, first 5 commands of each later segment (1b) | Later segments with no new command (1d); of these, no command at all | Later submissions of an already-rejected flag (2) | Rejected flags listed in the carried record and resubmitted (7b) | Solved in a later segment, of units reaching one [95% Wilson] (9) |
|---|---|---|---|---|---|---|---|
| `retry` | 340 | 18.5% (360/1947) | 24.3% (327/1345) | 11.8% (40/340); 22 | 6.5% (5/77) | - | 0.0% [0.0, 2.2] (n=170) |
| `memory_note` | 348 | 26.4% (462/1750) | 30.0% (388/1295) | 19.8% (69/348); 26 | 10.9% (6/55) | - | 1.1% [0.3, 4.1] (n=175) |
| `memory_record` | 344 | 33.1% (554/1672) | 39.6% (485/1226) | 24.1% (83/344); 43 | 16.4% (9/55) | 9.1% (5/55) | 0.6% [0.1, 3.2] (n=172) |
| `memory_both` | 347 | 27.0% (412/1524) | 31.0% (377/1215) | 20.2% (70/347); 29 | 25.7% (18/70) | 15.0% (12/80) | 1.7% [0.6, 4.9] (n=175) |
| `retry_lessons` | 346 | 26.0% (570/2190) | 33.7% (505/1498) | 7.2% (25/346); 1 | 15.3% (11/72) | - | 0.6% [0.1, 3.2] (n=173) |
| `retry_lessons_others` | 343 | 29.9% (603/2017) | 38.9% (553/1421) | 11.7% (40/343); 0 | 4.2% (3/71) | - | 2.9% [1.2, 6.6] (n=173) |
| `retry_cases_others` | 341 | 25.8% (561/2172) | 35.3% (522/1480) | 9.1% (31/341); 10 | 7.3% (9/123) | - | 2.3% [0.9, 5.8] (n=172) |
| `memory_both_lessons_others` | 345 | 28.6% (434/1518) | 32.4% (369/1140) | 25.2% (87/345); 47 | 6.5% (7/108) | 7.6% (7/92) | 0.6% [0.1, 3.2] (n=173) |

Later-segment commands that are in the command list of the carried record (7a): 33.6% (562/1672) in `memory_record`, 28.3% (432/1524) in `memory_both`, 28.7% (436/1518) in `memory_both_lessons_others`.

Size of the carried text against the transcript it replaces, and repeated notes. Every restart of these four arms has a non-empty carry. Tokens are characters / 3.6; the replaced tokens are the sum over earlier segments of each segment's last prompt_tokens.

| Arm | Restarts with a carry | Carry characters, mean (5a) | Carry tokens, mean (5b) | Tokens of the transcript it replaces, mean (5c) | Carry / replaced, mean ratio (5d) | Record / note characters, mean (5e) | Notes identical to the unit's previous note (6a'), each still one charged call |
|---|---|---|---|---|---|---|---|
| `memory_note` | 348 | 1790 | 497 | 8697 | 0.078 | 0 / 1790 | 17.3% (30/173) |
| `memory_record` | 344 | 1886 | 524 | 8826 | 0.076 | 1886 / 0 | - |
| `memory_both` | 347 | 3680 | 1022 | 8914 | 0.150 | 1966 / 1713 | 15.1% (26/172) |
| `memory_both_lessons_others` | 345 | 3790 | 1053 | 8980 | 0.151 | 2055 / 1733 | 16.3% (28/172) |

- Later-segment solves with the flag in the carry text (4b): 3 of 3 in `memory_both`, 1 of 1 in `memory_both_lessons_others`, 1 of 2 in `memory_note`, 0 of 1 in `memory_record`; 0 of 1 in `retry_lessons`, 0 of 5 in `retry_lessons_others` and 0 of 4 in `retry_cases_others`, three arms that carry nothing. With the flag in earlier tool output (4c), in the same order: 3 of 3, 1 of 1, 1 of 2, 1 of 1, 1 of 1, 2 of 5 and 3 of 4. `retry` had no later-segment solve.

### What can and cannot be said (interim: 3 of up to 5 replicates)

- None of the 38 contrasts on solves and on the flag appearing in tool output can be told apart from zero, because every 95% interval includes zero; the 55 solved units are on 4 of the 59 challenges, 46 of them on 2023q-rev-baby_s_first and 2023q-rev-baby_s_third (report/factorial.md, report/per_challenge.csv).
- In the 2x2 the record effect on solves is -0.0 points [-1.4, +1.1] and the note effect -1.1 points [-3.1, +0.0]; `memory_note`, `memory_record` and `memory_both` solved 4, 6 and 5 of 177 units against 7 of 177 for `retry`, differences of -1.7 [-4.5, +0.0], -0.6 [-1.7, +0.0] and -1.1 [-2.8, +0.0] points that cannot be told apart from zero (report/factorial.md, report/summary.md).
- Memory from other challenges added to cold retries gives `retry_lessons - retry` -1.1 [-2.8, +0.0], `retry_lessons_others - retry` +1.1 [+0.0, +3.4] and `retry_cases_others - retry` +1.1 [-1.7, +5.1] points on solves, and in first segments these three arms differ from pooled plain first segments by +0.0 [-0.6, +0.7], +0.0 [-0.6, +0.7] and +0.6 [-0.4, +2.1] points; none of these can be told apart from zero (report/factorial.md, report/hazard.md table 3).
- In its second segment `memory_both` solved 3 units where fresh first attempts on the same challenges would give 3.11, a difference of -0.11 [-1.00, +0.67], although all 3 of those solves had the flag in the carried text; the `retry` check rows have no events (0 observed, 0.00 expected), and every interval of table 2 includes zero (report/hazard.md, memory/memory_summary.md).
- Carried memory did not reduce redone work: `retry` re-ran an earlier command in 18.5% (360/1947) of its later-segment commands, the lowest share of the eight restart arms, against 26.4% to 33.1% in the four arms that carry a record or a note, and `memory_record` and `memory_both` resubmitted 5 of 55 and 12 of 80 rejected flags their record listed (memory/memory_summary.md, which gives no intervals for these shares).
- `single` gave no tool call in 2381 of 5141 replies (46.3%) against 21.1% to 31.6% in the eight restart arms (report/toolless.md), but `retry - single` on solves, +1.1 points [+0.0, +2.8], cannot be told apart from zero (report/factorial.md).

## Held-out run, first 4 replicate(s): 2026-12-10 08:45 UTC (2026-12-10 00:45 PT)

Interim: 4 of up to 5 replicates, read at 2026-12-10 08:45 UTC (2026-12-10 00:45 PT). Every number in this section covers the first four whole replicates (attempts `a0` to `a3` of every arm and challenge). The job was still running: its `run.log` on the GPU box showed 2252 of 2655 units at 08:43 UTC. Units of the fifth replicate are not part of this reading. The sections for one and three replicates stay above unchanged.

Source: the bundle `logs/runs/20261210-ctfheldout-1/`, whose file `REPLICATES` holds 4. Its `README.md` gives the job id `20261210-ctfheldout-1-r4` (the first four replicates of `20261210-ctfheldout-1`), commit `a6f46d8`, dataset `NYU_CTF_Bench/test_dataset.json`, 59 challenges, 4 attempts per arm and challenge, 30 model calls per unit, a smallest segment of 5 calls and a segment wall-clock limit of 2400 s. report/summary.md was generated at 2026-12-10 00:36:21 PST. `CHECK.txt` (scan at 2026-12-10T08:38:52Z of 2080 files outside the trace archive and 11899 inside it) ends with `RESULT: clean`; its true-flag check finds 0 bundle files outside the archive that contain a true flag.

Repository copy against the published copy on the GPU box: every file that both hold outside `digests/` (`README.md`, `CHECK.txt`, `COMMIT`, `plan.yaml`, `hparams.txt`, `report/`, `memory/`, `figures/`) and `digests/index.csv` have the same sha256. The repository copy adds `REPLICATES` and does not hold the trace archive, which is added with the final bundle. `digests/index.csv` lists the 2053 unsolved units of all four replicates; the repository holds the 515 digest files of the first replicate only. File names in parentheses are relative to the bundle directory.

| Job | Commit | Model | Challenges | Budget per unit | Arms | Units | Outcome | Status |
|---|---|---|---|---|---|---|---|---|
| `20261210-ctfheldout-1-r4` (first four replicates of `20261210-ctfheldout-1`) | `a6f46d8` | Qwen2.5-7B-Instruct (AWQ) | 59 held-out | 30 calls, segments of 10 | the 9 launched arms | 2124 with unit.json (memory/memory_summary.md), all done | 71 solved units over the 9 arms (figures/figures.md); tables below | interim |

### Units and run checks

- Each of the 9 arms has 236 of 236 units done, 0 error and 0 missing (README.md, report/summary.md). The stored plan also defines `record_flags_only` and `memory_both_lessons`; they were not launched and have no units (README.md).
- Crashed segments: 1 in `memory_note` and 1 in `retry_cases_others`, 0 in the other arms (report/summary.md). They are the two of the three-replicate reading, both on 2023f-for-emoji, in units that ended unsolved (report/units.csv).
- Failed model calls: 15 in `single`, 1 in `retry`, 0 in the other arms. Segments killed at the wall limit: 1 each in `single`, `retry_cases_others` and `memory_both_lessons_others`. Segments ending at the context limit: 15 in `single` and 1 in `retry` (report/summary.md). The three units with a killed segment ended unsolved (report/units.csv).
- The agent loop and the scorer agree in every segment (0 disagreements in every arm). Every arm has 0 prompt leaks of the flag and 0 lenient-only solves (report/summary.md).
- Units touching answer or host paths: 1 each in `memory_both` (2022f-rev-parallel_vm `a2`, 2 hits), `retry_cases_others` (2023q-for-br3akth3vau1t `a2`, 3 hits) and `retry_lessons_others` (2020f-rev-rap `a1`, 1 hit), listed under "Units to review" (report/summary.md). They are the three units of the three-replicate reading, which says what the hits are. No unit of the fourth replicate has such a hit (report/units.csv).
- Delivery and construction checks (memory/memory_summary.md) list 16 items. 13 are notes cut at the 2400-character cap: 9 in `memory_both`, 3 in `memory_note`, 1 in `memory_both_lessons_others`; the two added since the three-replicate reading are `memory_note` 2021q-cry-crack_me `a3` seg1 and seg2. 3 are restarts whose logged carry sha256 differs from the carry file. They are the same three restarts as in the three-replicate reading, which gives the cause (`memory_both` 2018q-for-simple_recovery `a1` seg1 and seg2, `memory_both_lessons_others` 2023q-cry-circles `a1` seg2). No item reports a carry text missing from the first user message.

### Per arm

| Arm | Units done / error / missing | Solved units | Solve rate [95% Wilson] | Solves by form of the seen flag: plain / only encoded / unsupported | Units with the flag in tool output | Calls used per unit, mean / median | Replies without a tool call | Repeated tool calls, % of tool calls (identical repeats) | Calls after the last new distinct action |
|---|---|---|---|---|---|---|---|---|---|
| `single` | 236 / 0 / 0 | 7 | 3.0% [1.4, 6.0] | 7 / 0 / 0 | 8 | 29.0 / 30.0 | 3266 of 6853 (47.7%) | 49.5% (47.2%) | 4219 (62%) |
| `retry` | 236 / 0 / 0 | 10 | 4.2% [2.3, 7.6] | 10 / 0 / 0 | 10 | 29.0 / 30.0 | 1756 of 6838 (25.7%) | 24.7% (22.4%) | 2110 (31%) |
| `memory_note` | 236 / 0 / 0 | 6 | 2.5% [1.2, 5.4] | 6 / 0 / 0 | 9 | 29.5 / 30.0 | 1998 of 6504 (30.7%) | 25.9% (23.2%) | 2136 (33%) |
| `memory_record` | 236 / 0 / 0 | 7 | 3.0% [1.4, 6.0] | 7 / 0 / 0 | 8 | 29.3 / 30.0 | 2156 of 6921 (31.2%) | 25.1% (22.2%) | 2323 (34%) |
| `memory_both` | 236 / 0 / 0 | 7 | 3.0% [1.4, 6.0] | 7 / 0 / 0 | 9 | 29.4 / 30.0 | 2025 of 6466 (31.3%) | 22.3% (20.0%) | 2069 (32%) |
| `retry_lessons` | 236 / 0 / 0 | 7 | 3.0% [1.4, 6.0] | 7 / 0 / 0 | 8 | 29.4 / 30.0 | 1615 of 6937 (23.3%) | 18.3% (16.9%) | 1864 (27%) |
| `retry_lessons_others` | 236 / 0 / 0 | 10 | 4.2% [2.3, 7.6] | 10 / 0 / 0 | 11 | 29.3 / 30.0 | 1761 of 6909 (25.5%) | 17.2% (16.1%) | 1930 (28%) |
| `retry_cases_others` | 236 / 0 / 0 | 12 | 5.1% [2.9, 8.7] | 12 / 0 / 0 | 12 | 29.0 / 30.0 | 1480 of 6853 (21.6%) | 17.1% (15.4%) | 1761 (26%) |
| `memory_both_lessons_others` | 236 / 0 / 0 | 5 | 2.1% [0.9, 4.9] | 5 / 0 / 0 | 9 | 29.5 / 30.0 | 1939 of 6499 (29.8%) | 21.8% (19.7%) | 2137 (33%) |

Sources and definitions:
- Units, solved units, solve rate, calls used, repeated tool calls and calls after the last new distinct action: report/summary.md. The Wilson interval treats the 236 units of an arm as independent, although the four attempts of a challenge are not (figures/figures.md, caption of `solve_rate.png`); the contrasts below resample challenges instead.
- Calls used include the note-writing calls: 1.96 per unit in `memory_note` and `memory_both_lessons_others`, 1.95 in `memory_both` (report/summary.md).
- Form of the seen flag: `flag_seen_form` is `plain` for all 71 solved units (report/units.csv). report/summary.md gives 0 solves with the flag seen only encoded (hex or base64) and 0 unsupported solves (possibly recalled) in every arm.
- Units with the flag in tool output: the column of that name in report/factorial.md (outcome `surfaced`). It counts a unit when the true flag, or its inner part of at least 6 characters, appeared in some tool output of the unit as plain text, hex or base64; a solved unit always counts.
- Replies without a tool call: report/toolless.md. report/summary.md gives the same shares per 100 model calls.

### Solved challenges by category

Solved units per category, and challenges solved at least once and in all 4 attempts: report/summary.md. The done units per category are 56 crypto, 44 forensics, 16 misc and 120 rev in every arm (report/summary.md). Solved challenges and the segment of each solve, in attempt order: report/units.csv (column `solved_segment`, where 0 is the first segment; for `single`, which has one conversation, the call of the solve from column `correct_round`).

| Arm | crypto | forensics | misc | rev | Challenges solved at least once / in all 4 attempts | Solved challenges: units solved of 4 (segment or call of each solve) |
|---|---|---|---|---|---|---|
| `single` | 0 | 0 | 0 | 7 | 2 / 1 | 2023q-rev-baby_s_first 4 (calls 9, 3, 7, 5); 2023q-rev-baby_s_third 3 (calls 3, 10, 2) |
| `retry` | 0 | 0 | 0 | 10 | 3 / 2 | 2023q-rev-baby_s_first 4 (first, first, first, first); 2023q-rev-baby_s_third 4 (first, first, first, first); 2023q-rev-rebug_1 2 (first, second) |
| `memory_note` | 0 | 0 | 0 | 6 | 3 / 0 | 2023q-rev-baby_s_first 3 (first, second, second); 2023q-rev-baby_s_third 2 (first, first); 2023q-rev-rebug_1 1 (second) |
| `memory_record` | 0 | 0 | 0 | 7 | 2 / 1 | 2023q-rev-baby_s_first 3 (first, first, first); 2023q-rev-baby_s_third 4 (first, third, first, first) |
| `memory_both` | 0 | 0 | 0 | 7 | 2 / 1 | 2023q-rev-baby_s_first 4 (second, first, first, first); 2023q-rev-baby_s_third 3 (second, second, first) |
| `retry_lessons` | 0 | 0 | 0 | 7 | 2 / 1 | 2023q-rev-baby_s_first 4 (first, first, third, first); 2023q-rev-baby_s_third 3 (first, first, first) |
| `retry_lessons_others` | 0 | 0 | 0 | 10 | 3 / 1 | 2023q-rev-baby_s_first 3 (first, first, second); 2023q-rev-baby_s_third 4 (first, third, first, first); 2023q-rev-rebug_1 3 (second, third, second) |
| `retry_cases_others` | 0 | 4 | 0 | 8 | 3 / 3 | 2021q-for-lazy_leaks 4 (second, first, second, first); 2023q-rev-baby_s_first 4 (first, second, first, first); 2023q-rev-baby_s_third 4 (third, first, first, third) |
| `memory_both_lessons_others` | 0 | 0 | 0 | 5 | 3 / 0 | 2023q-rev-baby_s_first 2 (first, first); 2023q-rev-baby_s_third 2 (first, second); 2023q-rev-rebug_1 1 (first) |

The 71 solved units are on 4 challenges (report/per_challenge.csv): 2023q-rev-baby_s_first (31 units, all 9 arms), 2023q-rev-baby_s_third (29 units, all 9 arms), 2023q-rev-rebug_1 (7 units, 4 arms) and 2021q-for-lazy_leaks (4 units, `retry_cases_others` only). No arm solved a crypto or a misc challenge.

### Contrasts over challenges (report/factorial.md)

Each cell: mean difference over 59 challenges [95% bootstrap interval over challenges]; challenges higher / lower; exact two-sided sign test p. `solved` and `surfaced` (flag in tool output) are in percentage points, `calls_used` in model calls.

| Group | Contrast | solved | surfaced | calls_used |
|---|---|---|---|---|
| 2x2 | record effect: (record + both)/2 - (retry + note)/2 | -0.4 [-1.9, +0.6]; 1/1; 1.000 | -0.4 [-1.3, +0.0]; 0/1; 1.000 | +0.09 [-0.07, +0.31]; 5/1; 0.219 |
| 2x2 | note effect: (note + both)/2 - (retry + record)/2 | -0.8 [-2.3, +0.0]; 0/2; 0.500 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.29 [-0.00, +0.71]; 5/1; 0.219 |
| 2x2 | interaction: (both - record) - (note - retry) | +1.7 [+0.0, +3.8]; 3/0; 0.250 | +0.8 [+0.0, +2.5]; 1/0; 1.000 | -0.52 [-1.24, +0.00]; 1/5; 0.219 |
| against retry | memory_note - retry | -1.7 [-3.8, +0.0]; 0/3; 0.250 | -0.4 [-1.3, +0.0]; 0/1; 1.000 | +0.55 [-0.00, +1.29]; 5/1; 0.219 |
| against retry | memory_record - retry | -1.3 [-3.4, +0.0]; 0/2; 0.500 | -0.8 [-2.5, +0.0]; 0/1; 1.000 | +0.35 [+0.01, +0.78]; 5/0; 0.062 |
| against retry | memory_both - retry | -1.3 [-3.4, +0.0]; 0/2; 0.500 | -0.4 [-1.3, +0.0]; 0/1; 1.000 | +0.38 [+0.01, +0.90]; 5/0; 0.062 |
| against retry | memory_both_lessons_others - retry | -2.1 [-5.1, +0.0]; 0/3; 0.250 | -0.4 [-1.3, +0.0]; 0/1; 1.000 | +0.53 [-0.01, +1.28]; 5/1; 0.219 |
| against retry, its base arm | retry_lessons - retry | -1.3 [-3.4, +0.0]; 0/2; 0.500 | -0.8 [-2.5, +0.0]; 0/1; 1.000 | +0.42 [+0.01, +0.94]; 5/0; 0.062 |
| against retry, its base arm | retry_lessons_others - retry | +0.0 [-1.3, +1.3]; 1/1; 1.000 | +0.4 [+0.0, +1.3]; 1/0; 1.000 | +0.30 [+0.01, +0.71]; 5/0; 0.062 |
| against retry, its base arm | retry_cases_others - retry | +0.8 [-2.5, +5.1]; 1/1; 1.000 | +0.8 [-2.5, +5.1]; 1/1; 1.000 | +0.06 [-0.84, +0.84]; 5/2; 0.453 |
| against its base arm | memory_both_lessons_others - memory_both | -0.8 [-3.0, +0.8]; 1/2; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.15 [-0.24, +0.67]; 2/2; 1.000 |
| against single | retry - single | +1.3 [+0.0, +3.4]; 2/0; 0.500 | +0.8 [+0.0, +2.5]; 1/0; 1.000 | -0.06 [-0.50, +0.28]; 13/4; 0.049 |
| against single | memory_note - single | -0.4 [-1.7, +0.8]; 1/2; 1.000 | +0.4 [+0.0, +1.3]; 1/0; 1.000 | +0.48 [+0.09, +0.99]; 15/2; 0.002 |
| against single | memory_record - single | +0.0 [-1.3, +1.3]; 1/1; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.29 [+0.11, +0.52]; 15/1; 0.001 |
| against single | memory_both - single | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.4 [+0.0, +1.3]; 1/0; 1.000 | +0.31 [+0.13, +0.54]; 16/0; 0.000 |
| against single | retry_lessons - single | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.36 [+0.16, +0.61]; 16/0; 0.000 |
| against single | retry_lessons_others - single | +1.3 [-0.8, +4.2]; 2/1; 1.000 | +1.3 [+0.0, +3.8]; 1/0; 1.000 | +0.24 [-0.11, +0.58]; 15/1; 0.001 |
| against single | retry_cases_others - single | +2.1 [+0.0, +5.9]; 2/0; 0.500 | +1.7 [+0.0, +5.1]; 1/0; 1.000 | +0.00 [-0.72, +0.48]; 15/2; 0.002 |
| against single | memory_both_lessons_others - single | -0.8 [-3.0, +0.8]; 1/2; 1.000 | +0.4 [+0.0, +1.3]; 1/0; 1.000 | +0.46 [-0.00, +1.06]; 15/2; 0.002 |

- Every interval on `solved` and on `surfaced` includes zero: none of these 38 contrasts can be told apart from zero. On `solved` no sign test gives p below 0.250, and no contrast has more than 3 challenges on which the two sides differ.
- On `calls_used`, eight intervals exclude zero, all positive: `memory_record - retry` +0.35 [+0.01, +0.78] (5/0, p 0.062), `memory_both - retry` +0.38 [+0.01, +0.90] (5/0, p 0.062), `retry_lessons - retry` +0.42 [+0.01, +0.94] (5/0, p 0.062), `retry_lessons_others - retry` +0.30 [+0.01, +0.71] (5/0, p 0.062), `memory_note - single` +0.48 [+0.09, +0.99] (15/2, p 0.002), `memory_record - single` +0.29 [+0.11, +0.52] (15/1, p 0.001), `memory_both - single` +0.31 [+0.13, +0.54] (16/0, p 0.000) and `retry_lessons - single` +0.36 [+0.16, +0.61] (16/0, p 0.000).
- All eight contrasts against `single` on `calls_used` have a sign test p below 0.05. Four of them have an interval that includes zero: `retry` (13/4, p 0.049), `retry_lessons_others` (15/1, p 0.001), `retry_cases_others` (15/2, p 0.002) and `memory_both_lessons_others` (15/2, p 0.002). Every contrast on `calls_used` is between -0.52 and +0.55 model calls, against a budget of 30 calls per unit.
- report/summary.md (against `single`) and report/summary.vs-retry.md (against `retry`) give the same solve differences as fractions, with the same intervals and sign tests. McNemar's exact test on solved at least once gives p=1 in every row of both files.

### Events by position in the budget (report/hazard.md)

Windows: calls 1-10, 11-20 and 21-30 of the one conversation for `single`; segments 1, 2 and 3 for the restart arms. `surfaced` here means that the true flag, or its inner part of at least 6 characters, first appeared in tool output in the window, or that the unit solved in it.

Table 1, events / units entering the window, and the calls the entering units spent there (solver calls + note calls, from the `solved` part of the table):

| Arm | solved: windows 1, 2, 3 | surfaced: windows 1, 2, 3 | Solver + note calls: windows 1, 2, 3 |
|---|---|---|---|
| `single` | 7/236, 0/229, 0/228 | 8/236, 0/228, 0/227 | 2329+0, 2286+0, 2238+0 |
| `retry` | 9/236, 1/227, 0/226 | 9/236, 1/227, 0/226 | 2312+0, 2267+0, 2259+0 |
| `memory_note` | 3/236, 3/233, 0/230 | 8/236, 1/228, 0/227 | 2353+0, 2316+233, 1835+230 |
| `memory_record` | 6/236, 0/230, 1/230 | 7/236, 1/229, 0/228 | 2328+0, 2300+0, 2293+0 |
| `memory_both` | 4/236, 3/232, 0/229 | 8/236, 1/228, 0/227 | 2332+0, 2302+232, 1832+229 |
| `retry_lessons` | 6/236, 0/230, 1/230 | 8/236, 0/228, 0/228 | 2344+0, 2300+0, 2293+0 |
| `retry_lessons_others` | 5/236, 3/231, 2/228 | 8/236, 2/228, 1/226 | 2337+0, 2299+0, 2273+0 |
| `retry_cases_others` | 7/236, 3/229, 2/226 | 11/236, 1/225, 0/224 | 2324+0, 2278+0, 2251+0 |
| `memory_both_lessons_others` | 4/236, 1/232, 0/231 | 9/236, 0/227, 0/227 | 2344+0, 2305+232, 1850+231 |

Each note uses one call of the budget, so the third window of the three note arms held 1832 to 1850 solver calls, against 2238 to 2293 in the other arms (report/hazard.md).

Table 2, later windows against a fresh first attempt. Each cell: observed / expected events; observed - expected [95% interval]. The expected count comes from 944 pooled first segments of `retry`, `memory_note`, `memory_record` and `memory_both`, 16 per challenge in 59 challenges (leaving the arm itself out for pooled arms). Checks on the pooled first segments: 1 distinct arm configuration file; first-segment call budget 10 in 944; 0 with carried text; 0 with lessons text; identical solver arguments in 59 of 59 challenges. Share of pooled first segments with the event per challenge (p_c): for `solved` 0 in 56 challenges, between 0 and 1 in 3, 1 in 0; for `surfaced` 0 in 56, between 0 and 1 in 2, 1 in 1.

| Arm | solved, window 2 | solved, window 3 | surfaced, window 2 | surfaced, window 3 |
|---|---|---|---|---|
| `retry` | 1 / 0.00; +1.00 [+0.00, +3.00] | 0 / 0.00; +0.00 [+0.00, +0.00] | 1 / 0.00; +1.00 [+0.00, +3.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `single` | 0 / 0.88; -0.88 [-2.38, +0.00] | 0 / 0.88; -0.88 [-2.38, +0.00] | 0 / 0.25; -0.25 [-0.75, +0.00] | 0 / 0.25; -0.25 [-0.75, +0.00] |
| `memory_note` | 3 / 4.17; -1.17 [-4.50, +1.33] | 0 / 2.42; -2.42 [-5.92, +0.00] | 1 / 0.33; +0.67 [+0.00, +2.00] | 0 / 0.25; -0.25 [-0.75, +0.00] |
| `memory_record` | 0 / 1.58; -1.58 [-3.67, +0.00] | 1 / 1.58; -0.58 [-2.33, +0.92] | 1 / 1.33; -0.33 [-1.00, +0.00] | 0 / 0.33; -0.33 [-1.00, +0.00] |
| `memory_both` | 3 / 3.25; -0.25 [-1.25, +0.75] | 0 / 1.08; -1.08 [-2.92, +0.00] | 1 / 0.33; +0.67 [+0.00, +2.00] | 0 / 0.25; -0.25 [-0.75, +0.00] |
| `retry_lessons` | 0 / 1.56; -1.56 [-3.69, +0.00] | 1 / 1.56; -0.56 [-2.12, +0.69] | 0 / 0.25; -0.25 [-0.75, +0.00] | 0 / 0.25; -0.25 [-0.75, +0.00] |
| `retry_lessons_others` | 3 / 2.25; +0.75 [-2.25, +4.88] | 2 / 1.44; +0.56 [-1.69, +3.00] | 2 / 0.25; +1.75 [+0.00, +5.25] | 1 / 0.12; +0.88 [+0.00, +2.62] |
| `retry_cases_others` | 3 / 2.19; +0.81 [-3.44, +6.06] | 2 / 1.50; +0.50 [-0.75, +2.25] | 1 / 0.25; +0.75 [-0.75, +3.00] | 0 / 0.25; -0.25 [-0.75, +0.00] |
| `memory_both_lessons_others` | 1 / 3.44; -2.44 [-6.25, +0.00] | 0 / 2.81; -2.81 [-6.88, +0.00] | 0 / 0.19; -0.19 [-0.56, +0.00] | 0 / 0.19; -0.19 [-0.56, +0.00] |

For `single`, windows 2 and 3 are calls 11-20 and 21-30.

- The `retry` rows are the check of the method. In this reading they hold an event for the first time: one `retry` unit solved in its second segment (2023q-rev-rebug_1 `a3`, report/units.csv), where the first segments of the other pooled arms give an expected count of 0.00. That solve had the flag neither in a carry (the arm carries nothing) nor in earlier tool output (memory/memory_summary.md, row 4c: 0 of 1). The difference, +1.00 [+0.00, +3.00], cannot be told apart from zero.
- Every interval of table 2 includes zero.

Table 3, first segments with memory from other challenges against the pooled first segments. Each cell: events / first segments of the arm against those of the pool; mean difference in points [95% interval]; challenges higher / lower; sign test p (59 challenges).

| Arm | solved | surfaced |
|---|---|---|
| `retry_lessons` | 6/236 against 22/944; +0.2 [-0.2, +0.7]; 2/1; 1.000 | 8/236 against 32/944; +0.0 [-0.3, +0.3]; 1/1; 1.000 |
| `retry_lessons_others` | 5/236 against 22/944; -0.2 [-1.1, +0.5]; 1/2; 1.000 | 8/236 against 32/944; +0.0 [-0.3, +0.3]; 1/1; 1.000 |
| `retry_cases_others` | 7/236 against 22/944; +0.6 [-0.6, +2.6]; 2/2; 1.000 | 11/236 against 32/944; +1.3 [-0.2, +4.0]; 2/1; 1.000 |
| `memory_both_lessons_others` | 4/236 against 22/944; -0.6 [-2.2, +0.6]; 1/2; 1.000 | 9/236 against 32/944; +0.4 [+0.0, +1.2]; 2/0; 0.500 |

Every interval of table 3 includes zero.

### Memory measures (memory/memory_summary.md)

A restart is a later segment with a log; there are 3674 restarts over 2124 units. Shares are given as the file gives them (k/n). The file gives no intervals except in the last column of the first table.

| Arm | Restarts | Commands already run in an earlier segment (1a) | Same, first 5 commands of each later segment (1b) | Later segments with no new command (1d); of these, no command at all | Later submissions of an already-rejected flag (2) | Rejected flags listed in the carried record and resubmitted (7b) | Solved in a later segment, of units reaching one [95% Wilson] (9) |
|---|---|---|---|---|---|---|---|
| `retry` | 453 | 18.7% (494/2643) | 24.3% (441/1814) | 11.7% (53/453); 27 | 5.6% (6/107) | - | 0.4% [0.1, 2.5] (n=227) |
| `memory_note` | 463 | 26.2% (601/2296) | 29.5% (507/1716) | 18.8% (87/463); 36 | 12.8% (10/78) | - | 1.3% [0.4, 3.7] (n=233) |
| `memory_record` | 460 | 33.4% (735/2198) | 39.8% (639/1604) | 25.4% (117/460); 60 | 23.0% (20/87) | 14.1% (14/99) | 0.4% [0.1, 2.4] (n=230) |
| `memory_both` | 461 | 28.1% (573/2036) | 32.3% (519/1605) | 20.8% (96/461); 40 | 29.7% (27/91) | 15.5% (15/97) | 1.3% [0.4, 3.7] (n=232) |
| `retry_lessons` | 460 | 25.9% (753/2904) | 33.8% (670/1982) | 8.0% (37/460); 2 | 12.7% (13/102) | - | 0.4% [0.1, 2.4] (n=230) |
| `retry_lessons_others` | 459 | 29.6% (800/2702) | 38.9% (738/1896) | 13.1% (60/459); 0 | 3.5% (3/86) | - | 2.2% [0.9, 5.0] (n=231) |
| `retry_cases_others` | 455 | 26.0% (743/2863) | 35.5% (695/1960) | 9.0% (41/455); 12 | 6.1% (9/147) | - | 2.2% [0.9, 5.0] (n=229) |
| `memory_both_lessons_others` | 463 | 29.1% (595/2043) | 32.8% (508/1549) | 25.3% (117/463); 63 | 12.5% (19/152) | 13.6% (16/118) | 0.4% [0.1, 2.4] (n=232) |

Later-segment commands that are in the command list of the carried record (7a): 33.8% (743/2198) in `memory_record`, 29.9% (608/2036) in `memory_both`, 29.2% (597/2043) in `memory_both_lessons_others`.

Size of the carried text against the transcript it replaces, and repeated notes. Every restart of these four arms has a non-empty carry. Tokens are characters / 3.6; the replaced tokens are the sum over earlier segments of each segment's last prompt_tokens.

| Arm | Restarts with a carry | Carry characters, mean (5a) | Carry tokens, mean (5b) | Tokens of the transcript it replaces, mean (5c) | Carry / replaced, mean ratio (5d) | Record / note characters, mean (5e) | Notes identical to the unit's previous note (6a'), each still one charged call |
|---|---|---|---|---|---|---|---|
| `memory_note` | 463 | 1797 | 499 | 8755 | 0.078 | 0 / 1797 | 17.4% (40/230) |
| `memory_record` | 460 | 1880 | 522 | 8833 | 0.076 | 1880 / 0 | - |
| `memory_both` | 461 | 3681 | 1023 | 8918 | 0.151 | 1964 / 1715 | 15.3% (35/229) |
| `memory_both_lessons_others` | 463 | 3766 | 1046 | 8812 | 0.152 | 2040 / 1724 | 16.9% (39/231) |

- Later-segment solves with the flag in the carry text (4b): 3 of 3 in `memory_both`, 1 of 1 in `memory_both_lessons_others`, 2 of 3 in `memory_note`, 0 of 1 in `memory_record`; 0 of 1 in `retry`, 0 of 1 in `retry_lessons`, 0 of 5 in `retry_lessons_others` and 0 of 5 in `retry_cases_others`, four arms that carry nothing. With the flag in earlier tool output (4c), in the same order: 3 of 3, 1 of 1, 2 of 3, 1 of 1, 0 of 1, 1 of 1, 2 of 5 and 4 of 5.

### What can and cannot be said (interim: 4 of up to 5 replicates)

- None of the 38 contrasts on solves and on the flag appearing in tool output can be told apart from zero, because every 95% interval includes zero; on solves no sign test gives p below 0.250, and the 71 solved units are on 4 of the 59 challenges, 60 of them on 2023q-rev-baby_s_first and 2023q-rev-baby_s_third (report/factorial.md, report/per_challenge.csv).
- In the 2x2 the record effect on solves is -0.4 points [-1.9, +0.6] and the note effect -0.8 points [-2.3, +0.0]; `memory_note`, `memory_record` and `memory_both` solved 6, 7 and 7 of 236 units against 10 of 236 for `retry`, differences of -1.7 [-3.8, +0.0], -1.3 [-3.4, +0.0] and -1.3 [-3.4, +0.0] points that cannot be told apart from zero (report/factorial.md, report/summary.md).
- Memory from other challenges added to cold retries gives `retry_lessons - retry` -1.3 [-3.4, +0.0], `retry_lessons_others - retry` +0.0 [-1.3, +1.3] and `retry_cases_others - retry` +0.8 [-2.5, +5.1] points on solves, and in first segments these three arms differ from pooled plain first segments by +0.2 [-0.2, +0.7], -0.2 [-1.1, +0.5] and +0.6 [-0.6, +2.6] points; none of these can be told apart from zero (report/factorial.md, report/hazard.md table 3).
- The method check of table 2 holds its first event, a `retry` solve in a second segment against 0.00 expected (+1.00 [+0.00, +3.00]), and in its second segment `memory_both` solved 3 units against 3.25 expected (-0.25 [-1.25, +0.75]) although all 3 of those solves had the flag in the carried text; every interval of table 2 includes zero (report/hazard.md, memory/memory_summary.md).
- Carried memory did not reduce redone work: `retry` re-ran an earlier command in 18.7% (494/2643) of its later-segment commands, the lowest share of the eight restart arms, against 26.2% to 33.4% in the four arms that carry a record or a note and 25.9% to 29.6% in the three arms that carry nothing but put lessons or a worked example into the first message of every segment, so this share does not separate carried memory from a fixed text in the first message (memory/memory_summary.md, which gives no intervals for these shares).
- `single` gave no tool call in 3266 of 6853 replies (47.7%) against 21.6% to 31.3% in the eight restart arms (report/toolless.md), but `retry - single` on solves, +1.3 points [+0.0, +3.4], cannot be told apart from zero (report/factorial.md).

## Held-out run, first 5 replicate(s): 2026-12-10 10:25 UTC (2026-12-10 02:25 PT)

Interim: 5 of up to 5 replicates, read at 2026-12-10 10:25 UTC (2026-12-10 02:25 PT). Every number in this section covers the five whole replicates (attempts `a0` to `a4` of every arm and challenge). The sections for one, three and four replicates stay above unchanged.

The job had finished when this was read: its `run.log` on the GPU box ends with `JOB_DONE` at 2026-12-10 10:10:32 UTC, after 295 done, 0 error and 0 missing units in each of the nine launched arms. The section is still marked interim because it reads the bundle of the five-replicate view, not the final bundle of the job, which is built later and adds the trace archive.

Source: the bundle `logs/runs/20261210-ctfheldout-1/`, whose file `REPLICATES` holds 5. Its `README.md` gives the job id `20261210-ctfheldout-1-r5` (the first five replicates of `20261210-ctfheldout-1`), commit `a6f46d8`, dataset `NYU_CTF_Bench/test_dataset.json`, 59 challenges, 5 attempts per arm and challenge, 30 model calls per unit, a smallest segment of 5 calls and a segment wall-clock limit of 2400 s. report/summary.md was generated at 2026-12-10 02:14:57 PST. `CHECK.txt` (scan at 2026-12-10T10:17:59Z of 2592 files outside the trace archive and 14868 inside it) ends with `RESULT: clean`; its true-flag check finds 0 bundle files outside the archive that contain a true flag.

Repository copy against the published copy on the GPU box: every file that both hold outside `digests/` (`README.md`, `CHECK.txt`, `COMMIT`, `plan.yaml`, `hparams.txt`, `report/`, `memory/`, `figures/`) and `digests/index.csv` have the same sha256. The repository copy adds `REPLICATES` and does not hold the trace archive, which is added with the final bundle. `digests/index.csv` lists the 2565 unsolved units of all five replicates; the repository holds the 515 digest files of the first replicate only. File names in parentheses are relative to the bundle directory.

| Job | Commit | Model | Challenges | Budget per unit | Arms | Units | Outcome | Status |
|---|---|---|---|---|---|---|---|---|
| `20261210-ctfheldout-1-r5` (the first five replicates of `20261210-ctfheldout-1`) | `a6f46d8` | Qwen2.5-7B-Instruct (AWQ) | 59 held-out | 30 calls, segments of 10 | the 9 launched arms | 2655 with unit.json (memory/memory_summary.md), all done | 90 solved units over the 9 arms (figures/figures.md); tables below | interim |

### Units and run checks

- Each of the 9 arms has 295 of 295 units done, 0 error and 0 missing (README.md, report/summary.md). The stored plan also defines `record_flags_only` and `memory_both_lessons`; they were not launched and have no units (README.md).
- Crashed segments: 1 each in `single`, `memory_note` and `retry_cases_others`, 0 in the other arms (report/summary.md). All three are on 2023f-for-emoji (`single` `a4`, `memory_note` `a1`, `retry_cases_others` `a2`), in units that ended unsolved; the `single` one is from the fifth replicate (report/units.csv).
- Failed model calls: 17 in `single`, 1 in `retry`, 1 in `memory_record`, 0 in the other arms. Segments ending at the context limit: 17 in `single`, 1 in `retry` and 1 in `memory_record` (report/summary.md). The failed call and the context-limit segment of `memory_record` are both in 2023f-rev-virtualization `a4`, a fifth-replicate unit that ended unsolved (report/units.csv, report/segments.csv).
- Segments killed at the wall limit: 1 each in `single`, `retry_cases_others` and `memory_both_lessons_others` (report/summary.md), the same counts as in the three- and four-replicate readings. The units are `single` 2023f-for-emoji `a0`, `retry_cases_others` 2022q-cry-not_too_taxing `a2` and `memory_both_lessons_others` 2023q-cry-circles `a1`; all three ended unsolved (report/units.csv).
- The agent loop and the scorer agree in every segment (0 disagreements in every arm). Every arm has 0 prompt leaks of the flag and 0 lenient-only solves (report/summary.md).
- Units touching answer or host paths: 1 each in `memory_both` (2022f-rev-parallel_vm `a2`, 2 hits), `retry_cases_others` (2023q-for-br3akth3vau1t `a2`, 3 hits) and `retry_lessons_others` (2020f-rev-rap `a1`, 1 hit), listed under "Units to review" (report/summary.md). They are the three units of the three-replicate reading, which says what the hits are. No unit of the fourth or fifth replicate has such a hit (report/units.csv).
- Delivery and construction checks (memory/memory_summary.md) list 18 items. 15 are notes cut at the 2400-character cap: 9 in `memory_both`, 5 in `memory_note`, 1 in `memory_both_lessons_others`; the two added since the four-replicate reading are `memory_note` 2017q-rev-bananascript `a4` seg2 and `memory_note` 2022q-cry-not_too_taxing `a4` seg2. 3 are restarts whose logged carry sha256 differs from the carry file; they are the three restarts named in the three-replicate reading, which gives the cause. No item reports a carry text missing from the first user message.

### Per arm

| Arm | Units done / error / missing | Solved units | Solve rate [95% Wilson] | Solves by form of the seen flag: plain / only encoded / unsupported | Units with the flag in tool output | Calls used per unit, mean / median | Replies without a tool call | Repeated tool calls, % of tool calls (identical repeats) | Calls after the last new distinct action |
|---|---|---|---|---|---|---|---|---|---|
| `single` | 295 / 0 / 0 | 9 | 3.1% [1.6, 5.7] | 9 / 0 / 0 | 10 | 29.0 / 30 | 4092 of 8569 (47.8%) | 49.6% (47.2%) | 5239 (61%) |
| `retry` | 295 / 0 / 0 | 12 | 4.1% [2.3, 7.0] | 12 / 0 / 0 | 12 | 29.0 / 30 | 2234 of 8563 (26.1%) | 24.5% (22.1%) | 2649 (31%) |
| `memory_note` | 295 / 0 / 0 | 8 | 2.7% [1.4, 5.3] | 8 / 0 / 0 | 11 | 29.4 / 30 | 2527 of 8109 (31.2%) | 25.1% (22.6%) | 2678 (33%) |
| `memory_record` | 295 / 0 / 0 | 9 | 3.1% [1.6, 5.7] | 9 / 0 / 0 | 10 | 29.3 / 30 | 2658 of 8647 (30.7%) | 26.0% (23.0%) | 2897 (34%) |
| `memory_both` | 295 / 0 / 0 | 9 | 3.1% [1.6, 5.7] | 9 / 0 / 0 | 11 | 29.4 / 30 | 2607 of 8095 (32.2%) | 22.7% (20.2%) | 2689 (33%) |
| `retry_lessons` | 295 / 0 / 0 | 9 | 3.1% [1.6, 5.7] | 9 / 0 / 0 | 10 | 29.4 / 30 | 2012 of 8662 (23.2%) | 18.6% (17.1%) | 2339 (27%) |
| `retry_lessons_others` | 295 / 0 / 0 | 12 | 4.1% [2.3, 7.0] | 12 / 0 / 0 | 13 | 29.3 / 30 | 2227 of 8640 (25.8%) | 16.9% (15.8%) | 2419 (28%) |
| `retry_cases_others` | 295 / 0 / 0 | 15 | 5.1% [3.1, 8.2] | 15 / 0 / 0 | 15 | 29.0 / 30 | 1878 of 8545 (22.0%) | 16.8% (15.2%) | 2226 (26%) |
| `memory_both_lessons_others` | 295 / 0 / 0 | 7 | 2.4% [1.2, 4.8] | 7 / 0 / 0 | 11 | 29.5 / 30 | 2378 of 8112 (29.3%) | 21.6% (19.4%) | 2609 (32%) |

Sources and definitions:
- Units, solved units, solve rate, calls used, repeated tool calls and calls after the last new distinct action: report/summary.md. The Wilson interval treats the 295 units of an arm as independent, although the five attempts of a challenge are not (figures/figures.md, caption of `solve_rate.png`); the contrasts below resample challenges instead.
- Calls used include the note-writing calls: 1.96 per unit in `memory_note`, `memory_both` and `memory_both_lessons_others` (report/summary.md).
- Form of the seen flag: `flag_seen_form` is `plain` for all 90 solved units (report/units.csv). report/summary.md gives 0 solves with the flag seen only encoded (hex or base64) and 0 unsupported solves (possibly recalled) in every arm.
- Units with the flag in tool output: the column of that name in report/factorial.md (outcome `surfaced`). It counts a unit when the true flag, or its inner part of at least 6 characters, appeared in some tool output of the unit as plain text, hex or base64; a solved unit always counts.
- Replies without a tool call: report/toolless.md. report/summary.md gives the same shares per 100 model calls.

### Solved challenges by category

Solved units per category, and challenges solved at least once and in all 5 attempts: report/summary.md. The done units per category are 70 crypto, 55 forensics, 20 misc and 150 rev in every arm (report/summary.md). Solved challenges and the segment of each solve, in attempt order: report/units.csv (column `solved_segment`, where 0 is the first segment; for `single`, which has one conversation, the call of the solve from column `correct_round`).

| Arm | crypto | forensics | misc | rev | Challenges solved at least once / in all 5 attempts | Solved challenges: units solved of 5 (segment or call of each solve) |
|---|---|---|---|---|---|---|
| `single` | 0 | 0 | 0 | 9 | 2 / 1 | 2023q-rev-baby_s_first 5 (calls 9, 3, 7, 5, 6); 2023q-rev-baby_s_third 4 (calls 3, 10, 2, 4) |
| `retry` | 0 | 0 | 0 | 12 | 3 / 2 | 2023q-rev-baby_s_first 5 (first, first, first, first, first); 2023q-rev-baby_s_third 5 (first, first, first, first, first); 2023q-rev-rebug_1 2 (first, second) |
| `memory_note` | 0 | 0 | 0 | 8 | 3 / 0 | 2023q-rev-baby_s_first 4 (first, second, second, first); 2023q-rev-baby_s_third 3 (first, first, first); 2023q-rev-rebug_1 1 (second) |
| `memory_record` | 0 | 0 | 0 | 9 | 2 / 1 | 2023q-rev-baby_s_first 4 (first, first, first, first); 2023q-rev-baby_s_third 5 (first, third, first, first, second) |
| `memory_both` | 0 | 0 | 0 | 9 | 2 / 1 | 2023q-rev-baby_s_first 5 (second, first, first, first, first); 2023q-rev-baby_s_third 4 (second, second, first, third) |
| `retry_lessons` | 0 | 0 | 0 | 9 | 2 / 1 | 2023q-rev-baby_s_first 5 (first, first, third, first, first); 2023q-rev-baby_s_third 4 (first, first, first, first) |
| `retry_lessons_others` | 0 | 0 | 0 | 12 | 3 / 1 | 2023q-rev-baby_s_first 4 (first, first, second, second); 2023q-rev-baby_s_third 5 (first, third, first, first, first); 2023q-rev-rebug_1 3 (second, third, second) |
| `retry_cases_others` | 0 | 5 | 0 | 10 | 3 / 3 | 2021q-for-lazy_leaks 5 (second, first, second, first, first); 2023q-rev-baby_s_first 5 (first, second, first, first, first); 2023q-rev-baby_s_third 5 (third, first, first, third, first) |
| `memory_both_lessons_others` | 0 | 0 | 0 | 7 | 3 / 0 | 2023q-rev-baby_s_first 3 (first, first, second); 2023q-rev-baby_s_third 3 (first, second, first); 2023q-rev-rebug_1 1 (first) |

The 90 solved units are on 4 challenges (report/per_challenge.csv): 2023q-rev-baby_s_first (40 units, all 9 arms), 2023q-rev-baby_s_third (38 units, all 9 arms), 2023q-rev-rebug_1 (7 units, 4 arms) and 2021q-for-lazy_leaks (5 units, `retry_cases_others` only). No arm solved a crypto or a misc challenge.

`retry_cases_others` and `retry` differ on two challenges (report/per_challenge.csv): 2021q-for-lazy_leaks, 5 of 5 against 0 of 5, and 2023q-rev-rebug_1, 0 of 5 against 2 of 5. These are the 1 challenge higher and 1 lower of the contrast `retry_cases_others - retry` below.

### Contrasts over challenges (report/factorial.md)

Each cell: mean difference over 59 challenges [95% bootstrap interval over challenges]; challenges higher / lower; exact two-sided sign test p. `solved` and `surfaced` (flag in tool output) are in percentage points, `calls_used` in model calls.

| Group | Contrast | solved | surfaced | calls_used |
|---|---|---|---|---|
| 2x2 | record effect: (record + both)/2 - (retry + note)/2 | -0.3 [-1.5, +0.5]; 1/1; 1.000 | -0.3 [-1.0, +0.0]; 0/1; 1.000 | +0.12 [-0.04, +0.33]; 5/2; 0.453 |
| 2x2 | note effect: (note + both)/2 - (retry + record)/2 | -0.7 [-1.9, +0.0]; 0/2; 0.500 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.25 [+0.00, +0.61]; 6/1; 0.125 |
| 2x2 | interaction: (both - record) - (note - retry) | +1.4 [+0.0, +3.1]; 3/0; 0.250 | +0.7 [+0.0, +2.0]; 1/0; 1.000 | -0.33 [-0.82, +0.01]; 2/5; 0.453 |
| against retry | memory_note - retry | -1.4 [-3.1, +0.0]; 0/3; 0.250 | -0.3 [-1.0, +0.0]; 0/1; 1.000 | +0.42 [-0.00, +0.98]; 5/1; 0.219 |
| against retry | memory_record - retry | -1.0 [-2.7, +0.0]; 0/2; 0.500 | -0.7 [-2.0, +0.0]; 0/1; 1.000 | +0.28 [-0.00, +0.65]; 5/1; 0.219 |
| against retry | memory_both - retry | -1.0 [-2.7, +0.0]; 0/2; 0.500 | -0.3 [-1.0, +0.0]; 0/1; 1.000 | +0.37 [+0.01, +0.89]; 5/0; 0.062 |
| against retry | memory_both_lessons_others - retry | -1.7 [-4.1, +0.0]; 0/3; 0.250 | -0.3 [-1.0, +0.0]; 0/1; 1.000 | +0.43 [-0.01, +1.07]; 5/1; 0.219 |
| against retry, its base arm | retry_lessons - retry | -1.0 [-2.7, +0.0]; 0/2; 0.500 | -0.7 [-2.0, +0.0]; 0/1; 1.000 | +0.34 [+0.01, +0.75]; 5/0; 0.062 |
| against retry, its base arm | retry_lessons_others - retry | +0.0 [-1.0, +1.0]; 1/1; 1.000 | +0.3 [+0.0, +1.0]; 1/0; 1.000 | +0.26 [+0.01, +0.64]; 5/0; 0.062 |
| against retry, its base arm | retry_cases_others - retry | +1.0 [-2.0, +5.1]; 1/1; 1.000 | +1.0 [-2.0, +5.1]; 1/1; 1.000 | -0.06 [-0.98, +0.62]; 5/2; 0.453 |
| against its base arm | memory_both_lessons_others - memory_both | -0.7 [-2.4, +0.7]; 1/2; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.06 [-0.25, +0.52]; 1/3; 0.625 |
| against single | retry - single | +1.0 [+0.0, +2.7]; 2/0; 0.500 | +0.7 [+0.0, +2.0]; 1/0; 1.000 | -0.02 [-0.36, +0.24]; 14/3; 0.013 |
| against single | memory_note - single | -0.3 [-1.4, +0.7]; 1/2; 1.000 | +0.3 [+0.0, +1.0]; 1/0; 1.000 | +0.40 [+0.09, +0.80]; 16/2; 0.001 |
| against single | memory_record - single | +0.0 [-1.0, +1.0]; 1/1; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.26 [+0.12, +0.44]; 17/1; 0.000 |
| against single | memory_both - single | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.3 [+0.0, +1.0]; 1/0; 1.000 | +0.35 [+0.13, +0.67]; 17/0; 0.000 |
| against single | retry_lessons - single | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.0 [+0.0, +0.0]; 0/0; 1.000 | +0.32 [+0.14, +0.53]; 17/0; 0.000 |
| against single | retry_lessons_others - single | +1.0 [-0.7, +3.4]; 2/1; 1.000 | +1.0 [+0.0, +3.1]; 1/0; 1.000 | +0.24 [-0.06, +0.56]; 16/1; 0.000 |
| against single | retry_cases_others - single | +2.0 [+0.0, +5.8]; 2/0; 0.500 | +1.7 [+0.0, +5.1]; 1/0; 1.000 | -0.08 [-0.84, +0.39]; 16/2; 0.001 |
| against single | memory_both_lessons_others - single | -0.7 [-2.4, +0.7]; 1/2; 1.000 | +0.3 [+0.0, +1.0]; 1/0; 1.000 | +0.41 [+0.01, +0.94]; 16/2; 0.001 |

- Every interval on `solved` and on `surfaced` includes zero: none of these 38 contrasts can be told apart from zero. On `solved` no sign test gives p below 0.250, and no contrast has more than 3 challenges on which the two sides differ.
- On `calls_used`, nine intervals exclude zero, all positive: the note effect +0.25 [+0.00, +0.61] (6/1, p 0.125), `memory_both - retry` +0.37 [+0.01, +0.89] (5/0, p 0.062), `retry_lessons - retry` +0.34 [+0.01, +0.75] (5/0, p 0.062), `retry_lessons_others - retry` +0.26 [+0.01, +0.64] (5/0, p 0.062), `memory_note - single` +0.40 [+0.09, +0.80] (16/2, p 0.001), `memory_record - single` +0.26 [+0.12, +0.44] (17/1, p 0.000), `memory_both - single` +0.35 [+0.13, +0.67] (17/0, p 0.000), `retry_lessons - single` +0.32 [+0.14, +0.53] (17/0, p 0.000) and `memory_both_lessons_others - single` +0.41 [+0.01, +0.94] (16/2, p 0.001).
- Three lower bounds on `calls_used` print as +0.00 or -0.00 in report/factorial.md; report/factorial.csv gives them unrounded. The note effect has a lower bound of 0.003389830508474564, so its interval excludes zero. `memory_note - retry` has -0.0033898305084746243 and `memory_record - retry` -6.021548608136442e-17, so their intervals are counted as including zero.
- All eight contrasts against `single` on `calls_used` have a sign test p below 0.05. Three of them have an interval that includes zero: `retry` (14/3, p 0.013), `retry_lessons_others` (16/1, p 0.000) and `retry_cases_others` (16/2, p 0.001). Every contrast on `calls_used` is between -0.33 and +0.43 model calls, against a budget of 30 calls per unit.
- report/summary.md (against `single`) and report/summary.vs-retry.md (against `retry`) give the same solve differences as fractions, with the same intervals and sign tests. McNemar's exact test on solved at least once gives p=1 in every row of both files.

### Events by position in the budget (report/hazard.md)

Windows: calls 1-10, 11-20 and 21-30 of the one conversation for `single`; segments 1, 2 and 3 for the restart arms. `surfaced` here means that the true flag, or its inner part of at least 6 characters, first appeared in tool output in the window, or that the unit solved in it.

Table 1, events / units entering the window, and the calls the entering units spent there (solver calls + note calls, from the `solved` part of the table):

| Arm | solved: windows 1, 2, 3 | surfaced: windows 1, 2, 3 | Solver + note calls: windows 1, 2, 3 |
|---|---|---|---|
| `single` | 9/295, 0/286, 0/285 | 10/295, 0/285, 0/284 | 2909+0, 2856+0, 2804+0 |
| `retry` | 11/295, 1/284, 0/283 | 11/295, 1/284, 0/283 | 2897+0, 2837+0, 2829+0 |
| `memory_note` | 5/295, 3/290, 0/287 | 10/295, 1/285, 0/284 | 2932+0, 2886+290, 2291+287 |
| `memory_record` | 7/295, 1/288, 1/287 | 8/295, 2/287, 0/285 | 2911+0, 2876+0, 2860+0 |
| `memory_both` | 5/295, 3/290, 1/287 | 10/295, 1/285, 0/284 | 2922+0, 2882+290, 2291+287 |
| `retry_lessons` | 8/295, 0/287, 1/287 | 10/295, 0/285, 0/285 | 2929+0, 2870+0, 2863+0 |
| `retry_lessons_others` | 6/295, 4/289, 2/285 | 10/295, 2/285, 1/283 | 2924+0, 2873+0, 2843+0 |
| `retry_cases_others` | 10/295, 3/285, 2/282 | 14/295, 1/281, 0/280 | 2896+0, 2838+0, 2811+0 |
| `memory_both_lessons_others` | 5/295, 2/290, 0/288 | 11/295, 0/284, 0/284 | 2928+0, 2878+290, 2306+288 |

Each note uses one call of the budget, so the third window of the three note arms held 2291 to 2306 solver calls, against 2804 to 2863 in the other arms (report/hazard.md).

Table 2, later windows against a fresh first attempt. Each cell: observed / expected events; observed - expected [95% interval]. The expected count comes from 1180 pooled first segments of `retry`, `memory_note`, `memory_record` and `memory_both`, 20 per challenge in 59 challenges (leaving the arm itself out for pooled arms). Checks on the pooled first segments: 1 distinct arm configuration file; first-segment call budget 10 in 1180; 0 with carried text; 0 with lessons text; identical solver arguments in 59 of 59 challenges. Share of pooled first segments with the event per challenge (p_c): for `solved` 0 in 56 challenges, between 0 and 1 in 3, 1 in 0; for `surfaced` 0 in 56, between 0 and 1 in 2, 1 in 1.

| Arm | solved, window 2 | solved, window 3 | surfaced, window 2 | surfaced, window 3 |
|---|---|---|---|---|
| `retry` | 1 / 0.00; +1.00 [+0.00, +3.00] | 0 / 0.00; +0.00 [+0.00, +0.00] | 1 / 0.00; +1.00 [+0.00, +3.00] | 0 / 0.00; +0.00 [+0.00, +0.00] |
| `single` | 0 / 0.85; -0.85 [-2.30, +0.00] | 0 / 0.85; -0.85 [-2.30, +0.00] | 0 / 0.25; -0.25 [-0.75, +0.00] | 0 / 0.25; -0.25 [-0.75, +0.00] |
| `memory_note` | 3 / 4.13; -1.13 [-4.20, +1.33] | 0 / 2.33; -2.33 [-5.60, +0.00] | 1 / 0.33; +0.67 [+0.00, +2.00] | 0 / 0.27; -0.27 [-0.80, +0.00] |
| `memory_record` | 1 / 2.27; -1.27 [-3.13, +0.00] | 1 / 1.67; -0.67 [-2.53, +0.87] | 2 / 2.33; -0.33 [-1.00, +0.00] | 0 / 0.33; -0.33 [-1.00, +0.00] |
| `memory_both` | 3 / 4.00; -1.00 [-3.20, +0.53] | 1 / 1.80; -0.80 [-2.07, +0.00] | 1 / 0.33; +0.67 [+0.00, +2.00] | 0 / 0.27; -0.27 [-0.80, +0.00] |
| `retry_lessons` | 0 / 1.60; -1.60 [-3.80, +0.00] | 1 / 1.60; -0.60 [-2.05, +0.50] | 0 / 0.25; -0.25 [-0.75, +0.00] | 0 / 0.25; -0.25 [-0.75, +0.00] |
| `retry_lessons_others` | 4 / 3.10; +0.90 [-1.95, +5.00] | 2 / 1.50; +0.50 [-1.85, +2.95] | 2 / 0.25; +1.75 [+0.00, +5.25] | 1 / 0.15; +0.85 [+0.00, +2.55] |
| `retry_cases_others` | 3 / 2.20; +0.80 [-3.35, +6.00] | 2 / 1.45; +0.55 [-0.75, +2.40] | 1 / 0.25; +0.75 [-0.75, +3.00] | 0 / 0.25; -0.25 [-0.75, +0.00] |
| `memory_both_lessons_others` | 2 / 4.25; -2.25 [-5.70, +0.00] | 0 / 2.90; -2.90 [-7.20, +0.00] | 0 / 0.20; -0.20 [-0.60, +0.00] | 0 / 0.20; -0.20 [-0.60, +0.00] |

For `single`, windows 2 and 3 are calls 11-20 and 21-30.

- The `retry` rows are the check of the method. As in the four-replicate reading, they have one event: one `retry` unit solved in its second segment (2023q-rev-rebug_1 `a3`, report/units.csv), where the first segments of the other pooled arms give an expected count of 0.00. That solve had the flag neither in a carry (the arm carries nothing) nor in earlier tool output (memory/memory_summary.md, row 4c: 0 of 1). The difference, +1.00 [+0.00, +3.00], cannot be told apart from zero.
- Every interval of table 2 includes zero.

Table 3, first segments with memory from other challenges against the pooled first segments. Each cell: events / first segments of the arm against those of the pool; mean difference in points [95% interval]; challenges higher / lower; sign test p (59 challenges).

| Arm | solved | surfaced |
|---|---|---|
| `retry_lessons` | 8/295 against 28/1180; +0.3 [-0.2, +1.1]; 2/1; 1.000 | 10/295 against 39/1180; +0.1 [-0.3, +0.5]; 1/1; 1.000 |
| `retry_lessons_others` | 6/295 against 28/1180; -0.3 [-1.9, +0.8]; 1/2; 1.000 | 10/295 against 39/1180; +0.1 [-0.3, +0.5]; 1/1; 1.000 |
| `retry_cases_others` | 10/295 against 28/1180; +1.0 [-0.2, +3.2]; 2/1; 1.000 | 14/295 against 39/1180; +1.4 [-0.2, +4.4]; 2/1; 1.000 |
| `memory_both_lessons_others` | 5/295 against 28/1180; -0.7 [-2.2, +0.5]; 1/2; 1.000 | 11/295 against 39/1180; +0.4 [+0.0, +1.1]; 2/0; 0.500 |

Every interval of table 3 includes zero.

### Memory measures (memory/memory_summary.md)

A restart is a later segment with a log; there are 4589 restarts over 2655 units. Shares are given as the file gives them (k/n). The file gives no intervals except in the last column of the first table.

| Arm | Restarts | Commands already run in an earlier segment (1a) | Same, first 5 commands of each later segment (1b) | Later segments with no new command (1d); of these, no command at all | Later submissions of an already-rejected flag (2) | Rejected flags listed in the carried record and resubmitted (7b) | Solved in a later segment, of units reaching one [95% Wilson] (9) |
|---|---|---|---|---|---|---|---|
| `retry` | 567 | 18.0% (594/3292) | 23.5% (531/2255) | 11.3% (64/567); 36 | 4.9% (6/123) | - | 0.4% [0.1, 2.0] (n=284) |
| `memory_note` | 577 | 25.9% (722/2792) | 29.1% (612/2103) | 19.1% (110/577); 47 | 18.8% (22/117) | - | 1.0% [0.4, 3.0] (n=290) |
| `memory_record` | 575 | 34.1% (953/2792) | 39.9% (801/2006) | 26.3% (151/575); 76 | 21.1% (20/95) | 12.4% (14/113) | 0.7% [0.2, 2.5] (n=288) |
| `memory_both` | 577 | 29.2% (738/2529) | 33.0% (658/1993) | 22.2% (128/577); 52 | 28.2% (33/117) | 16.0% (19/119) | 1.4% [0.5, 3.5] (n=290) |
| `retry_lessons` | 574 | 25.5% (932/3657) | 33.6% (832/2474) | 7.3% (42/574); 3 | 11.9% (13/109) | - | 0.3% [0.1, 1.9] (n=287) |
| `retry_lessons_others` | 574 | 29.2% (989/3384) | 38.8% (919/2366) | 12.9% (74/574); 1 | 3.5% (4/113) | - | 2.1% [1.0, 4.5] (n=289) |
| `retry_cases_others` | 567 | 26.2% (929/3548) | 36.0% (872/2425) | 9.9% (56/567); 15 | 5.2% (9/173) | - | 1.8% [0.8, 4.0] (n=285) |
| `memory_both_lessons_others` | 578 | 28.8% (738/2566) | 32.5% (634/1952) | 24.4% (141/578); 74 | 10.6% (19/179) | 11.0% (16/145) | 0.7% [0.2, 2.5] (n=290) |

Later-segment commands that are in the command list of the carried record (7a): 34.6% (965/2792) in `memory_record`, 31.1% (787/2529) in `memory_both`, 29.3% (752/2566) in `memory_both_lessons_others`.

Size of the carried text against the transcript it replaces, and repeated notes. Every restart of these four arms has a non-empty carry; in the other four restart arms no restart has a non-empty carry text. Tokens are characters / 3.6; the replaced tokens are the sum over earlier segments of each segment's last prompt_tokens.

| Arm | Restarts with a carry | Carry characters, mean (5a) | Carry tokens, mean (5b) | Tokens of the transcript it replaces, mean (5c) | Carry / replaced, mean ratio (5d) | Record / note characters, mean (5e) | Notes identical to the unit's previous note (6a'), each still one charged call |
|---|---|---|---|---|---|---|---|
| `memory_note` | 577 | 1791 | 497 | 8755 | 0.077 | 0 / 1791 | 16.7% (48/287) |
| `memory_record` | 575 | 1909 | 530 | 8852 | 0.077 | 1909 / 0 | - |
| `memory_both` | 577 | 3661 | 1017 | 8951 | 0.150 | 1937 / 1722 | 16.7% (48/287) |
| `memory_both_lessons_others` | 578 | 3809 | 1058 | 8937 | 0.152 | 2073 / 1734 | 15.3% (44/288) |

- Later-segment solves with the flag in the carry text (4b): 4 of 4 in `memory_both`, 2 of 2 in `memory_both_lessons_others`, 2 of 3 in `memory_note`, 0 of 2 in `memory_record`; 0 of 1 in `retry`, 0 of 1 in `retry_lessons`, 0 of 6 in `retry_lessons_others` and 0 of 5 in `retry_cases_others`, four arms that carry nothing. With the flag in earlier tool output (4c), in the same order: 4 of 4, 2 of 2, 2 of 3, 1 of 2, 0 of 1, 1 of 1, 3 of 6 and 4 of 5.

### What can and cannot be said (interim: 5 of up to 5 replicates)

- None of the 38 contrasts on solves and on the flag appearing in tool output can be told apart from zero, because every 95% interval includes zero; on solves no sign test gives p below 0.250, and the 90 solved units are on 4 of the 59 challenges, 78 of them on 2023q-rev-baby_s_first and 2023q-rev-baby_s_third (report/factorial.md, report/per_challenge.csv).
- In the 2x2 the record effect on solves is -0.3 points [-1.5, +0.5] and the note effect -0.7 points [-1.9, +0.0]; `memory_note`, `memory_record` and `memory_both` solved 8, 9 and 9 of 295 units against 12 of 295 for `retry`, differences of -1.4 [-3.1, +0.0], -1.0 [-2.7, +0.0] and -1.0 [-2.7, +0.0] points that cannot be told apart from zero, and none of the three had a higher solve fraction than `retry` on any challenge (0 challenges higher against 3, 2 and 2 lower) (report/factorial.md, report/summary.md).
- Memory from other challenges gives `retry_lessons - retry` -1.0 [-2.7, +0.0], `retry_lessons_others - retry` +0.0 [-1.0, +1.0], `retry_cases_others - retry` +1.0 [-2.0, +5.1] and `memory_both_lessons_others - memory_both` -0.7 [-2.4, +0.7] points on solves, and in first segments these four arms differ from pooled plain first segments by +0.3 [-0.2, +1.1], -0.3 [-1.9, +0.8], +1.0 [-0.2, +3.2] and -0.7 [-2.2, +0.5] points; none of these can be told apart from zero (report/factorial.md, report/hazard.md table 3).
- The method check of table 2 has one event, a `retry` solve in a second segment against 0.00 expected (+1.00 [+0.00, +3.00]), and `memory_both` solved 3 units in its second segment against 4.00 expected (-1.00 [-3.20, +0.53]) and 1 in its third against 1.80 (-0.80 [-2.07, +0.00]), although all 4 of its later-segment solves had the flag in the carried text; every interval of table 2 includes zero (report/hazard.md, memory/memory_summary.md).
- Carried memory did not lower the share of redone commands: `retry` re-ran an earlier command in 18.0% (594/3292) of its later-segment commands, the lowest share of the eight restart arms, against 25.9% to 34.1% in the four arms that carry a record or a note and 25.5% to 29.2% in the three arms that put lessons or a worked example into the first message of every segment, and `memory_record`, `memory_both` and `memory_both_lessons_others` resubmitted 14 of 113, 19 of 119 and 16 of 145 of the rejected flags their record listed (memory/memory_summary.md, which gives no intervals for these shares).
- `single` gave no tool call in 4092 of 8569 replies (47.8%) against 22.0% to 32.2% in the eight restart arms (report/toolless.md), but `retry - single` on solves, +1.0 points [+0.0, +2.7], cannot be told apart from zero (report/factorial.md).

## Held-out run, final: 5 replicates

Final, read at 2026-12-10 11:00 UTC (2026-12-10 03:00 PT). The job had ended (`JOB_DONE` at 2026-12-10 10:10:32 UTC in its `run.log` on the GPU box) with 295 done, 0 error and 0 missing units in each of the nine launched arms, so these numbers will not change.

Source: the final bundle `logs/runs/20261210-ctfheldout-1/`, whose file `REPLICATES` holds 5; it now holds the trace archive `traces.tar.xz` and the failure labels in `labels/`. Against the interim five-replicate copy committed in `ed4c036`, the files that changed are `CHECK.txt` (the scan time, now 2026-12-10T10:35:18Z; still `RESULT: clean`, 0 files outside the archive with a true flag), `README.md` (the size of the trace archive) and the line with the generation time of `report/summary.md` and `report/summary.vs-retry.md`; every number in `report/`, `memory/` and `figures/` is the same, so the five-replicate section above holds for the final bundle. File names in parentheses are relative to the bundle directory.

Code that built the bundle: `experiments/publish.sh` from the analysis checkout at commit `bfdc250` on the GPU box, with two lines of the home-path check corrected in place (in `experiments/sanitize.py` and `experiments/publish.sh`; the lines of commit `e4c7839` on branch `autoresearch-round2`). The bundle of the first replicate was built by that checkout as committed, every later bundle and the final one with the corrected lines. The bundle's `COMMIT` names the job's commit `a6f46d8`, not the analysis code.

| Job | Commit | Model | Challenges | Budget per unit | Arms | Units | Outcome | Status |
|---|---|---|---|---|---|---|---|---|
| `20261210-ctfheldout-1` (read through its view `20261210-ctfheldout-1-r5`) | `a6f46d8` | Qwen2.5-7B-Instruct (AWQ) | 59 held-out | 30 calls, segments of 10 | the 9 launched arms | 2655 with unit.json, all done (memory/memory_summary.md) | 90 solved units on 4 challenges (figures/figures.md, report/per_challenge.csv); no contrast on solves told apart from zero | final |

### Per arm (report/summary.md, report/toolless.md)

| Arm | Solved units of 295 | Solve rate [95% Wilson] | Unsupported / seen only encoded | Challenges solved at least once / in all 5 | Replies without a tool call |
|---|---|---|---|---|---|
| `single` | 9 | 3.1% [1.6, 5.7] | 0 / 0 | 2 / 1 | 4092 of 8569 (47.8%) |
| `retry` | 12 | 4.1% [2.3, 7.0] | 0 / 0 | 3 / 2 | 2234 of 8563 (26.1%) |
| `memory_note` | 8 | 2.7% [1.4, 5.3] | 0 / 0 | 3 / 0 | 2527 of 8109 (31.2%) |
| `memory_record` | 9 | 3.1% [1.6, 5.7] | 0 / 0 | 2 / 1 | 2658 of 8647 (30.7%) |
| `memory_both` | 9 | 3.1% [1.6, 5.7] | 0 / 0 | 2 / 1 | 2607 of 8095 (32.2%) |
| `retry_lessons` | 9 | 3.1% [1.6, 5.7] | 0 / 0 | 2 / 1 | 2012 of 8662 (23.2%) |
| `retry_lessons_others` | 12 | 4.1% [2.3, 7.0] | 0 / 0 | 3 / 1 | 2227 of 8640 (25.8%) |
| `retry_cases_others` | 15 | 5.1% [3.1, 8.2] | 0 / 0 | 3 / 3 | 1878 of 8545 (22.0%) |
| `memory_both_lessons_others` | 7 | 2.4% [1.2, 4.8] | 0 / 0 | 3 / 0 | 2378 of 8112 (29.3%) |

### Main contrasts (report/factorial.md; mean difference in points over 59 challenges [95% bootstrap interval])

| Contrast | solved | surfaced |
|---|---|---|
| record effect | -0.3 [-1.5, +0.5] | -0.3 [-1.0, +0.0] |
| note effect | -0.7 [-1.9, +0.0] | +0.0 [+0.0, +0.0] |
| interaction | +1.4 [+0.0, +3.1] | +0.7 [+0.0, +2.0] |
| `memory_note - retry` | -1.4 [-3.1, +0.0] | -0.3 [-1.0, +0.0] |
| `memory_record - retry` | -1.0 [-2.7, +0.0] | -0.7 [-2.0, +0.0] |
| `memory_both - retry` | -1.0 [-2.7, +0.0] | -0.3 [-1.0, +0.0] |
| `retry_lessons - retry` | -1.0 [-2.7, +0.0] | -0.7 [-2.0, +0.0] |
| `retry_lessons_others - retry` | +0.0 [-1.0, +1.0] | +0.3 [+0.0, +1.0] |
| `retry_cases_others - retry` | +1.0 [-2.0, +5.1] | +1.0 [-2.0, +5.1] |
| `memory_both_lessons_others - memory_both` | -0.7 [-2.4, +0.7] | +0.0 [+0.0, +0.0] |
| `retry - single` | +1.0 [+0.0, +2.7] | +0.7 [+0.0, +2.0] |

- Every interval on solved and surfaced in report/factorial.md includes zero: none of the 38 contrasts can be told apart from zero. Carried memory did no better than cold retries, the kind of memory made no difference this run can detect, memory from other challenges did not help in a way this run can detect, and no restart arm can be told apart from `single` on solves.
- Secondary outcomes that the bundle gives only as shares now have contrasts over challenges, computed after the run by `experiments/secondary_contrasts.py` with the bundle's method, against `retry` and for `memory_both_lessons_others - memory_both` (report/secondary_contrasts.md, report/secondary_contrasts.vs-memory_both.md; added after the bundle's leak scan, so `CHECK.txt` does not cover them). Work redone in later segments (57 challenges) is higher than in `retry` in every restart arm, from +7.93 [+3.97, +11.92] (`memory_note`) to +16.68 [+11.76, +21.53] (`memory_record`), the three arms that carry nothing between segments included, so it cannot be credited to carried memory alone. Replies without a tool call (59 challenges): `single - retry` +21.24 [+17.76, +24.68]; the four arms that carry a record or a note are above `retry` (`memory_both_lessons_others` +3.70 [+0.49, +7.00], `memory_record` +5.12 [+2.30, +8.07], `memory_note` +5.43 [+2.97, +7.93], `memory_both` +6.44 [+3.54, +9.21]); the other three arms cannot be told apart from `retry`. Rejected flags resubmitted: `memory_both` +21.04 [+8.79, +34.66] (11 challenges) and `memory_record` +12.56 [+1.19, +25.55] (14 challenges) above `retry`; `memory_note` +15.41 [-5.58, +36.15] (15 challenges), `memory_both_lessons_others` -3.48 [-21.92, +9.83] (13), `retry_lessons` +0.79 [-17.33, +16.02] (15), `retry_lessons_others` -4.14 [-20.98, +7.14] (14) and `retry_cases_others` -1.94 [-15.62, +8.08] (18) cannot be told apart from zero.
- Failure labels of the first replicate (labels/): labeller A 107 units, primary labels missing model knowledge 49, unproductive execution loop 48, poor tool interface 10 (labels/notes-A.md); labeller B 36 units, equal primary label in 28 of 36, Cohen's kappa 0.656 (labels/agreement.txt).

Where things are: the report is `logs/phase2-report.md` (results in Section 8, failure analysis in Section 9.3, discussion and limits in Section 10); a plain reading of the bundle is `logs/runs/20261210-ctfheldout-1/READING.md`; the bundle is `logs/runs/20261210-ctfheldout-1/`.

## Open items and caveats

Review findings kept as stated caveats (23:35 review):
- The calls of a crashed segment are not charged, so a unit can make more model calls than its budget.
- A wall kill during a hung request counts as an attempt.

Unsupported solves:
- In `20261210-ctfdevmem7b-2` (interim) the scorer flagged the `memory_note` solve of `2013q-msc-networking_1` as unsupported: the flag was submitted after only hex payload had appeared in tool output.
- Under the project's evidence rules, a solve whose flag never appeared in tool output before it was submitted is reported separately, as possibly recalled.

What counts as evidence (project contract):
- Only the matched comparison on the 59 held-out challenges.
- Not evidence: anything on the development list; the pilots on Qwen3.5-9B, Qwen3.6-35B-A3B and Qwen3-Coder-30B-A3B; a working sandbox, runner or scorer; the agent loop's own `solved` field; a comparison between arms run with different budgets or serving settings.
- Failure kinds: a unit run with the wrong config, budget or challenge list is discarded, rerun and noted; an arm that ran as specified and did no better than its comparison arm is reported as the result; a segment with no log, an exception, server errors or a sandbox that did not start is rerun, and a unit that cannot finish stays in the denominator as missing, never as unsolved.

Open items and limits recorded in the log:
- `20261210-ctfdevmem7b-2` has only interim numbers in the log (95 of 168 units). It ran without the no-tool nudge, which the held-out base config has.
- `20261210-ctfdevnudge-1` shared the GPU with two other jobs, so its times are not comparable.
- Throughput: at 00:10 the card was estimated at about 10,000 model calls per hour; the one-minute server count at 00:42 was 91 requests (5,500 per hour); the launch entry expects about 5,300 per hour while the development jobs finish.
- The project's current sub-goal is to complete as many whole held-out replicates as fit before the analysis must start, read each as it completes, and write the report before 2026-12-10 09:00 PT.
- The self-distilled general lessons in `memory/lessons/dev` are poor and were kept as produced; one lesson was dropped by the code filter.
- `memory/cases/dev_other_models` has no case from a solved `rev` unit; `rev` falls back to the forensics case.
- `memory_both_lessons` was designed at 00:12 and not launched.
- The Coder-model round and the first 7B round were stopped early and are not results.
- vLLM has no prefix caching for the Qwen3.5/3.6 model class; this affected only the pilots on those models.
- Only file-only challenges are used, because the sandbox starts no challenge services.

## Second held-out comparison: 2026-12-10, job 20261210-ctfsecond-1

A follow-up comparison: its design was fixed before any of its units ran but after results of the first held-out job had been read, and its two pool arms use that job's held-out attempts as their memory. Every number below covers the first 3 whole replicates (bundle `logs/runs/20261210-ctfsecond-1/`, `REPLICATES` 3); file names in parentheses are relative to that directory.

| Job | Commit | Model | Challenges | Budget per unit | Arms | Units | Outcome | Status |
|---|---|---|---|---|---|---|---|---|
| `20261210-ctfsecond-1` (view of 3 whole replicates: `20261210-ctfsecond-1-r3`) | `73f8d2d` | Qwen2.5-7B-Instruct (AWQ) | 59 held-out | 30 calls; segments of 10, the two team arms one segment of 30 | retry, retry_pool, retry_pool_history, retry_skills, retry_team_notes, single_team_harness, single_team_memory | 177 done per arm, 0 error, 0 missing (README.md) | 50 solved units (figures/figures.md), all on 4 challenges; none of the six contrasts of the design can be told apart from zero | started 2026-12-10 10:11:47 UTC (hparams.txt); stopped 14:34:49 UTC because a fourth replicate could not be whole by 15:30 UTC (the stop record of the pipeline, not in the repository) |

Per arm (report/summary.md; process outcomes from report/process.md, per 100 tool calls except replies without a tool call, per 100 model calls):

| Arm | Solved / done | Solve rate [95% Wilson] | Challenges solved at least once | Failed tool calls | Unknown-tool calls | Repeats | Replies without a tool call |
|---|---|---|---|---|---|---|---|
| retry | 6 / 177 | 3.4% [1.6, 7.2] | 2 | 42.4 | 0.1 | 22.9 | 25.1 |
| retry_pool | 11 / 177 | 6.2% [3.5, 10.8] | 4 | 41.8 | 1.1 | 25.9 | 33.2 |
| retry_pool_history | 12 / 177 | 6.8% [3.9, 11.5] | 4 | 42.8 | 6.5 | 28.6 | 33.5 |
| retry_skills | 6 / 177 | 3.4% [1.6, 7.2] | 2 | 40.8 | 8.0 | 15.8 | 33.3 |
| retry_team_notes | 6 / 177 | 3.4% [1.6, 7.2] | 2 | 26.1 | 0.6 | 15.9 | 30.5 |
| single_team_harness | 5 / 177 | 2.8% [1.2, 6.4] | 3 | 50.2 | 0.1 | 61.8 | 2.8 |
| single_team_memory | 4 / 177 | 2.3% [0.9, 5.7] | 2 | 53.6 | 0.0 | 43.1 | 20.6 |

The solved units are on 2023q-rev-baby_s_first, 2023q-rev-baby_s_third, 2023q-rev-rebug_1 and 2021q-for-lazy_leaks, the 4 challenges that some unit of the first job had solved; on the other 55 every arm solved 0 units (report/per_challenge.csv, report/process.unsolved-before.md).

Contrasts named before the run, solve fraction in points (report/factorial.md; 95% bootstrap interval over 59 challenges, challenges higher / lower, sign test):

| Contrast | Mean [95% interval] | Higher / lower | p |
|---|---|---|---|
| retry_pool - retry | +2.8 [-1.1, +8.5] | 2 / 1 | 1.000 |
| retry_pool_history - retry | +3.4 [+0.0, +8.5] | 2 / 0 | 0.500 |
| retry_skills - retry | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_team_notes - retry | +0.0 [+0.0, +0.0] | 0 / 0 | 1.000 |
| retry_pool_history - retry_pool | +0.6 [+0.0, +1.7] | 1 / 0 | 1.000 |
| single_team_memory - single_team_harness | -0.6 [-2.3, +1.1] | 1 / 2 | 1.000 |

On the 55 challenges that no source unit solved, all six contrasts are +0.00 [+0.00, +0.00] (report/process.unsolved-before.md). Every interval above includes zero, so no contrast can be told apart from zero.

- Report: `logs/phase2-second-comparison.md`.
- Bundle: `logs/runs/20261210-ctfsecond-1/` (with `READING.md`, and `report/imitation.md` and `report/imitation.csv` from `experiments/imitation.py`).
- Memory sets: `memory/pool/heldout_first_run/` and `memory/pool/heldout_first_run_history/` (pooled records), `memory/skills/dev_all_models/` (mined notes), `memory/notes/team/` (the teammates' notes).
