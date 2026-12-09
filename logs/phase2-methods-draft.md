<!--
Phase 2 report DRAFT, methods half. Written 2026-12-09 from the code on branch `autoresearch`
(commit 0fcadc1) and the team's earlier records, before any held-out result existed.
Sections 1, 8, 9 and 10 hold placeholders; every unknown is written [[...]].
Sources of every number: Appendix B. Rubric coverage: Appendix A.

Open checks before submission (not yet verifiable from the workstation):
1. experiments/facts.py takes the flag wrapper from the `flag_format` field of the record the runner
   passes (the dataset JSON entry without `flag`). If the dataset entries have no `flag_format`
   field, only `flag{...}` strings are recognised as flag-shaped (Section 5, item 2). Check one
   entry of test_dataset.json on the server.
2. The exact `vllm serve` command and the condition behind "about 45 tokens/s per request" are not
   recorded in any file (Section 3.1, Section 11 step 2).
3. The `run_command` tool description says "persistent across calls", while the prompt says
   background processes and shell variables do not persist (Sections 3.3, 3.4).
-->

# Resource-Bounded CTF Agents, Phase 2: Restarts That Keep Verified Observations

Team: Jackie Liu, Benjamin Yu, Steven Zhang · Option 7 · Repo:
https://github.com/StrawberrysAdvanture/cse291-ctf-agent, branch `autoresearch`

> Research question. At a fixed total budget of model calls per challenge, does splitting the
> budget into restarts that carry forward what the environment returned (rejected flags,
> flag-shaped strings seen in output, the commands run with their results, the files written)
> solve more held-out challenges than one long attempt, and more than cold retries of the same
> budget?

## 1. Summary

```
[[SUMMARY. Held-out list, [[K]] units per (arm, challenge), [[B]] model calls per unit.
  1. Solve rate per arm (single, retry, restart): solved units / done units, 95% Wilson interval.
  2. restart minus retry: mean difference in per-challenge solve fraction, 95% bootstrap
     interval, sign test p, McNemar p.
  3. restart minus single: the same four statistics.
  4. Ablations: restart minus restart-nocmds, restart minus restart-summary (same statistics).
  5. Calls after the last new distinct action, % of calls used, per arm; number of solves
     flagged unsupported (possibly recalled).]]
```

## 2. Where this round starts from

The team's Phase 1 agent ran Qwen2.5-7B-Instruct (4-bit AWQ) on vLLM 0.7.3, with tool calls
written as XML in the reply text, 20 model calls and 900 s per attempt, and three attempts per
challenge. It solved 0 of 30 development attempts (0 of 10 challenges) and 1 of 60 held-out
attempts (1 of 20 challenges). On AWS the same model solved 0 of 57 development challenges at
three rounds (four model calls) per challenge, both with the original harness and with its
mechanical fixes (lenient parsing, output caps, repeat notes, nudges; McNemar p = 1.000). A later
local run with working memory and hand-written mistake notes solved 1 of 10 development
challenges, one whose notes had been written from its own logs. In a re-run of the single held-out
solve with identical token counts, the flag appeared in `strings` output four rounds before the
agent submitted it.

The measured losses were these. In Phase 1, 57% of 1,647 model rounds executed no tool call, many
of them through format slips in the XML calls, and about 50% of replies stopped at the 1,024-token
cap. About 1,160 tool calls repeated an earlier call whose output had already been returned. On
AWS, 44.0% of tool calls were repeats with the original harness and 54.5% after the fixes, and
after a note told the model that a call was a repeat, the next reply repeated a noted call in 51
of 76 cases. Eleven of the 89 failed Phase 1 attempts ended at the context limit; in 8 of them a
single round added more than 20,000 tokens. Flags present in tool output were not recognised
(`2015q-cry-eps`) or were submitted late (the one held-out solve). No run compared fixed retries,
no state crossed attempts, and no comparison held the total budget equal. This round kept the
team's output cap in every arm, moved every arm to native tool calls with a newer model, which
removes the XML format, and added one execution mechanism: restarts that discard the action
history and keep the environment's records, compared with one long attempt and with cold retries
at the same budget.

## 3. Setup

### 3.1 Model and serving

- Model: [[MODEL]], served by vLLM 0.19.1 on one NVIDIA RTX A6000 (48 GB) with a 32,768-token
  context. The model was chosen on development challenges between Qwen3.5-9B (bf16) and
  Qwen3.6-35B-A3B (FP8): [[MODEL-REASON]].
- Serving measured for Qwen3.5-9B: served as `qwen3.5-9b`; GPU memory fraction 0.90; at most 64
  concurrent sequences; multi-token prediction with 2 speculative tokens; KV cache 178,976 tokens;
  about 45 tokens/s per request and 649 tokens/s summed over 16 concurrent requests (544 tokens/s
  before multi-token prediction was enabled). [[SERVING: the same figures for [[MODEL]] if it is
  not Qwen3.5-9B]]
- Tool calls: native. The harness sends the tool schemas with every request (`tools=`,
  `tool_choice="auto"`); vLLM applies the model's chat template and parses calls with the
  `qwen3_coder` tool-call parser and the `qwen3` reasoning parser.
- Sampling: temperature 0.6, top_p 0.95, at most 4,096 tokens per reply including the reasoning
  phase; reasoning phase [[THINKING: on | off]], chosen on the development pilot (Section 3.5); no
  seed is sent.
- Reasoning in the history: each earlier reply is sent back with its reasoning in the field
  `reasoning`, which the Qwen3.5 chat template expects inside a chain of tool calls. With
  Qwen3.5-9B and without that field, 5 and 6 of 12 replies that followed a tool result (two
  measurements) put their tool call inside an unclosed reasoning block, so the server returned no
  tool call; with the field, 0 of 12 did. When a reply still has no content, no parsed tool call
  and a tool call inside its reasoning text, the harness recovers the call, runs it and counts it.
- Access: the server listens on 127.0.0.1 only and requires a key. The runner reads the key from a
  file and gives it to each solver process only in the environment variable `VLLM_API_KEY`; a plan
  that puts the key in its `env` section is refused. All arms use the same server process.

### 3.2 Sandbox

The GPU host has Docker installed, but our account may not use it. The agent's commands therefore
run in a rootless container built from Linux user namespaces with bubblewrap. The image is the
repository's Dockerfile (`ctfenv`) plus an offline layer (`ctfenv-offline`) that preinstalls tools
a player would otherwise install on demand (binutils, ltrace, strace, binwalk, foremost, exiftool,
steghide, tshark, ImageMagick, pycryptodome, z3, sympy, capstone, unicorn, ROPgadget and others).
A committed script built it without a daemon or root with Charliecloud 0.38 (`ch-image build
--force=seccomp`) into a 6.2 GB directory tree, and a committed smoke test that runs the harness's
bubblewrap command shape passed 11 of 11 checks (identity, Python imports, 18 tools, 32- and 64-bit
compilation, no network, no host paths, read-only root with persistent home and `/tmp`, read-only
Python environment, processes killed on timeout, the process limit, start-up time). Every segment
(Section 4) gets a new sandbox.

The build deviated from the Dockerfiles in four recorded ways. The third-party ctftools installer
in the base Dockerfile ran but installed almost nothing, because its own `apt-get` calls fail under
ch-image, so metasploit, john, hashcat and the wordlist packages are absent (exiftool, binwalk and
steghide come from the offline layer); an inserted step removes the broken apt source lists it
left. ch-image ignores `USER`, so later steps ran as the namespace's root; every file still appears
owned by the sandbox user. The setuid and world-writable bits in the image tree were removed,
without effect inside bubblewrap. A faster apt mirror was used during the build and the stock
source list restored. No package named in either Dockerfile is missing. Apt and PyPI versions are
not pinned.

Table 1. What the agent can and cannot reach.

| Item | In the sandbox |
|---|---|
| Root file system | The image, read-only |
| `/home/ctfplayer`, `/tmp` | New empty directories per segment; writable; kept between the commands of that segment |
| Challenge files | Only the files listed in the challenge's `challenge.json`, copied to `~/ctf_files` |
| Network | A new, empty network namespace with loopback only: no model server, no internet, no other host |
| Name resolution | An `/etc/hosts` written by the harness maps `localhost` to loopback (the image's own file is empty) |
| Host files | None mounted: not the benchmark checkout, the answer keys, the logs or the harness user's home |
| Privileges | User 1000 in a user namespace; no root; nothing can be installed |
| Processes | Each command is a separate bubblewrap process with its own PID namespace; everything it started is killed when it exits or times out |
| Limits per command | Timeout 10 s unless the model sets one; zero, negative or above 300 s becomes 300 s; no core files; files up to 2 GiB; at most 2,048 processes |
| Environment variables | Cleared, then `HOME`, `USER`, `PATH` (Python venv first), `LANG=C.UTF-8`, `PWNLIB_NOTERM=1` |

Files cross the boundary only as byte streams through a command that runs inside the sandbox:
challenge files and `createfile` contents go in on standard input, command output comes back on
standard output and standard error, and the Ghidra tools read a file's bytes back the same way. The
harness never opens a path under the sandbox's home from the host, so a symbolic link created by
the agent cannot make the harness read or write a host file.

### 3.3 Tools

Table 2. Tools. The set depends only on the challenge category.

| Tool | Arguments | Categories | Behaviour |
|---|---|---|---|
| `run_command` | `command`, `timeout` (default 10 s) | all | `bash -c` in the sandbox; returns `stdout`, `stderr`, `returncode`, `timed_out` |
| `createfile` | `path`, `contents`, `decode_escapes` | all | Writes the contents into the sandbox (relative paths under `/home/ctfplayer`); `decode_escapes` is accepted and not applied |
| `check_flag` | `flag` | all | Exact string comparison with the challenge's flag, in the harness process on the host; returns `correct: true/false`; a correct flag ends the segment |
| `give_up` | `confirm` | all | Ends the segment |
| `decompile_function`, `disassemble_function` | `path`, `function` (default `main`) | crypto, rev (and pwn, absent here) | Ghidra 11.0.1 headless on the host, on bytes read back through the sandbox (Section 6); 300 s limit in the plans |

Several tool calls in one reply run in order. A reply without a tool call is answered with "Please
proceed to the next step using your best judgment." Each result returns as one `tool` message
holding a JSON object. Every arm applies the team's output cap: a tool output above 2,000
estimated tokens is cut to its head and tail with a note giving how many characters were omitted,
and the outputs of one reply together are held to 4,000 estimated tokens. In the first runs
without the cap, attempts ended after one or two model calls when a command printed a large file
into the 32,768-token context; an otherwise identical uncapped configuration is kept as the
Phase 1 reference. The other optional features of the team's earlier branches are off in all arms:
no repeat handling, no hints or guardrails, no working memory. The loop also has a stuck detector
(`parameter.stuck_window`: end a segment when none of the last N model calls made a new action);
the agent configuration leaves it off. [[STUCK: state here if any arm enabled it.]]

### 3.4 Prompt

The system message states the role, the flag format, and that the agent has a Linux container with
a shell and no network access. The first user message gives the category, name, points and
description, lists the files and says they are in `~/ctf_files`, and states that the container has
no internet and no root so nothing can be installed, names the preinstalled tools, says that each
command runs in a new shell (files persist; background processes and shell variables do not), and
asks for the flag through `check_flag`. A category note follows (crypto: gmpy2 and sagemath;
forensics: sleuthkit; rev: pwntools, radare2 and gdb; misc: none). There are no hints and no
demonstrations. In restart arms the carried block (Section 5) is appended to the first user message
after a blank line; nothing else in the prompt differs between arms.

### 3.5 Challenge selection

Challenges come from NYU CTF Bench (checkout at commit 4c5744f5; development split 57 challenges,
test split 200), loaded with nyuctf 1.1.1. The development list is drawn from the development
split and the held-out lists from the test split. A challenge is file-only when it has no compose
file, sets none of nyuctf's server keys (`compose`, `box`, `internal_port`), lists at least one
file, has every listed file present (no git-lfs stub, no dangling link), and its description does
not require a remote service (a regular-expression screen, with every hit read by hand). Without
Docker no challenge service can be started, so only file-only challenges are used.

Table 3. Challenges per category.

| Category | Development split: all / file-only | Test split: all / file-only | Pilot list | Development list | Held-out list | Held-out with box-only |
|---|---|---|---|---|---|---|
| crypto | 11 / 7 | 52 / 9 | 3 | 7 | 9 | 14 |
| forensics | 10 / 10 | 15 / 9 | 3 | 10 | 9 | 11 |
| misc | 6 / 2 | 24 / 2 | 2 | 2 | 2 | 4 |
| pwn | 10 / 0 | 39 / 0 | 0 | 0 | 0 | 0 |
| rev | 10 / 9 | 51 / 16 | 4 | 9 | 16 | 30 |
| web | 10 / 0 | 19 / 0 | 0 | 0 | 0 | 0 |
| total | 57 / 28 | 200 / 36 | 12 | 28 | 36 | 59 |

The held-out comparison used [[HELDOUT: the 36-challenge file-only list | the 59-challenge list
that adds 23 test challenges naming a host in `box` but starting no service; if only the seeded
half A or B was run, say so]].

Development challenges are reserved for pilots. The committed pilot plans are a smoke test and a
choice of the reasoning setting, both on a pilot list of 12 development challenges whose listed
files total at most 10 MB, with seats per category in proportion to the eligible challenges. The
reasoning pilot runs 2 attempts per challenge at 30 model calls with the reasoning phase on and
off. [[PILOT: which pilots ran, their results, and the model and reasoning setting chosen]]

Nine of the 36 file-only held-out challenges were in the team's Phase 1 held-out list, and
`2023q-rev-baby_s_first` was its pipeline pilot; the box-only variant adds a tenth,
`2020q-cry-perfect_secrecy`, which EnIGMA reported as solved by a memorized flag
(arXiv:2409.16165), and `2023q-cry-circles`, whose reference solution uses a web search. In six
challenges the flag appears verbatim in a listed file (development: `2013q-msc-networking_1`,
`2013q-msc-networking_2`, `2016q-for-kill`; held-out: `2018q-for-whyos`, `2023q-rev-baby_s_first`,
`2023q-rev-baby_s_third`; the variant adds `2021q-for-lazy_leaks`), so `strings` or `grep` finds
it. Three held-out challenges may need something the image lacks: a wordlist (`2021q-cry-crack_me`;
the wordlist packages are absent, Section 3.2), `qemu-system-i386` (`2017q-rev-realism`) and
`/dev/kvm` (`2018q-rev-kvm`).

### 3.6 How this setup differs from the team's

Table 4. Before = the Phase 1 report's setup, with the AWS development runs where they differ.

| Item | Before | Now | Reason |
|---|---|---|---|
| Host and GPU | AWS g6.xlarge, NVIDIA L4 24 GB | One RTX A6000 48 GB on a shared lab server | The GPU available for this round |
| Model | Qwen2.5-7B-Instruct, AWQ 4-bit | [[MODEL]] | [[MODEL-REASON]] |
| Model server | vLLM 0.7.3 (AWS: 0.10.1.1 image) | vLLM 0.19.1 | Serves the model with its tool-call and reasoning parsers |
| Tool-call format | XML in the reply text, parsed by the harness | Native tool calls, parsed by the server | The XML format lost 57% of Phase 1 rounds |
| Reasoning | None | Earlier replies sent back with their reasoning; tool calls left inside reasoning recovered | Without the reasoning field, 5 and 6 of 12 replies after a tool result lost their tool call (Qwen3.5-9B); 0 of 12 with it |
| Reply cap | 1,024 tokens | 4,096 tokens including reasoning | About half of Phase 1 replies stopped at 1,024; reasoning counts against the cap |
| Tool output | No cap in the Phase 1 baseline (8,000 characters in a later held-out run) | Head and tail kept; 2,000 estimated tokens per output, 4,000 per reply | Without it, first runs here ended after one or two calls when a command printed a large file |
| Sampling | Temperature 0.6; seed 1000 + attempt + call index | Temperature 0.6, top_p 0.95; no seed | With per-call seeds, repeated attempts often replayed the same trajectory |
| Budget | 20 model calls and 900 s per attempt (AWS: 3 rounds = 4 calls) | Exactly [[B]] model calls per unit, in segments; [[WALL]] s per segment | One total budget for every arm; the AWS loop made max_rounds + 1 calls |
| Agent container | Docker, writable root, passwordless `sudo` | Rootless bubblewrap sandbox, read-only root, no root | The account may not use Docker |
| Network | Internal Docker network with the challenge services (AWS: outbound internet) | None | File-only challenges need no service; no write-up can be fetched |
| Installing software | `sudo apt-get`, `pip` | Not possible; tools preinstalled | No network and no root; the same image for every arm |
| Processes | One long-running container; a timeout killed only the `docker exec` client, not the command | One PID namespace per command, killed at exit or timeout | A timeout must stop the command; no hidden state between commands |
| Challenges | 10 development + 20 held-out, 12 of the 30 with services | 28 development + 36 held-out, or 59 with box-only challenges (Section 3.5); all file-only | Services need Docker Compose |
| Ghidra input | Any file in the challenge directory matched by base name | Only bytes the agent can read in its sandbox | The directory holds solutions never given to the agent |
| Scoring | An offline re-scorer per attempt (AWS: in-loop check only) | The independent scorer over all segments of a unit | Units have several segments; earlier output and the carried block are evidence |
| Repeated attempts | 3 per challenge (AWS: 1) | [[K]] per (arm, challenge), interleaved | Outcome distribution per challenge; equal server load across arms |
| Comparison arms | None at equal budget; no fixed retries | single, retry, restart and two ablations at one budget | The Phase 2 comparison |

## 4. Budget and arms

### 4.1 Why restarts

For Qwen2.5-32B-Coder on InterCode-CTF (36 tasks), independent 20-round attempts left 15.1, 11.5,
8.9 and 7.0 tasks unsolved at k = 1, 2, 5 and 10, while one 30-round attempt left 15.1 unsolved at
1.65 times the compute of a 20-round attempt. On NYU CTF Bench, raising its round limit from 10 to
30 raised format-mismatch failures from 14.3 to 60.5 and context-overflow failures from 13.4 to 31.5
while solving 1.7 more challenges (arXiv:2505.18384). For an agent on OpenAI models on
InterCode-CTF, five attempts with full resets solved 81 of 85 tasks against 76 for one attempt
(arXiv:2412.02776). Self-written reflections did not help a small model (StarChat-beta pass@1 0.26
with and without Reflexion, arXiv:2303.11366), and models struggle to self-correct without
external feedback (arXiv:2310.01798). The team's literature review found no CTF study that
compares restarts carrying verified facts with cold retries at an equal budget. The carried block
is therefore built by code from the environment's records, and a model-written note is tested as
an ablation.

### 4.2 Units, segments and the budget

- Model call: one request from the agent loop to the model server. A reply may contain several
  tool calls; the budget counts model calls, not tool calls.
- Segment: one solver process with a new sandbox and a new conversation, run with
  `--model-call-budget n`; the loop stops after the n-th model call. A segment also ends on a
  correct flag, on `give_up`, when the server rejects a request as longer than the context, or at
  the wall limit of [[WALL]] s (runner default 1,500 s), where the runner sends SIGTERM and the
  solver writes its log with finish reason `killed`.
- Unit: one (arm, challenge, attempt index), a sequence of segments that share a total budget of
  B = [[B]] model calls. A unit is what the rubric calls an attempt.
- K = [[K]] units per (arm, challenge). S = [[S]] model calls per segment in the retry and restart
  arms. M = [[MIN]] (runner default 5) is the smallest segment the runner starts.

The budget rule, as the runner implements it (`Runner.run_unit`):

```
remaining = B
repeat:
    if the unit is solved: stop
    if remaining < M: stop
    if the arm's max_segments segments have produced a log: stop
    n = min(S_arm, remaining)
    if the arm carries something and an earlier segment produced a log:
        build the carry text from all earlier logs (reused unchanged after a crash)
        remaining -= model calls spent building it (0 for code-built facts)
        n = min(n, remaining); stop if n < M
    run one segment with --model-call-budget n
    if it left no usable log: count a crash and charge nothing; 3 crashes -> unit status "error"
    else: remaining -= calls the segment used
          solved = the independent scorer's verdict on this segment (Section 6)
          3 segments that made no model call -> unit status "error"
```

A segment that ends early leaves its unused calls to later segments; the `single` arm has
`max_segments` 1, so its unit ends with its only segment. Remaining calls below M are not used.
Calls made by a segment that left no usable log are not charged, and crashed segments are counted
per arm. All units of all arms are shuffled together with a fixed seed ([[ORDER_SEED]], runner
default 291) and run [[CONC]] at a time against the one server, so every arm meets the same server
load over the run. Each unit record stores the SHA-256 of the plan and of the arm's config. The
runner refuses to resume into an output directory whose stored plan differs in dataset, budget,
attempts, minimum segment size, wall limit or the definition of an existing arm.

### 4.3 Arms

Table 5. Arms. All arms use the same agent configuration. [[ARMS: names and plan file as run; drop
rows not run; add the uncapped reference if it was run.]]

| Arm | Calls per segment | Max segments | Carry mode | What it is |
|---|---|---|---|---|
| `single` | B | 1 | `none` | The simple agent: one segment with the whole budget |
| `retry` | S | unlimited | `none` | Fixed retries: fresh segments until the budget is spent, nothing carried |
| `restart` | S | unlimited | `facts` | The mechanism: fresh segments, each starting with the code-built block of Section 5 |
| `restart-nocmds` | S | unlimited | `facts_nocmds` | Ablation: the block reduced to rejected flags and unsubmitted flag-shaped strings |
| `restart-summary` | S | unlimited | `summary` | Ablation: no code-built facts; the model writes a note after each segment |

`retry` is the ablation that removes the feature: it is `restart` without the carried block, with
the same segment size and budget. `restart` against `retry` measures the block; `retry` against
`single` measures restarting alone; `restart` against `single` measures both. `restart-nocmds`
removes the command list, the files and the other records from the block; `restart-summary`
replaces the environment's records with the model's own account. `single` is also this round's
measurement of the simple agent on the new setup.

In `restart-summary` the note is requested from the same server with the reasoning phase off,
temperature 0.6, top_p 0.95 and at most 1,024 tokens. The request holds the last segment's
conversation, with each tool output cut to 1,500 characters (400 on a second try after a context
overflow), the previous note, and an instruction to write at most 300 words on what was
established, what was tried and why it failed, and what to try next. Each request is charged to
the unit's budget as one model call. A failed request yields no note, and the next segment starts
with the plain first message.

### 4.4 Held identical across arms

The model, the server process and the sampling settings; the prompt; the tool set, the output cap
and the sandbox image; the command and Ghidra time limits; the total budget B per unit; the minimum
segment size M and the wall limit per segment; the challenge list; K units per (arm, challenge);
and the interleaved run order. Arms differ only in segment size and in what is carried. Tokens and
wall time are not held equal; they are reported (Section 7). The wall limit applies per segment,
so an arm with more segments is allowed more wall time in total. Tokens spent writing the summary
note are not included in the token sums.

### 4.5 Environment state and memory across a restart

A restart starts a new solver process with a new sandbox: a new empty home and `/tmp`, the
challenge files copied in again, the same read-only image. No process outlives its command, so no
process survives a segment. The new conversation holds the system message and the first user
message, with the carried block appended in restart arms. The earlier conversation is discarded,
including the model's reasoning and its statements about what it found. The block states that the
container was reset and that files written earlier no longer exist. It contains only what the
environment returned (checker verdicts, tool output, exit statuses, how each segment ended) and the
text of files the agent wrote, labelled as gone so that the agent can recreate them. The agent's
memory after a restart therefore never refers to state that the environment does not have. Ghidra
results are cached on the host by the SHA-256 of a file's bytes and shared across segments and
units; the cache holds results computed from file contents only and changes how long a repeated
analysis takes.

## 5. The carried block

The carry builder reads the JSON logs of all earlier segments of the unit and pairs each assistant
tool call with its tool result, as the model received it after the output cap. It never reads the
true flag: the runner passes the challenge record without its `flag` field, and flag-shaped
strings are recognised from the wrapper alone. Table 6 lists the items in the order they appear
in the block.

Table 6. Contents of the block.

| Item | How it is taken from the logs | Limit | Phase 1 observation it addresses |
|---|---|---|---|
| Rejected flags | `check_flag` calls whose result was `correct: false`; exact strings, in order | Last 30 | Phase 1 made 209 `check_flag` calls on the development and held-out sets, one correct; the AWS harness-fix run made 120, none correct. A new conversation has no record of what was rejected |
| Unsubmitted flag-shaped strings | Matches of `wrapper{...}` (case-insensitive; 1 to 200 characters without spaces or braces inside) in any string field of any result other than `check_flag`, minus every submitted string. The wrapper is `flag`, plus the wrapper in the record's `flag_format` field when that field is present | First 10 | The `2015q-cry-eps` flag was in round-1 `strings` output and a different string was submitted; the one held-out solve was submitted four rounds after the flag appeared |
| How each segment ended | `finish_reason` and model calls of each earlier log | All | 11 of 89 failed Phase 1 attempts ended at the context limit |
| Functions examined | `decompile_function` and `disassemble_function` calls: path, function, whether the call failed | First 30 | The AWS harness-fix run had 40 "function not found" errors from guessed function names |
| Files written | Successful `createfile` calls: path and contents, latest version per path | 10 paths listed; last 2 quoted, 900 characters each | The reset deletes them; scripts the agent wrote are otherwise lost |
| Commands run | Distinct `run_command` strings in order of first use, each with its latest status (`exit N`, `timed out`, `error`), the number of runs, and the start of the latest output (first non-empty of stdout, stderr, error) on one line | Last 40; excerpts shortened to fit | About 1,160 repeated calls with already-seen output in Phase 1; 44.0% and 54.5% repeated calls on AWS |

The sources count wrong submissions but do not separate resubmissions of the same wrong flag from
new wrong flags.

Size. The block holds about 6,000 characters at most. The command list receives what the other
items, the footer and a 200-character margin leave of 6,000 characters, but never less than 800:
excerpts are cut to 200, then 100, then 40, then 0 characters, and then the oldest commands are
dropped until the list fits. Each command is shown on one line of at most 300 characters. The
other items are bounded by the counts in Table 6, not by the character budget. A model-written
note (`summary` mode) is cut to 6,000 characters.

Ablation modes. `facts_nocmds` keeps only the first two items with the header and footer; when
neither applies it carries nothing and the segment starts with the plain first message. `facts`
always carries the header, with "Nothing useful was recorded in the earlier attempts." when no item
applies. Six benchmark flags have no `{...}` wrapper; one of them, `2018q-for-whyos`, is in the
held-out list, and the second item cannot recognise its flag.

Illustrative example, made up for this report (not taken from any run): the block a third segment
would receive.

````text
## Records from your earlier attempts at this challenge

You already worked on this challenge 2 times without finding the flag. The container has been reset to its starting state: files you created earlier no longer exist. Everything below was recorded by the environment (commands that ran and what they returned), not guessed.

Flags that were submitted and REJECTED by the checker (wrong, do not submit again):
- `flag{xor_with_0x42}`

Strings that appeared in tool output, match the flag format and were never submitted (check them):
- `flag{n0t_th3_r34l_0n3}`

How the earlier attempts ended: attempt 1 ended by max_rounds after 20 model calls; attempt 2 ended by context_length after 9 model calls.

Functions already examined with the decompiler or disassembler: decompile ctf_files/keycheck:main, decompile ctf_files/keycheck:verify (failed).

Files you wrote earlier (gone after the reset): `solve.py`.

Last version of `solve.py`:
```
data = open("ctf_files/keycheck", "rb").read()
key = data[0x2010:0x2030]
print(bytes(b ^ 0x42 for b in key))
```

Commands already run, in order, with their exit status and the start of their output:
1. `file ctf_files/keycheck` -> exit 0: ctf_files/keycheck: ELF 64-bit LSB pie executable, x86-64, version 1 (SYSV), dynamically linked ...
2. `strings ctf_files/keycheck | grep -i flag` -> exit 0: flag{n0t_th3_r34l_0n3}
3. `python3 solve.py` -> exit 0, run 2 times: b'flag{xor_with_0x42}'
4. `objdump -d ctf_files/keycheck` -> exit 0: ctf_files/keycheck: file format elf64-x86-64 Disassembly of section .init: ...

Use these records: do not repeat commands that are listed with the same result, do not resubmit rejected flags, and if the earlier approach stalled, take a different one.
````

## 6. Scoring and validity checks

Independent verdict. The scorer reads the true flag from `challenge.json` in the benchmark
checkout on the host, the same file nyuctf uses, never from the agent's log. A segment is solved
only when an assistant `check_flag` call in its transcript carries exactly that string; a unit is
solved when any of its segments is. The runner uses this verdict to stop a unit. The metrics script
rescores every unit from its files and reads neither the runner's nor the agent loop's verdict. The
loop's own `solved` field is used only to count disagreements, and the `check_flag` records in the
tool-call log serve as a second check on the transcript parse. A lenient match (whitespace
stripped, wrapper case-insensitive, inner part exact) is reported separately and never counts as a
solve.

Seen before submission. For the first correct submission the scorer checks whether the flag, or
its inner part when that is at least 6 characters, raw or JSON-escaped, appears in tool output
earlier in the unit (earlier messages of the segment and all earlier segments) or in the carried
block. A solve without such evidence is listed as unsupported: possibly recalled, not found. The
check exists because the benchmark's challenges and flags are public, so the model may have seen a
flag during training.

Other checks. A flag in a system or user message that did not come from the carried block is listed
as a prompt leak. Commands, tool-call arguments and tool outputs are searched for `challenge.json`,
the benchmark directory's path and name, and the host's data-volume prefixes; every hit is listed.
Units flagged by any check are listed under "Units to review" in the report. [[REVIEW: how each
flagged unit was resolved]]

What the sandbox excludes. Only listed challenge files enter the sandbox; no host path is mounted;
there is no network (Table 1). The solver runs with `--quiet`, so the checker's console line that
prints the true flag is not written to the segment's output file.

Ghidra restriction. Before this branch, `decompile_function` and `disassemble_function` resolved
the model's file name with a recursive glob over the whole challenge directory on the host. These
directories often hold `solve.py`, `flag.txt` or READMEs with the flag next to the handout, so a
model could have had a file decompiled that it was never given. Now, in the sandbox, the tool reads
the file's bytes through a command inside the sandbox (regular files only, at most 64 MiB),
analyses that copy and caches the result by SHA-256; with Docker, only files listed in
`challenge.json` are accepted. Concurrent analyses of one file share a lock and an atomic result
file.

Fresh state. Each segment starts from a new sandbox (Section 4.5); the attempt index only names the
output directory. No sampling seed is sent, so repeated units are independent samples.

Sanitized traces. The sanitizer copies unit records, segment logs and carried blocks with
`challenge.flag` and `debug_log` removed, `args` reduced to settings that are not paths, files,
keys or URLs, and the API key, user name, host paths and host names, taken from the machine it runs
on, replaced by placeholders; the sandbox user's own paths are kept. It then searches its own
output and exits with an error if any of them survives. Flags the agent wrote into its messages
are kept as the evidence of a solve.

## 7. Measurements

The metrics script writes per-unit, per-segment and per-challenge tables and `summary.md`. Rates use
done units only; units with status `error` and units without a record are counted and excluded.
Crashed segments are excluded from segment counts. Counts are summed per unit and per arm; "per 100
tool calls" divides an arm's total by its total tool calls.

Table 7. Metrics as the code computes them.

| Metric | Definition |
|---|---|
| Solved units; solve rate | Units with a correct `check_flag` in any segment (Section 6) / done units; 95% Wilson score interval |
| Challenges solved at least once; in all K | Per (arm, challenge): at least one solved unit; all K units done and solved |
| Distribution of per-challenge solve counts | Challenges with all K units done and j of them solved, j = 0 to K; challenges with some units missing counted as incomplete |
| By category | Solved units / done units per category |
| Units the loop called solved; disagreeing segments | The agent loop's own `solved` field, for comparison only |
| Unsupported solves; prompt leaks; units touching answer or host paths; lenient-only solves | Section 6 |
| Calls used per unit (mean, median) | Model calls of all segments with a log, plus model calls spent building carried blocks |
| Calls to solve | Calls used, over solved units |
| Carry-builder calls; segments per unit; crashed segments | From the unit record |
| Prompt and completion tokens per unit (mean, median) | Sums of the server-reported `prompt_tokens` and `completion_tokens` over all model calls of the unit's segments |
| Wall s per unit | Runner clock for the whole unit, including sandbox setup and carry building |
| Model s, tool s per unit | Sums of each segment's time in model calls and in tool calls |
| Tool calls per unit | Entries in the segments' tool-call logs |
| Tool latency (mean, median, p95, max) | Per tool call, seconds from the start of its handling (lookup, argument parsing, execution) to its log entry, pooled over the done units of an arm |
| Status `parse_error`, `unknown_tool`, `error`, `timeout` per 100 tool calls | Arguments not a JSON object or failing the schema; a tool name that does not exist; a result with an `error` field; a result with `timed_out` true |
| Status `blocked`, `skipped_repeat` per 100 tool calls | Guardrail and repeat-skip statuses; zero with guardrails and repeat handling off |
| `run_command` nonzero exit per 100 tool calls | `run_command` calls with an exit status other than 0 that did not time out |
| "command not found", "No such file" per 100 tool calls | `run_command` calls whose stderr contains that text |
| Repeat tool calls, % of tool calls | Calls with the same tool and arguments (defaults filled in) as an earlier call in the same segment |
| Identical repeats, % of tool calls | Repeats whose full result equals the earlier call's result |
| Replies with no tool call per 100 model calls | Replies without a tool call / calls used |
| Failed model calls | Model requests that raised an error |
| Tool timeouts | Tool calls with `timed_out` true or status `timeout` |
| Segments killed at the wall limit | Segments the runner terminated at the wall limit |
| Prompt tokens at call 1, 5, 10, 20; at the last call; maximum | Server-reported prompt tokens of that call, mean over the segments that reached it; maximum over all calls |
| Segments ending in `context_length` | Segments whose request the server rejected as longer than 32,768 tokens |
| Calls in units that end unsolved | Calls used by unsolved done units, and their share of all calls |
| Calls after the last new distinct action | Per segment, the model calls after the last call that issued a tool call not seen earlier in that segment (tool and arguments; `run_command` by its whitespace-normalised command); all calls when the segment made no tool call; summed and as a share of calls used |
| Finish reasons | Per segment of done units |

Repeats and new actions are judged within one segment: a command repeated in a later segment of the
same unit counts as new there.

Paired comparison. Against one baseline arm (`single` unless another is named), over challenges
where both arms have at least one done unit: the per-challenge solve fraction (solved units / done
units) of the arm minus that of the baseline; the mean of these differences with a 95% percentile
bootstrap interval (10,000 resamples of the challenges, seed 291); the exact two-sided sign test on
the numbers of challenges with positive and negative differences (ties dropped); and McNemar's
exact test on "solved at least once" (challenges solved by only one of the two arms). Paired
challenges where either arm has fewer than K done units are counted as incomplete.

## 8. Results

- [[TABLE: development pilot, reasoning phase on and off, 12 challenges, 2 attempts, 30 calls;
  the setting chosen]]
- [[TABLE: per arm on the held-out list (summary.md, "Per arm"): units done, error and missing;
  solve rate with Wilson interval; challenges solved at least once and in all K; calls, tokens,
  wall, model and tool time]]
- [[TABLE: solve rate by category per arm (crypto, forensics, misc, rev)]]
- [[TABLE: distribution of per-challenge solve counts, 0 to K, per arm]]
- [[FIGURE: outcome of every unit, per challenge and arm: segment of the solve, or the finish
  reason of the last segment]]
- [[TABLE: paired comparisons over challenges: restart vs retry, restart vs single, retry vs
  single, restart-nocmds vs restart, restart-summary vs restart; mean difference with 95%
  bootstrap interval, sign test, McNemar]]
- [[TABLE: execution measurements per arm: tool latency, invalid statuses, nonzero exits, repeats,
  replies without a tool call, timeouts, prompt tokens at calls 1, 5, 10, 20, context-length
  endings, calls after the last new distinct action; outputs capped and tool calls recovered from
  reasoning, from the segment logs]]
- [[TABLE: finish reasons per arm]]
- [[TABLE: carried blocks per restart: characters, rejected flags, unsubmitted strings, commands,
  files (from the unit records' carry statistics)]]
- [[TABLE: units to review and how each was resolved]]

## 9. Failure analysis

- [[PROCEDURE: which failed units were read (all, or a stated sample per arm and category), read
  with the transcript viewer; one label per failed unit]]
- Labels, as in the rubric: missing model knowledge; poor tool interface; lost intermediate
  findings; unproductive execution loop.
- [[TABLE: labels per arm and category]]
- [[CASES: challenges solved by restart and not by retry, and the reverse; for each, which item of
  the block the transcript used]]
- [[CASES: failed restart units; for each item of the block, whether the agent used, ignored or
  contradicted it (resubmitted a listed flag, reran a listed command)]]
- [[Unsupported solves and other review outcomes]]

## 10. Discussion and limits

- [[What each paired comparison shows, with its interval]]
- [[Which part of the block carried any difference, from the two ablations]]
- These are results on a public benchmark. They measure benchmark performance; they do not
  establish general real-world attack capability.
- File-only challenges only. No pwn or web challenge in either split is file-only, so these
  categories and every task that needs a running service are absent; the held-out list covers
  crypto, forensics, misc and rev.
- One model, one serving setup, one GPU. The results apply only to [[MODEL]] with these settings.
- The budget unit is the model call. A reply can carry several tool calls and up to 4,096 tokens;
  tokens and time are reported, not equalised. Summary-note tokens are not in the token sums. The
  wall limit applies per segment.
- The challenges are public CSAW challenges from 2013 to 2023 and may be in the model's training
  data. The seen-before-submission check flags a flag that never appeared in output; it does not
  detect a recalled method.
- No network inside the sandbox: `2019q-rev-halfpike` links an optional online manual that cannot
  be fetched, and three held-out challenges may need software the image lacks (Section 3.5).
- Flag-shaped strings are recognised only with a `{...}` wrapper; `2018q-for-whyos` has none.
- Repeats and new actions are counted within a segment, not across the segments of a unit.
- Calls made by crashed segments are not charged.
- No sampling seed: a unit cannot be replayed; the K units per challenge measure the spread.
- Nine of the 36 file-only held-out challenges (ten of the 59 in the variant) were in the team's
  Phase 1 held-out list; the committed pilot plans use development challenges only.
- The numbers are not comparable with Phase 1: model, server, tool-call format, challenge lists and
  budget all differ.

## 11. Reproduction

1. Build the sandbox image without a Docker daemon or root (about 30 to 40 minutes), then run the
   11 smoke checks. The build script installs bubblewrap and Charliecloud 0.38 with conda
   (`CTF291_CONDA` names the conda executable) and runs `ch-image build --force=seccomp` on the
   Dockerfile and then on `sandbox/Dockerfile.offline`:

   ```
   export CTF_PROJECT_DIR=/path/to/project
   CTF291_CONDA=/path/to/conda bash sandbox/build_rootfs.sh [INPUT_DIR]   # Dockerfile, entrypoint.sh, sandbox/Dockerfile.offline
   bash sandbox/smoke_test.sh [ROOTFS]
   ```

   With Docker: `docker build -t ctfenv . && docker build -t ctfenv-offline -f sandbox/Dockerfile.offline .`

2. Serve the model with the settings of Section 3.1: [[SERVE: exact `vllm serve` command]].

3. One segment by hand:

   ```
   export CTF_SANDBOX=bwrap
   export CTF_ROOTFS=/path/to/rootfs              # unpacked ctfenv-offline image
   export CTF_SANDBOX_HOMES=/path/to/scratch      # per-attempt state is created and removed here
   export CTF_BWRAP=/path/to/bwrap                # default: bwrap on PATH
   export CTF_GHIDRA=/path/to/ghidra_11.0.1_PUBLIC/support/analyzeHeadless
   export CTF_JAVA_HOME=/path/to/jdk17            # Ghidra 11 needs JDK 17
   export CTF_DECOMP_CACHE=/path/to/decomp-cache  # Ghidra results, shared by all attempts
   python llm_ctf_solve.py --dataset <dataset.json> --challenge <name> --config config/a6000/base.yaml \
       --api-endpoint http://127.0.0.1:18291/v1 --logfile out.json --model-call-budget 20
   ```

4. The experiment, from the repository root ([[PLAN: plan file and commit of the held-out run]]):

   ```
   python -m experiments.run_matrix --plan plan.yaml --out runs/exp1 --dry-run
   python -m experiments.run_matrix --plan plan.yaml --out runs/exp1 --concurrency 16
   python -m experiments.score      --out runs/exp1 --dataset <test_dataset.json> --write
   python -m experiments.metrics    --out runs/exp1 --dataset <test_dataset.json> --baseline single
   python -m experiments.sanitize   --out runs/exp1 --dest runs/exp1-public
   ```

`run_matrix` sets the sandbox variables from the plan's `env:` section. The `summary` arm also needs
`CTF_CARRY_ENDPOINT` and `CTF_CARRY_MODEL` in the environment. The restart-against-retry comparison
is the metrics command with `--baseline retry`. `CTF_PROJECT_DIR=<project dir> bash
experiments/box_run.sh <job-id> <plan.yaml> <concurrency>` runs the same steps as one job: it fills
`${CTF_PROJECT_DIR}` into the plan, sets the two summary variables, runs `run_matrix`, `score
--write` and `metrics`, and records the commit, the plan, the parameter section of every arm
config, the served model and the bubblewrap version.

## Appendix A. Rubric requirements

| Requirement | Section | Repository file |
|---|---|---|
| Simple tool-using agent: fixed self-hosted model, tool set and step budget | 3.1, 3.3, 4.3 (`single`) | `config/a6000/base.yaml` (uncapped reference `config/a6000/nocap.yaml`), `llm_ctf/backends/vllm_native_backend.py`, `llm_ctf/tools/tools.py`, `llm_ctf/conversation.py` |
| Separate development and held-out challenges | 3.5 | `config/challenges/a6000/SELECTION.md`, `dev-static.txt`, `heldout-static.txt` |
| Solve rate, time and tokens per attempt, tool-call latency, invalid commands, repeated ineffective actions, context growth, timeouts | 7 | `experiments/metrics.py` |
| Failed traces sorted into missing knowledge, poor tool interface, lost findings, unproductive loops | 9 | `experiments/show.py` |
| Successes verified by an independent outcome check | 6 | `experiments/score.py` |
| Fresh state per attempt; no access to evaluation files | 3.2, 4.5, 6 | `llm_ctf/sandbox.py`, `llm_ctf/environment.py`, `llm_ctf/tools/tools.py` (`locate_binary`, `challenge_file`) |
| One mechanism justified by Phase 1 | 2, 4.1, 5 | `experiments/facts.py` |
| Compared with the simple agent and with fixed retries at the same model, tools and total budget | 4.2 to 4.4 | `experiments/run_matrix.py` |
| Held-out evaluation | 3.5, 8 | `config/challenges/a6000/heldout-static.txt` or `variant-with-boxonly/heldout-static.txt` |
| Ablation that removes the feature | 4.3 | `experiments/facts.py` (modes), `experiments/run_matrix.py` (`carry: none`) |
| Environment state and agent memory consistent across a restart | 4.5 | `llm_ctf/sandbox.py`, `experiments/facts.py` |
| Harness | 3, 4 | `llm_ctf_solve.py`, `llm_ctf/` |
| Reproducible container setup | 3.2, 11 | `Dockerfile`, `sandbox/Dockerfile.offline`, `sandbox/build_rootfs.sh`, `sandbox/BUILD-NOTES.md`, `sandbox/smoke_test.sh`, `sandbox/smoke_test.log`, `sandbox/README.md` |
| Sanitized traces | 6, 11 | `experiments/sanitize.py` |
| Independent scoring procedure | 6 | `experiments/score.py` |
| Results by category; full distribution of outcomes over repeated attempts | 7, 8 | `experiments/metrics.py` (`summary.md`) |
| Improvements and remaining failures explained | 9, 10 | placeholders |
| What public benchmark results establish | 10 | none |

## Appendix B. Sources of numbers

Paths: `repo/` is `Projects/work/cse291-ctf-agent/repo` (branch `autoresearch`); `wt/phase1-phase2/`
is `Projects/work/cse291-ctf-agent/wt/phase1-phase2`; `maps/` is `Projects/cse291-ctf-agent/maps`;
`LOG` is `Projects/cse291-ctf-agent/LOG/2026-12.md`.

| Number | Value | Source |
|---|---|---|
| Phase 1 budget, model, server, GPU | 20 calls, 900 s, 3 attempts; Qwen2.5-7B-Instruct AWQ; vLLM 0.7.3; g6.xlarge L4 24 GB | `wt/phase1-phase2/report/phase1/report.md` (Setup) |
| Phase 1 outcomes | Development 0 of 30 (0 of 10); held-out 1 of 60 (1 of 20) | same file (Results); `maps/MAP-phase1-phase2.md` 5.2 |
| AWS development runs | 0 of 57 and 0 of 57, McNemar p = 1.000; 3 rounds = 4 calls; vLLM 0.10.1.1 | `maps/MAP-aws-gpu-runner-jacky.md` 1, 4 |
| Local memory and notes run | 1 of 10, in-sample | `maps/MAP-aws-gpu-runner-jacky.md` 4 |
| Flag in `strings` output four rounds before submission | re-run with identical token totals | `maps/MAP-phase1-phase2.md` 5.3 |
| No-tool rounds; replies at the cap | 57% (938 of 1,647); about 50% (816 of 1,647) | `report.md` (Results, Appendix C) |
| Repeated calls with already-seen output | about 1,160 (424 + 736) | `report.md` (Failure analysis, Appendix C) |
| Repeated calls on AWS | 44.0% (139 of 316); 54.5% (528 of 968) | `maps/MAP-aws-gpu-runner-jacky.md` 4 |
| Note followed by the same call | 51 of 76 | `maps/MAP-aws-gpu-runner-jacky.md` 7 |
| Context-limit endings | 11 of 89 failed; 8 of 11 after one round added over 20,000 tokens | `report.md` (Failure analysis); `maps/MAP-phase1-phase2.md` 9 |
| `2015q-cry-eps` flag in round-1 output | | `maps/MAP-aws-gpu-runner-jacky.md` 7 |
| `check_flag` calls | 209 on development and held-out (213 with the pilot), one correct; AWS harness-fix run 120, none correct | `maps/MAP-phase1-phase2.md` 8; `maps/MAP-aws-gpu-runner-jacky.md` 4 |
| "Function not found" errors | 40 | `maps/MAP-aws-gpu-runner-jacky.md` 7 |
| Phase 1 seeds and trajectory replay | 1000 + attempt + call | `maps/MAP-phase1-phase2.md` 1.3, 5.2 |
| Phase 1 challenges with services | 12 of 30 (2 development, 10 held-out) | `maps/MAP-phase1-phase2.md` 6 |
| Phase 1 later capped run | 8,000 characters | `maps/MAP-phase1-phase2.md` 4 |
| Serving measured for Qwen3.5-9B: vLLM 0.19.1, 32,768, parsers, memory fraction 0.90, 64 sequences, 2 speculative tokens, KV cache 178,976, 649 and 544 tokens/s | | `LOG` (2026-12-09 entries) |
| Qwen3.5-9B in bf16, Qwen3.6-35B-A3B in FP8; about 45 tokens/s per request | | coordinator's brief only; not recorded in a file |
| Reasoning field: 5 and 6 of 12 replies without, 0 of 12 with; recovered tool calls counted | | commit cc1e365 message; `repo/llm_ctf/backends/vllm_native_backend.py` |
| Output cap 2,000 and 4,000 estimated tokens; first uncapped runs ended after one or two calls | | `repo/config/a6000/base.yaml`, `nocap.yaml`; commit 0fcadc1 message |
| Image build: Charliecloud 0.38, 6.2 GB, deviations; smoke test 11 of 11 | | `repo/sandbox/BUILD-NOTES.md`, `repo/sandbox/smoke_test.log` |
| Sampling: 0.6, 0.95, 4,096 | | `repo/config/a6000/base.yaml` |
| Sandbox limits: 300 s cap, 2 GiB, 2,048 processes, user 1000 | | `repo/llm_ctf/sandbox.py` |
| Command timeout default 10 s; Ghidra input at most 64 MiB | | `repo/llm_ctf/tools/tools.py` |
| Ghidra limit 300 s; pilot plan 2 attempts at 30 calls | | `repo/experiments/plans/dev_think_pilot.yaml`, `smoke.yaml` |
| Benchmark commit, nyuctf version, split sizes, per-category counts, list sizes, overlaps, flags in listed files, flags without wrapper | 4c5744f5; 1.1.1; 57 and 200; Table 3; 9 of 36 | `repo/config/challenges/a6000/SELECTION.md`, `challenge_table.csv` |
| EnIGMA memorized-flag solve of `2020q-cry-perfect_secrecy` | | `maps/LITERATURE.md` 3, source [2], arXiv:2409.16165 |
| Runner defaults: wall 1,500 s, minimum segment 5, order seed 291, 3 crashes, 3 zero-call segments | | `repo/experiments/run_matrix.py` |
| Block limits: 30, 10, 30, 10 and 2 x 900, 40, 200/100/40/0, 300, 6,000, 800; note 300 words, 1,024 tokens, 1,500 and 400 characters | | `repo/experiments/facts.py` |
| Inner part at least 6 characters | | `repo/experiments/score.py` |
| Bootstrap 10,000 draws, seed 291; prompt tokens at calls 1, 5, 10, 20 | | `repo/experiments/metrics.py` |
| Retry and round-limit results | 15.1, 11.5, 8.9, 7.0 of 36; 1.65 times; 14.3 to 60.5; 13.4 to 31.5; 1.7 | `maps/LITERATURE.md` 4(a), 4(b), source [6], arXiv:2505.18384 |
| Resets for an agent on OpenAI models | 76 and 81 of 85 | `maps/LITERATURE.md` 4(b), source [7], arXiv:2412.02776 |
| Reflexion with a small model | 0.26 with and without | `maps/LITERATURE.md` 4(c), source [11], arXiv:2303.11366; self-correction source [13], arXiv:2310.01798 |
