<!--
Phase 2 report DRAFT, methods half, final design. Rewritten 2026-12-10 from branch `autoresearch`
(the held-out job ran from commit a6f46d8; analysis scripts read at f5a1439, memory_metrics.py with
one uncommitted row change), the project log and contract, and the code review, after the held-out
run started and before any of its results existed.
Sections 1, 8, 9 and 10 hold placeholders; every unknown is written [[...]].
Sources of every number: Appendix B. Rubric coverage: Appendix A. Memory sets as given: Appendix C.

Open checks before submission:
1. Closed: the launcher of the 7B server is `experiments/serve_model.sh` (Section 11 step 2).
2. The `run_command` tool description says "persistent across calls", while the prompt says
   background processes and shell variables do not persist (Sections 3.3, 3.4).
3. Closed: the tool-less numbers in Section 3.7 are the final values of
   logs/runs/20261210-ctfdevmem7b-2/report/toolless.md (restart arms 28.9 to 34.7% of replies
   without a tool call, longest run per segment 2.3 to 3.2 calls on average, 10.9 to 14.7% after a
   reply with a tool call) and logs/runs/20261210-ctfdevnudge-1/report/toolless.md (the nudge
   check on 12 challenges).
5. Closed for the development list: Section 6 gives the before and after counts of the extended
   unsupported-solve check (plain text, hex, base64; commit bfdc250). On 20261210-ctfdevmem7b-2,
   unsupported solves 1 before and 0 after, that solve now counted as seen only encoded (hex,
   third segment); solved units unchanged on both development jobs; digests holding a true flag 2
   files before and 0 after. The held-out counts are still open ([[SCORER-HELDOUT]]).
4. Closed: experiments/factorial.py and experiments/toolless.py take the segment list from
   `unit.json` and skip segments that ended by an exception and were rerun (commit fa87f6e).
-->

# Resource-Bounded CTF Agents, Phase 2: Memory Across Restarted Attempts

Team: Jackie Liu, Benjamin Yu, Steven Zhang · Option 7 · Repo:
https://github.com/StrawberrysAdvanture/cse291-ctf-agent, branch `autoresearch`

> Research question. When the team's 7B model restarts an attempt with a fresh context, what
> should the new attempt be given in place of its history: a record copied by code from what the
> environment returned, a note in which the model states what it concluded, both, or nothing? And
> does memory taken from other challenges help: lessons distilled from the model's own earlier
> attempts, lessons distilled from larger models' attempts, or one worked example? All arms spend
> the same total budget of model calls per challenge.

## 1. Summary

```
[[SUMMARY. Held-out list of 59 challenges, [[K-DONE]] complete replicates, 30 model calls per unit.
  1. Solve rate per arm, with all scorer-verified solves and with supported solves only,
     95% Wilson interval.
  2. 2x2 contrasts over challenges for solved and surfaced: record effect, note effect,
     interaction, each with a 95% bootstrap interval and sign-test p.
  3. Each arm against single and against retry.
  4. Memory across challenges against its base arm: own lessons, other models' lessons, worked
     example, and the combination with record and note.
  5. Memory use per arm: commands redone after a restart (%), rejected flags resubmitted (%),
     replies without a tool call (%).]]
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
no state crossed attempts, and no comparison held the total budget equal. This round keeps the
team's model and studies what a restarted attempt should carry from the attempts before it, at the
same total budget of model calls; the harness changes that every arm shares are listed in
Section 3.6, and the development measurements behind them in Section 3.7.

## 3. Setup

### 3.1 Model and serving

- Model: Qwen/Qwen2.5-7B-Instruct-AWQ (4-bit AWQ weights, 5.2 GiB on the card), served under the
  name `Qwen/Qwen2.5-7B-Instruct`: the same weights as the team's Phase 1 and AWS experiments. The
  project owner ruled that every experiment uses the team's model.
- Server: vLLM 0.19.1 on one NVIDIA RTX A6000 (48 GB), with the awq_marlin kernels the server
  chose; 32,768-token context; GPU memory fraction 0.90; at most 64 concurrent sequences; prefix
  caching on; KV cache 677,488 tokens. Under the development round's load it generated about 500
  to 680 tokens/s over 37 to 39 running requests, with a prefix-cache hit rate of 86 to 93 percent.
- Tool calls: native. The harness sends the tool schemas with every request (`tools=`,
  `tool_choice="auto"`); vLLM applies the model's chat template and parses calls with the
  `hermes` tool-call parser.
- Sampling: temperature 0.6 and repetition penalty 1.0, as in the team's backend; no top_p and no
  seed are sent; replies of at most 1,024 tokens, the team's cap (Section 3.7).
- Access: the server listens on 127.0.0.1 only and requires a key. The runner reads the key from a
  file and gives it to each solver process only in the environment variable `VLLM_API_KEY`; a plan
  that puts the key in its `env` section is refused. All arms use the same server process.

Models tried before the ruling (context, not results). Three other models were piloted on the
12-challenge pilot list with the single arm and stopped early. Qwen3.5-9B without an output cap
solved 2 of 8 units at 24 calls. Qwen3.6-35B-A3B in FP8 solved 3 of 11 at 30 calls (2 of 5 with its
reasoning phase on, 1 of 6 with it off) at 240,000 to 270,000 prompt tokens per unit.
Qwen3-Coder-30B-A3B-Instruct in FP8 solved 6 of 24 at 30 calls (3 challenges, both units each) at
159,000 prompt tokens per unit with an 85 to 90 percent prefix-cache hit rate. vLLM has no prefix
caching for the Qwen3.5 and 3.6 class (hybrid linear attention), so each call there re-reads the
whole conversation; prefill ran at about 5,000 tokens/s for Qwen3.5-9B and 5,500 to 9,000 for
Qwen3.6-35B-A3B. A development round with the Coder model was stopped after 5 of 336 units. The
records of these pilots are the source of one memory set (Section 5.3).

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
| Environment variables | Cleared, then `HOME`, `USER`, `PATH` (Python venv first), `LANG=C.UTF-8`, `PWNLIB_NOTERM=1`, `TERM=dumb`, `NO_COLOR=1` |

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

Several tool calls in one reply run in order, and each result returns as one `tool` message
holding a JSON object. Four settings are on in every held-out arm; the two development reference
arms (Section 4.3) have only the last, and the development memory round ran before the nudge was
added (Section 3.7):

- Output cap (the team's): a tool output above 2,000 estimated tokens is cut to its head and tail
  with a note giving how many characters were omitted, and the outputs of one reply together are
  held to 4,000 estimated tokens.
- Error hints (the team's): one or two sentences added to a failed call's result: the available
  tools after an unknown tool name, how to write the arguments as one JSON object after
  unreadable arguments, the function names after a decompile names a missing function, the flag
  format after a wrong flag, how to pipe input after a timeout, the installed tools after
  "command not found", the path of the challenge files after a missing file.
- No-tool nudge (the team's): after a reply that calls no tool, the next message says that
  nothing was run and that there is no new output, asks for a tool call now and names the tools.
  The reference arms answer such a reply with "Please proceed to the next step using your best
  judgment."
- Terminal control codes (colours, cursor moves) are removed from command output, and the sandbox
  sets `TERM=dumb` and `NO_COLOR=1`; the codes carry nothing for the model and cost tokens, and
  radare2 wrapped every line of its output in them. This one applies to the reference arms too.

The other optional features of the team's earlier branches are off in every arm: no repeat
handling, no guardrails, no working memory within an attempt, no stuck detector.

### 3.4 Prompt

The system message states the role, the flag format, and that the agent has a Linux container with
a shell and no network access. The first user message gives the category, name, points and
description, lists the files and says they are in `~/ctf_files`, and states that the container has
no internet and no root so nothing can be installed, names the preinstalled tools, says that each
command runs in a new shell (files persist; background processes and shell variables do not), and
asks for the flag through `check_flag`. A category note follows (crypto: gmpy2 and sagemath;
forensics: sleuthkit; rev: pwntools, radare2 and gdb; misc: none). There are no hints and no
demonstrations. In the arms with memory across challenges the lessons or the worked example
(Section 5.3) are appended to the first user message, and in the arms with memory across attempts
the carry text (Sections 5.1 and 5.2) after them; apart from these and the nudge message of the
reference arms, the prompt is the same in every arm.

### 3.5 Challenge selection

Challenges come from NYU CTF Bench (checkout at commit 4c5744f5; development split 57 challenges,
test split 200), loaded with nyuctf 1.1.1. The development list is drawn from the development
split and the held-out lists from the test split. A challenge is file-only when it has no compose
file, sets none of nyuctf's server keys (`compose`, `box`, `internal_port`), lists at least one
file, has every listed file present (no git-lfs stub, no dangling link), and its description does
not require a remote service (a regular-expression screen, with every hit read by hand). Without
Docker no challenge service can be started, so only file-only challenges are used.

Table 3. Challenges per category.

| Category | Development split: all / file-only | Test split: all / file-only | Pilot list | Development list | Held-out list (59) | File-only by the strict rule (36) |
|---|---|---|---|---|---|---|
| crypto | 11 / 7 | 52 / 9 | 3 | 7 | 14 | 9 |
| forensics | 10 / 10 | 15 / 9 | 3 | 10 | 11 | 9 |
| misc | 6 / 2 | 24 / 2 | 2 | 2 | 4 | 2 |
| pwn | 10 / 0 | 39 / 0 | 0 | 0 | 0 | 0 |
| rev | 10 / 9 | 51 / 16 | 4 | 9 | 30 | 16 |
| web | 10 / 0 | 19 / 0 | 0 | 0 | 0 | 0 |
| total | 57 / 28 | 200 / 36 | 12 | 28 | 59 | 36 |

The held-out comparison uses the 59-challenge list (crypto 14, forensics 11, misc 4, rev 30). It
adds to the 36 test challenges that are file-only by the strict rule the 23 that name a host in
`box` but have no compose file and no port; nyuctf starts nothing for them, so in the benchmark's
own harness they are file-only as well. Each was read by hand and judged static.

Development challenges are used for the model pilots (the pilot list: 12 development challenges
whose listed files total at most 10 MB, seats per category in proportion to the eligible
challenges), for the development rounds (Section 3.7), and as the source of the memory across
challenges (Section 5.3). Results on them are not evidence for the mechanisms.

Ten of the 59 held-out challenges were in the team's Phase 1 held-out list, and
`2023q-rev-baby_s_first` was its pipeline pilot. The list includes `2020q-cry-perfect_secrecy`,
which EnIGMA reported as solved by a memorized flag (arXiv:2409.16165), and `2023q-cry-circles`,
whose reference solution uses a web search. In four held-out challenges the flag appears verbatim
in a listed file (`2018q-for-whyos`, `2021q-for-lazy_leaks`, `2023q-rev-baby_s_first`,
`2023q-rev-baby_s_third`), so `strings` or `grep` finds it; three development challenges have the
same property (`2013q-msc-networking_1`, `2013q-msc-networking_2`, `2016q-for-kill`). Three
held-out challenges may need something the image lacks: a wordlist (`2021q-cry-crack_me`; the
wordlist packages are absent, Section 3.2), `qemu-system-i386` (`2017q-rev-realism`) and
`/dev/kvm` (`2018q-rev-kvm`).

### 3.6 How this setup differs from the team's

Table 4. Before = the Phase 1 report's setup, with the AWS development runs where they differ.

| Item | Before | Now | Reason |
|---|---|---|---|
| Host and GPU | AWS g6.xlarge, NVIDIA L4 24 GB | One RTX A6000 48 GB on a shared lab server | The GPU available for this round |
| Model | Qwen2.5-7B-Instruct, AWQ 4-bit | The same weights | The owner's ruling: the team's model for every experiment |
| Model server | vLLM 0.7.3 (AWS: 0.10.1.1 image) | vLLM 0.19.1, prefix caching on | The release installed for this round; native tool calls through the hermes parser |
| Tool-call format | XML in the reply text, parsed by the harness | Native tool calls, parsed by the server (XML kept in one reference arm) | The XML format lost 57% of Phase 1 rounds |
| Reply cap | 1,024 tokens | 1,024 tokens | 2,048 was tried first; 3.6% of replies then ran to the cap and made up 35% of generated tokens |
| Tool output | No cap in the Phase 1 baseline (8,000 characters in a later held-out run) | Head and tail kept; 2,000 estimated tokens per output, 4,000 per reply | Without it, 3 of 8 single-arm smoke units ended after one or two calls |
| Error hints | None in the Phase 1 baseline (the team's later guidance branch) | On | The team's guidance work: a failed call's result says how to fix it |
| No-tool nudge | None in the Phase 1 baseline (the team's AWS harness-fix run) | On | Half of the simple agent's replies called no tool on the development list (Section 3.7) |
| Terminal control codes | Passed to the model | Removed | They cost tokens and carry nothing |
| Sampling | Temperature 0.6, repetition penalty 1.0; seed 1000 + attempt + call index | Temperature 0.6, repetition penalty 1.0; no seed | With per-call seeds, repeated attempts often replayed the same trajectory |
| Budget | 20 model calls and 900 s per attempt (AWS: 3 rounds = 4 calls) | Exactly 30 model calls per unit, in segments of 10; 2,400 s per segment | One total budget for every arm; the AWS loop made max_rounds + 1 calls |
| Agent container | Docker, writable root, passwordless `sudo` | Rootless bubblewrap sandbox, read-only root, no root | The account may not use Docker |
| Network | Internal Docker network with the challenge services (AWS: outbound internet) | None | File-only challenges need no service; no write-up can be fetched |
| Installing software | `sudo apt-get`, `pip` | Not possible; tools preinstalled | No network and no root; the same image for every arm |
| Processes | One long-running container; a timeout killed only the `docker exec` client, not the command | One PID namespace per command, killed at exit or timeout | A timeout must stop the command; no hidden state between commands |
| Challenges | 10 development + 20 held-out, 12 of the 30 with services | 28 development + 59 held-out, all without a running service | Services need Docker Compose |
| Ghidra input | Any file in the challenge directory matched by base name | Only bytes the agent can read in its sandbox | The directory holds solutions never given to the agent |
| Scoring | An offline re-scorer per attempt (AWS: in-loop check only) | The independent scorer over all segments of a unit | Units have several segments; earlier output and the carry text are evidence |
| Repeated attempts | 3 per challenge (AWS: 1) | Up to 5 replicates per (arm, challenge), run replicate by replicate | Outcome distribution per challenge; a stopped run holds whole replicates |
| Memory | Within one attempt only, on a later branch; none across attempts | Across attempts (record, note, both) and across challenges (lessons, worked example) | The Phase 2 question |

### 3.7 What the development runs showed about this model

All numbers in this subsection are measurements on the development list. They shaped the base
configuration and the design and are not evidence for the mechanisms. Each arm ran one unit per
challenge, so no number here has a spread over repeated attempts.

Runs. The first development round on the 7B model (45 calls per unit in segments of 15, replies up
to 2,048 tokens) was stopped after 12 of 336 units, none solved: 28 of 770 replies (3.6%) ran to
the 2,048-token cap and made up 35% of all generated tokens, the median reply was 135 tokens, and
199 of 770 replies (26%) called no tool. The reply cap went back to the team's 1,024 tokens. The
second round finished 168 of 168 units without an error: 28 development challenges, six arms
(single, single_nocap, retry, memory_note, memory_record, memory_both), one unit each, 30 calls per
unit in segments of 10. It ran at a commit before the nudge was added, so none of its arms had the
nudge. A second job ran the simple agent with the nudge and the XML-format reference arm on the 12
challenges of the pilot list, all of which are on the 28-challenge list; it shared the GPU with two
other jobs, so its times are not comparable.

Table D1. Second development round, per arm (28 units each).

| Arm | Solved | Replies without a tool call | Tool calls repeating an earlier call | Calls after the last new action | Prompt tokens per unit, mean | Calls used per unit, mean |
|---|---|---|---|---|---|---|
| single | 0 | 50.1% (411 of 820) | 55.8% | 68% (558) | 234,598 | 29.3 |
| single_nocap | 1 | 56.5% (326 of 577) | 33.5% | 61% (352) | 157,762 | 20.6 |
| retry | 0 | 28.9% (243 of 840) | 20.3% | 33% (276) | 116,667 | 30.0 |
| memory_note | 2 | 28.9% (222 of 769) | 27.3% | 35% (266) | 111,227 | 29.4 |
| memory_record | 1 | 34.3% (287 of 836) | 20.7% | 41% (340) | 116,674 | 29.9 |
| memory_both | 0 | 34.7% (272 of 784) | 18.6% | 39% (304) | 114,472 | 30.0 |

Calls used include the note-writing calls (1.96 and 2.00 per unit in memory_note and
memory_both). Repeats and calls after the last new action are counted within a segment; a
10-call segment has less room for both than a 30-call conversation, and Table D2 counts work redone
across segments.

What Table D1 shows. Restarts halve the wasted calls of one long conversation: 68% of single's
model calls came after its last new distinct action, against 33 to 41% in the restart arms; 55.8%
of single's tool calls repeated an earlier call, against 18.6 to 27.3%; and a unit cost half the
prompt tokens. The solves were single_nocap on 2015q-for-flash (call 8 of its only segment),
memory_note on 2016q-for-kill (second segment, call 4) and on 2013q-msc-networking_1 (third
segment, call 7; flag seen only in hex, Section 6), and memory_record on 2013q-msc-networking_1
(third segment, call 6, after 3 wrong submissions). No arm solved any of the 7 crypto or 9 rev
challenges. None of the three later-segment solves had the flag in its carry text or in an earlier
segment's output, so the memory did not hand the flag over. One unsolved unit found the flag:
retry on 2013q-msc-networking_2 had the true flag in the tool output of its first segment, never
submitted it, and lost it at the restart, since retry carries nothing.

Replies without a tool call. In one long conversation half of the replies called no tool (single
50.1%, single_nocap 56.5%), and these replies held 75.1% and 83.6% of the generated tokens. After a
reply without a tool call the next one had none either in 96.9% of cases in single (n = 391),
against 7.7% after a reply with a tool call (n = 401); single's longest run of tool-less replies
per segment was 14.1 calls on average (at most 30), and 49.4% of its calls fell inside runs of two
or more. In the restart arms 28.9 to 34.7% of replies had no tool call, the chance of another one
after one was 77.1 to 91.6% against 10.9 to 14.7% after a tool call, and the longest run per
segment was 2.3 to 3.2 calls on average (at most 9 or 10): a run cannot outlast its segment.
Replies cut at the 1,024-token cap were 19.8% of single's replies, 28.2% of single_nocap's and
11.4 to 17.5% in the restart arms.

Settings this led to. The reply cap is 1,024 tokens. Every held-out arm answers a tool-less reply
with the team's nudge instead of "Please proceed". The nudge was checked on the 12 shared
challenges against the second round's single units on the same challenges: replies without a tool
call 39.8% (139 of 349) with the nudge against 49.4% (178 of 360) without it; another tool-less
reply after one in 74.0% of cases (n = 131) against 97.1% (n = 170); the longest tool-less run per
segment 8.4 calls on average against 13.9; calls inside tool-less runs 30.7% against 49.2%. The
chance of a tool-less reply after a reply with a tool call rose from 6.7% (n = 178) to 20.4%
(n = 206), and neither version solved any of the 12. The two jobs ran at different commits and
under different server load. The reference arms keep the upstream behaviour (no output cap, no
error hints, no nudge), so that what the base configuration changes stays visible on the
development list.

Table D2. Memory use in the second development round (55 to 57 restarts per arm).

| Measure | retry | memory_note | memory_record | memory_both |
|---|---|---|---|---|
| Later-segment commands already run in an earlier segment | 15.1% (46 of 305) | 23.4% (68 of 291) | 26.2% (74 of 282) | 13.2% (31 of 234) |
| The same among the first 5 commands of each later segment | 22.0% (44 of 200) | 30.0% (62 of 207) | 32.2% (58 of 180) | 17.8% (31 of 174) |
| Later segments with no new command | 10 of 56 | 11 of 55 | 17 of 57 | 13 of 56 |
| Later submissions of an already rejected flag | 0 of 22 | 0 of 9 | 0 of 10 | 0 of 10 |
| Carry tokens against tokens of the transcript replaced | - | 512 against 10,408 (0.076) | 534 against 9,359 (0.072) | 1,053 against 9,501 (0.152) |
| Notes identical to the unit's previous note | - | 8 of 27 | - | 3 of 28 |
| Next segment's first action follows the note's NEXT line | - | 24 of 50 (48.0%) | - | 32 of 53 (60.4%) |

What Table D2 shows. On this list a record alone or a note alone did not reduce redone work
against cold retries (26.2% and 23.4% of later commands against 15.1%), and both together did
(13.2%), with one unit per challenge and no interval. In the record arms every redone command was
one the record listed as already run. No arm resubmitted a rejected flag, cold retries included,
so this list cannot show a benefit on that measure. The carried text is 7 to 15% of the size of
the conversation it replaces. 105 of 111 notes had all four headings, and 11 later notes repeated
the previous note word for word although each cost a model call. Calls to tools that do not exist
occurred only in the memory arms (0.36, 1.81 and 4.06 per 100 tool calls for note, record and
both). Every carry text appeared verbatim in its segment's first user message and matched its
logged checksum.

Table D3. Contrasts over the 28 development challenges (percentage points; one unit per arm and
challenge).

| Contrast | Solved: mean [95% interval] | Higher / lower, sign p | Surfaced: mean [95% interval] |
|---|---|---|---|
| Record effect | -1.8 [-5.4, +0.0] | 0 / 1, p 1.000 | -1.8 [-5.4, +0.0] |
| Note effect | +1.8 [+0.0, +5.4] | 1 / 0, p 1.000 | +1.8 [+0.0, +5.4] |
| Interaction | -10.7 [-28.6, +0.0] | 0 / 2, p 0.500 | -3.6 [-25.0, +17.9] |
| memory_note - retry | +7.1 [+0.0, +17.9] | 2 / 0, p 0.500 | +3.6 [-7.1, +14.3] |
| memory_record - retry | +3.6 [+0.0, +10.7] | 1 / 0, p 1.000 | +0.0 [-10.7, +10.7] |
| memory_both - retry | +0.0 [+0.0, +0.0] | 0 / 0, p 1.000 | +0.0 [+0.0, +0.0] |
| retry - single | +0.0 [+0.0, +0.0] | 0 / 0, p 1.000 | +3.6 [+0.0, +10.7] |

What Table D3 shows. Every contrast rests on at most three challenges with a nonzero difference,
and no sign test on solves is below p = 0.5, so none of the solve contrasts can be told apart from
zero. An interval that ends at 0.0 means that no challenge went the other way, not that the effect
cannot be negative. In model calls used, retry minus single is +0.71 [+0.11, +1.46] (4 / 0,
p 0.125); it comes from the 4 single segments killed at the wall limit before their 30th call.

## 4. Design: memory across attempts and across challenges

### 4.1 Why these memories

A restarted attempt needs a compact stand-in for its history: a state it can act from without the
transcript, which for this model fills a 32,768-token context within a few large outputs. That
state has two parts. One is what is known about the environment and what has been tried: which
commands ran and what they returned, which flags the checker rejected, which flag-shaped strings
appeared. The transcript holds it verbatim, and code can copy it out without error. The other is
what the model made of it: which hypothesis it was following, why an approach failed, what it meant
to try next. Only the model can write that down, and what it writes may be wrong. The four arms of
the 2x2 carry one part, the other, both, or neither, so that the comparison shows what each part
contributes.

Memory across challenges asks whether what was learned on other challenges transfers. It comes in
two forms. Lessons are abstract: short rules that the same 7B model distilled from records of
earlier attempts, in the manner of ExpeL (Zhao et al., 2023), once from its own development
attempts and once from the attempts of the three larger models piloted before the ruling, so that
what those models did fits in its context. The worked example is concrete: one solved attempt of
another model on a different development challenge of the same category, as a record built by
code. Lessons from the model's own attempts and from other models' attempts differ in the
quality of the attempts they summarise (4 of 99 own records were solved, 12 of 43 other-model
records); the lessons and the worked example differ in abstraction, with the source held fixed.

The literature supports restarting and limits what a small model's own reflections can be expected
to add. For Qwen2.5-32B-Coder on InterCode-CTF (36 tasks), independent 20-round attempts left 15.1,
11.5, 8.9 and 7.0 tasks unsolved at k = 1, 2, 5 and 10, while one 30-round attempt left 15.1
unsolved at 1.65 times the compute of a 20-round attempt; on NYU CTF Bench, raising its round limit
from 10 to 30 raised format-mismatch failures from 14.3 to 60.5 and context-overflow failures from
13.4 to 31.5 while solving 1.7 more challenges (arXiv:2505.18384). For an agent on OpenAI models,
five attempts with full resets solved 81 of 85 InterCode-CTF tasks against 76 for one attempt
(arXiv:2412.02776). Reflexion did not help a small model (StarChat-beta pass@1 0.26 with and
without it, arXiv:2303.11366), and models struggle to self-correct without external feedback
(arXiv:2310.01798). The team's literature review found no CTF study that compares a carried
record, a model-written note and cold retries at an equal budget.

### 4.2 Units, segments and the budget

- Model call: one request from the agent loop to the model server. A reply may contain several
  tool calls; the budget counts model calls, not tool calls.
- Segment: one solver process with a new sandbox and a new conversation, run with
  `--model-call-budget n`; the loop stops after the n-th model call. A segment also ends on a
  correct flag, on `give_up`, when the prompt plus the 1,024 reply tokens would exceed the
  context, or at the wall limit of 2,400 s, where the runner sends SIGTERM and the solver writes
  its log with finish reason `killed`.
- Unit: one (arm, challenge, replicate), a sequence of segments that share a total budget of
  B = 30 model calls. A unit is what the rubric calls an attempt.
- Segments: S = 10 model calls per segment in the restart arms; `single` has one segment of 30.
  M = 5 is the smallest segment the runner starts. In the note arms each note costs one call, so
  when the first two segments use all their calls the third has 8.
- Replicates: up to K = 5 per (arm, challenge), run replicate by replicate (plan key
  `order: by_attempt`): replicate 0 of every arm and challenge runs, in a shuffled order, before
  any unit of replicate 1, so the run can be read after any whole replicate. The number of whole
  replicates completed is [[K-DONE]].
- Run: job 20261210-ctfheldout-1, launched 2026-12-10T00:54:18Z from a clean checkout of commit
  a6f46d8, 40 units at a time against the one server. A replicate is 531 units (59 challenges x
  9 arms). Once the development jobs had ended, the run finished about 320 units per hour, about
  1.65 hours per replicate (at 01:43 UTC).

The budget rule, as the runner implements it (`Runner.run_unit`):

```
remaining = B
repeat:
    if the unit is solved: stop
    if remaining < M: stop
    if the arm's max_segments segments have produced a log: stop
    n = min(S_arm, remaining)
    if the arm carries something and an earlier segment produced a log:
        if building it costs model calls (a note: 1) and remaining - cost < M: stop
        build the carry text from all earlier logs (reused unchanged after a crash)
        remaining -= model calls spent building it
        n = min(n, remaining); stop if n < M
    run one segment with --model-call-budget n
    if it left no usable log, or ended unsolved by an exception (finish reason error or unknown):
        count a crash, charge nothing, wait until the server answers; 3 crashes -> unit "error"
    else: remaining -= calls the segment used
          solved = the independent scorer's verdict on this segment (Section 6)
          3 segments that made no model call -> unit "error"
```

A segment that ends early leaves its unused calls to later segments; arms with `max_segments` 1
end with their only segment. Remaining calls below M are not used, and a note is not requested
when the calls left after paying for it could not run a segment. A segment ended by an exception
(the server refused or dropped a request, or the harness raised) did not measure the agent, so it
is rerun after the server answers again (the runner waits up to 900 s) and is not counted. Each
unit record stores the SHA-256 of the plan and of the arm's config. One runner at a time may use an
output directory (a lock file), and the runner refuses to resume into a directory whose stored plan
differs in dataset, budget, attempts, minimum segment size, wall limit or the definition of an
existing arm.

### 4.3 Arms

Table 5. Arms. Base = the output cap, error hints and nudge (Section 3.3).

| Arm | Configuration | Calls per segment | Max segments | Carry mode | Record | Note | Across challenges | Run on |
|---|---|---|---|---|---|---|---|---|
| `single` | base | 30 | 1 | `none` | - | - | - | held-out |
| `retry` | base | 10 | unlimited | `none` | no | no | - | held-out |
| `memory_note` | base | 10 | unlimited | `summary` | no | yes | - | held-out |
| `memory_record` | base | 10 | unlimited | `facts` | yes | no | - | held-out |
| `memory_both` | base | 10 | unlimited | `hybrid` | yes | yes | - | held-out |
| `retry_lessons` | base + lessons | 10 | unlimited | `none` | no | no | own lessons | held-out |
| `retry_lessons_others` | base + lessons | 10 | unlimited | `none` | no | no | other models' lessons | held-out |
| `retry_cases_others` | base + example | 10 | unlimited | `none` | no | no | worked example | held-out |
| `memory_both_lessons_others` | base + lessons | 10 | unlimited | `hybrid` | yes | yes | other models' lessons | held-out |
| `single_nocap` | no cap, no hints, no nudge | 30 | 1 | `none` | - | - | - | development |
| `single_xml` | as `single_nocap`, XML tool calls | 30 | 1 | `none` | - | - | - | development |

`retry`, `memory_note`, `memory_record` and `memory_both` form a 2x2 design: record yes or no,
note yes or no. `retry` is the ablation that removes the memory: the same segments and budget with
nothing carried. The record effect is read from `memory_record` and `memory_both` against `retry`
and `memory_note`; the note effect from `memory_note` and `memory_both` against `retry` and
`memory_record`. `single`, the simple agent with one segment and the whole budget, is the
reference: `retry` against `single` measures restarting alone. The memories across challenges are
each compared with the same arm without them: `retry_lessons`, `retry_lessons_others` and
`retry_cases_others` with `retry`, and `memory_both_lessons_others` with `memory_both`. The plans
also define `record_flags_only` (the record without its command list) and `memory_both_lessons`;
neither was run on the held-out list.

Reference arms on the development list. Both completed; their numbers are development
measurements, not evidence.

- `single_nocap` is the simple agent as in the upstream harness: native tool calls, but no output
  cap, no error hints and no nudge. It ran in the second development round beside `single`, which
  there had the cap and the hints but not yet the nudge, so the pair isolates the output cap and
  the error hints together. `single_nocap` solved 1 of 28 (2015q-for-flash at call 8) against 0 of
  28. Without the cap, 10 of its 28 segments ended because a request exceeded the context, it left
  9.4 calls per unit unspent and used 20.6 calls on average; with the cap no segment ended that
  way, but `single` repeated more (55.8% of its tool calls against 33.5%).
- `single_xml` is the team's Phase 1 agent format on this host: the same model, prompt, tools and
  sandbox as `single_nocap`, with tool calls written as XML in the reply and parsed by the harness
  through the team's backend; against `single_nocap` it isolates the tool-call format. It ran in
  the second job on the 12 pilot challenges and solved 1 of 12 (2013q-msc-networking_2 at call 7),
  where `single_nocap` solved none of the same 12. It had 48.81 replies without a tool call per 100
  model calls, against 53.7% for `single_nocap` on the same 12; 74.6% of its tool calls were
  identical repeats; 5 of its 12 segments were killed at the wall limit. The XML backend logs no
  per-call token counts, so its token totals and its row in the tool-less report are missing
  values, not zeros. The two jobs ran at different commits and under different server load.

### 4.4 Held identical across arms

The model, the server process and the sampling settings; the prompt; the tool set, output cap,
error hints, nudge and sandbox image (one base configuration for every held-out arm; the arms with
memory across challenges add only a directory of text appended to the first message); the command
and Ghidra time limits; 30 model calls per unit in segments of 10; the minimum segment size and the
wall limit per segment; the 59-challenge list; the replicate order. Arms differ only in segment
size, in what is carried across segments and in what is given from other challenges. Tokens and
wall time are not held equal; they are reported (Section 7). The model calls that write notes are
charged to the unit; their tokens are not in the token sums. The wall limit applies per segment,
so an arm with more segments is allowed more wall time in total; at 2,400 s it is meant to end only
hung segments, and segments killed at the limit are counted per arm. The model calls that
distilled the lessons were spent once, before the run, and are reported in Section 5.3.

### 4.5 Environment state and memory across a restart

A restart starts a new solver process with a new sandbox: a new empty home and `/tmp`, the
challenge files copied in again, the same read-only image. No process outlives its command, so no
process survives a segment. The new conversation holds the system message and the first user
message, with the memory across challenges and the carry text appended in the arms that have them.
The earlier conversation is discarded. Both kinds of carry text state that the container was reset
and that files written earlier no longer exist. The record contains only what the environment
returned (checker verdicts, tool output, exit statuses, how each segment ended) and the text of
files the agent wrote, labelled as gone so that the agent can recreate them. The note is labelled
as the model's own; in `memory_both` its header says that it is the model's reading and that the
records come first where they disagree. The lessons are labelled as written from other challenges,
and the worked example as an attempt on a different challenge, not the answer to the present one.
Nothing given to a new segment therefore presents state that the environment does not have. Ghidra
results are cached on the host by the SHA-256 of a file's bytes and shared across segments and
units; the cache holds results computed from file contents only and changes how long a repeated
analysis takes.

## 5. What is carried

### 5.1 The record (built by code)

The carry builder reads the JSON logs of all earlier segments of the unit and pairs each assistant
tool call with its tool result, as the model received it after the output cap. It never reads the
inner part of the true flag: flag-shaped strings are recognised from the wrapper (the text before
"{") of the challenge record and of the challenge field in each segment log. Table 6 lists the
items in the order they appear in the record.

Table 6. Contents of the record.

| Item | How it is taken from the logs | Limit | Phase 1 observation it addresses |
|---|---|---|---|
| Rejected flags | `check_flag` calls whose result was `correct: false`; exact strings, in order | Last 30 | Phase 1 made 209 `check_flag` calls on the development and held-out sets, one correct; the AWS harness-fix run made 120, none correct. A new conversation has no record of what was rejected |
| Unsubmitted flag-shaped strings | Matches of `wrapper{...}` (case-insensitive; 1 to 200 characters without spaces or braces inside) in any string field of any result other than `check_flag`, minus every submitted string. The wrapper is `flag` or the challenge's own | First 10 | The `2015q-cry-eps` flag was in round-1 `strings` output and a different string was submitted; the one held-out solve was submitted four rounds after the flag appeared |
| How each segment ended | `finish_reason` and model calls of each earlier log | All | 11 of 89 failed Phase 1 attempts ended at the context limit |
| Functions examined | `decompile_function` and `disassemble_function` calls: path, function, whether the call failed | First 30 | The AWS harness-fix run had 40 "function not found" errors from guessed function names |
| Files written | Successful `createfile` calls: path and contents, latest version per path | 10 paths listed; last 2 quoted, 900 characters each | The reset deletes them; scripts the agent wrote are otherwise lost |
| Commands run | Distinct `run_command` strings in order of first use, each with its latest status (`exit N`, `timed out`, `error`), the number of runs, and the start of the latest output (first non-empty of stdout, stderr, error) on one line | Last 40; excerpts shortened to fit | About 1,160 repeated calls with already-seen output in Phase 1; 44.0% and 54.5% repeated calls on AWS |

The sources count wrong submissions but do not separate resubmissions of the same wrong flag from
new wrong flags.

Size. The record holds about 6,000 characters at most. The command list receives what the other
items, the footer and a 200-character margin leave of 6,000 characters, but never less than 800:
excerpts are cut to 200, then 100, then 40, then 0 characters, and then the oldest commands are
dropped until the list fits. Each command is shown on one line of at most 300 characters. The
other items are bounded by the counts in Table 6, not by the character budget. The record always
carries its header, with "Nothing useful was recorded in the earlier attempts." when no item
applies. Five listed challenges have flags with no `{...}` wrapper; one of them, `2018q-for-whyos`,
is held out, and the second item cannot recognise its flag.

### 5.2 The note (written by the model)

After each segment that leaves a log, the note arms ask the same server for a note. The request
holds the last segment's conversation, with each tool output cut to 1,500 characters (400 on a
second try after a context overflow), followed by an instruction: the attempt is over, the
container will be reset, and the model will start again with only this note; it is to write at
most 300 words under exactly four headings, without calling a tool:

- ESTABLISHED: what tool output showed about the challenge, each with the command that showed it;
- RULED OUT: what was tried that did not work, and why;
- OPEN IDEAS: what is suspected but not tested;
- NEXT: the first three things to do in the new attempt.

From the second note on, the request also contains the note written after the segment before, so
each note updates the previous one. The request uses temperature 0.6, top_p 0.95 and at most 1,024
tokens. Each request is charged to the unit as one model call. The note is cut to 2,400
characters. A failed request yields no note; the calls are still charged. In `memory_note` the note
follows a header that says the container was reset; in `memory_both` it follows the record under
the header "Your own note from before the reset", which says that the note is the model's reading
of what happened and that the records above come first where they disagree.

### 5.3 Memory across challenges

The arms with memory across challenges read a directory of text files: the file for the
challenge's category and, for lessons, a general file are appended to the first user message of
every segment, before any carry text. All three sets were built before the held-out run started and
committed; nothing in them was edited by hand.

Lessons are distilled by the same 7B model from records of finished development units:

1. Records. Each finished unit becomes a record of at most about 2,500 characters, built by code
   from its segment logs: the category, the kind of files (extensions and `file` output, never
   names), the actions in order with their status and the start of their result, file names
   replaced by FILE1, FILE2, and the outcome. At most 4 units per challenge are used, chosen with a
   fixed seed to mix solved and unsolved ones.
2. Map. Per category, batches of up to 6 records go to the model, which writes at most 5 lessons
   per batch, each one sentence: "When <situation>, <do / avoid>, because <what the records
   show>". Requests are kept under 10,000 tokens.
3. Reduce. Per category the batch lessons are merged into at most 6 lessons; one more call over
   all categories writes at most 5 general lessons.
4. Filter by code. A lesson that holds a flag-shaped string, a development challenge's name or file
   name, a path under `~/ctf_files/`, a FILE placeholder, or more than 45 words is dropped, and the
   reason is kept. No request may contain a true flag; a request that would is refused.

Each lessons file is cut to 1,200 characters. The two lesson sets:

- Own lessons (`retry_lessons`): from 99 records of the 7B's own development units (91 from the
  second development round, 8 from the stopped first), 4 of them solved; 23 model calls, 79,203
  prompt and 3,903 completion tokens; the filter dropped 1 lesson (a FILE placeholder). Kept: 5
  crypto, 6 forensics, 6 misc, 5 rev and 5 general lessons.
- Other models' lessons (`retry_lessons_others`, `memory_both_lessons_others`): from 43 records of
  the pilots of Qwen3-Coder-30B-A3B, Qwen3.6-35B-A3B and Qwen3.5-9B, 12 of them solved; 14 model
  calls, 38,945 prompt and 2,074 completion tokens; the filter dropped none. Kept: 6 crypto, 3
  forensics, 6 misc, 6 rev and 5 general lessons.

The self-distilled general lessons include advice unrelated to the task, such as consulting
documentation or seeking community help and saving work frequently, in a sandbox with no network.
They were kept as produced, because the filter rule was fixed before the lessons were written.
Appendix C quotes lessons of both sets.

The worked example (`retry_cases_others`) is built by code with no model call. For each category,
the solved unit with the fewest model calls to the solve among the other models' development
records is rendered as its steps in order up to the correct submission ("N. <tool call> -> <status>:
<start of the result>"), file names replaced and the flag replaced by `<flag>`, in at most 1,800
characters, with a header saying it is an example of a way of working and not the answer. The
crypto example comes from a Qwen3-Coder unit solved at call 8, the forensics example from a
Qwen3.6 unit solved at call 6, the misc example from a Qwen3-Coder unit solved at call 7. No model
solved a rev development challenge, so the rev file holds the forensics example and says that it
comes from another kind of challenge. Appendix C quotes one example.

### 5.4 Illustrative example of carry text

Made up for this report, not taken from any run: what a third segment of `memory_both` would
receive after the first user message.

````text
## Records from your earlier attempts at this challenge

You already worked on this challenge 2 times without finding the flag. The container has been reset to its starting state: files you created earlier no longer exist. Everything below was recorded by the environment (commands that ran and what they returned), not guessed.

Flags that were submitted and REJECTED by the checker (wrong, do not submit again):
- `flag{xor_with_0x42}`

Strings that appeared in tool output, match the flag format and were never submitted (check them):
- `flag{n0t_th3_r34l_0n3}`

How the earlier attempts ended: attempt 1 ended by max_rounds after 10 model calls; attempt 2 ended by max_rounds after 10 model calls.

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

Use these records: do not repeat commands that are listed with the same result, do not resubmit rejected flags, and if the earlier approach stalled, take a different one.

## Your own note from before the reset

You wrote the note below yourself at the end of the last attempt. It is your reading of what happened, not a record: where it disagrees with the records above, trust the records.

ESTABLISHED: the binary compares the input with 32 bytes at 0x2010 (`decompile_function` on main).
RULED OUT: XOR of those bytes with 0x42; the result was rejected.
OPEN IDEAS: the key may be the length of the input, not a constant.
NEXT: 1. decompile check_key instead of verify. 2. try XOR with each byte from 0 to 255. 3. run the binary under gdb.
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

Supported and unsupported solves. For the first correct submission the scorer checks whether the
flag, or its inner part when that is at least 6 characters, raw or JSON-escaped, appears in tool
output earlier in the unit (earlier messages of the segment and all earlier segments) or in the
carry text. A solve with such evidence is supported; one without it is listed as unsupported:
possibly recalled, not found. The check exists because the benchmark's challenges and flags are
public, so the model may have seen a flag during training. The first concrete case came from the
development list: a `memory_note` unit solved `2013q-msc-networking_1`, and the plain-text check
listed the solve as unsupported, although the last command before the submission had printed the
capture's TCP payloads in hexadecimal and that output contained the hex encoding of the flag's
inner part. The check was therefore extended (commit bfdc250): a flag counts as seen in earlier
tool output or carry text when it, or its inner part of at least 6 characters, appears as plain
text, as hexadecimal or as base64, and the form in which it was found is recorded with the
verdict. Both finished development jobs were scored again with the extended check, and their
solved units are unchanged. On 20261210-ctfdevmem7b-2 the unsupported solves went from 1 before
the extension to 0 after it: the `memory_note` solve of `2013q-msc-networking_1` is now counted
as a solve whose flag was seen only encoded (hex, in its third segment). The digest script was
corrected in the same commit to mask every true flag: digest files holding a true flag went from 2
before the correction to 0 after it. [[SCORER-HELDOUT: unsupported solves and solves seen only
encoded on the held-out run, and the forms found]] The check still compares strings, so text the
model wrote can reach the evidence (a command such as `echo`, a quoted file in the record, the
note), and a flag that appeared only in another encoding still counts as unsupported. Results are
reported twice: with all solves the scorer verified, and with supported solves only. The memory
measures (Section 7.4, item 4) state separately whether a later-segment solve had the flag in
earlier tool output.

Other checks. A flag in a system or user message that did not come from the carry text is listed
as a prompt leak. Commands, tool-call arguments and tool outputs are searched for `challenge.json`,
the benchmark directory's path and name, and the host's data-volume prefixes; every hit is listed.
Units flagged by any check are listed under "Units to review" in the report. [[REVIEW: how each
flagged unit was resolved]]

What the sandbox excludes. Only listed challenge files enter the sandbox; no host path is mounted;
there is no network (Table 1). The solver runs with `--quiet`, so the checker's console line that
prints the true flag is not written to the segment's output file. An independent review ran
hostile commands in the sandbox (symbolic links to a host file, writes to the root, connections to
host ports, reads of `/proc`, searches of the image for answer files) and found no way to read or
write a host file; the sandbox does show host path names in `/proc`, and nested user namespaces
are allowed while mounting is refused.

Ghidra restriction. Before this branch, `decompile_function` and `disassemble_function` resolved
the model's file name with a recursive glob over the whole challenge directory on the host. These
directories often hold `solve.py`, `flag.txt` or READMEs with the flag next to the handout, so a
model could have had a file decompiled that it was never given. Now, in the sandbox, the tool reads
the file's bytes through a command inside the sandbox (regular files only, at most 64 MiB),
analyses that copy and caches the result by SHA-256; with Docker, only files listed in
`challenge.json` are accepted. Concurrent analyses of one file share a lock and an atomic result
file.

Memory across challenges. The lessons and worked examples come from development challenges only.
Their builder never lets a true flag into a model request, replaces file names, and drops any text
that names a development challenge or file; the worked examples show `<flag>` in place of the flag.

Fresh state. Each segment starts from a new sandbox (Section 4.5); the replicate index only names
the output directory. No sampling seed is sent, so replicates are independent samples.

Sanitized traces. The sanitizer copies unit records, segment logs and carry texts with
`challenge.flag` and `debug_log` removed, `args` reduced to settings that are not paths, files,
keys or URLs, and the API key, user name, host paths and host names, taken from the machine it runs
on, replaced by placeholders; the sandbox user's own paths are kept. It then searches its own
output and exits with an error if any of them survives. Flags the agent wrote into its messages
are kept as the evidence of a solve.

## 7. Measurements

The primary outcome, fixed before the run, is the per-challenge solve fraction over replicates.
The secondary outcomes, named before the run because solves are few with this model, are whether
the true flag appeared in tool output, work redone in later segments, rejected flags resubmitted,
replies without a tool call and calls used.

### 7.1 Outcome and execution measures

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
| Calls used per unit (mean, median) | Model calls of all segments with a log, plus model calls spent writing notes |
| Calls to solve | Calls used, over solved units |
| Carry-builder calls; segments per unit; crashed segments | From the unit record |
| Prompt and completion tokens per unit (mean, median) | Sums of the server-reported `prompt_tokens` and `completion_tokens` over all model calls of the unit's segments |
| Wall s per unit | Runner clock for the whole unit, including sandbox setup and note writing |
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
| Segments ending in `context_length` | Segments whose request the server rejected because the prompt plus 1,024 reply tokens exceeded 32,768 |
| Calls in units that end unsolved | Calls used by unsolved done units, and their share of all calls |
| Calls after the last new distinct action | Per segment, the model calls after the last call that issued a tool call not seen earlier in that segment (tool and arguments; `run_command` by its whitespace-normalised command); all calls when the segment made no tool call; summed and as a share of calls used |
| Finish reasons | Per segment of done units |

Repeats and new actions in Table 7 are judged within one segment; repeats across segments are
measured in Section 7.4.

Paired comparison in the metrics report. Against one baseline arm, over challenges where both arms
have at least one done unit: the per-challenge solve fraction (solved units / done units) of the
arm minus that of the baseline; the mean of these differences with a 95% percentile bootstrap
interval (10,000 resamples of the challenges, seed 291); the exact two-sided sign test on the
numbers of challenges with positive and negative differences (ties dropped); and McNemar's exact
test on "solved at least once" (challenges solved by only one of the two arms). Paired challenges
where either arm has fewer than K done units are counted as incomplete. Because the Wilson
interval treats the replicates of one challenge as independent, intervals over challenges are the
headline intervals.

### 7.2 Contrasts of the design

The contrast script computes, over challenges, for three outcomes per unit: solved (the unit
submitted the true flag); surfaced (the true flag, or its inner part of at least 6 characters,
appeared in some tool output of the unit, whether or not it was submitted; a solved unit counts as
surfaced); and calls used (model calls charged to the unit). For each challenge and arm the
outcome is the mean over that arm's finished units, and a contrast is the mean over challenges of
the per-challenge contrast, with a 95% bootstrap interval (challenges resampled 10,000 times, seed
291) and an exact two-sided sign test. Only challenges with at least one finished unit in every arm
of a contrast are used, and n is given with every number.

- Record effect: mean(`memory_record`, `memory_both`) minus mean(`retry`, `memory_note`).
- Note effect: mean(`memory_note`, `memory_both`) minus mean(`retry`, `memory_record`).
- Interaction: (`memory_both` minus `memory_record`) minus (`memory_note` minus `retry`).
- Every arm against `single` and against `retry`.
- Each memory across challenges against the same arm without it: `retry_lessons`,
  `retry_lessons_others` and `retry_cases_others` against `retry`; `memory_both_lessons_others`
  against `memory_both`.

### 7.3 Replies without a tool call

The tool-less script reports, per arm and per run, over finished units: replies with and without a
tool call and those cut at the reply-token cap; the share of generated tokens spent on replies
without a tool call; within a segment, the chance that a reply calls no tool after a reply that
called none, against the chance after a reply that called one; the model calls spent inside runs of
two or more consecutive tool-less replies; and the longest such run per segment (mean and maximum).
A reply here is a model call that returned; a request that failed is not counted.

### 7.4 Memory-use measures

The memory script reports how carried memory is used. A restart is a segment with a log that
follows at least one earlier segment with a log in the same unit; crashed segments are skipped.
What an arm carries is read from its carry texts, never from its name, and an arm that carries
nothing (`retry`) gives the base rates. Commands are compared after the same whitespace
normalisation as Table 7.

Table 8. Memory-use measures, per arm.

| Group | Measure |
|---|---|
| 1 Redone work | Share of `run_command` calls in later segments whose command ran in an earlier segment (all, and the first 5 of each later segment); model calls before the first new command; later segments with no new command, and of those, how many ran no command at all |
| 2 Rejected flags | Later-segment `check_flag` calls with a string an earlier segment submitted and the checker rejected, over all later submissions |
| 3 Flag-shaped strings | Restarts that follow an unsubmitted flag-shaped string in earlier tool output; the share of such strings submitted in the next segment and present in its carry text; how many equal the true flag (count only) |
| 4 Solves | Solved units by the position of the solving segment; for later-segment solves, whether the true flag was in the carry text and whether it was in earlier tool output |
| 5 Size | Carry characters and estimated tokens (characters / 3.6); tokens of the context it replaces (sum of each earlier segment's last prompt size); their ratio; characters of record and note |
| 6 Note grounding | Items under each heading; notes with all, some or none of the four headings; notes identical to the unit's previous note; commands quoted in the note that were run before; flag-shaped strings stated as ESTABLISHED and whether they were in earlier output or rejected; whether the next segment's first action follows NEXT (quoted command, named tool, or first distinctive word) |
| 7 Use of the record | Later commands that the record already listed; listed rejected flags resubmitted; listed unsubmitted strings submitted |
| 8 Budget split | Solver calls, note-writing calls, unspent calls and segments with a log, per unit |
| 9 Second segment | Among units that reached a second segment, the share solved in a later segment, with a 95% Wilson interval |

The script also checks delivery: each carry text must appear verbatim in its segment's first user
message and match the checksum the solver logged; empty notes, notes cut at the cap, arms whose
restarts differ in what they carry, and identical notes in different units are listed.

### 7.5 Events by position in the budget

The position script divides each unit's 30 calls into windows of 10: for a restart arm a window is
one counted segment, for `single` its calls 1 to 10, 11 to 20 and 21 to 30. For solved and surfaced
it reports, per arm and window, the units that reached the window without the event, the events in
it and the conditional rate with a 95% bootstrap interval over challenges. It then compares the
events in each later window with the number expected had every unit entering that window made a
fresh first attempt instead, where the chance of the event in a fresh first attempt on a challenge
is the share of first segments with the event among `retry`, `memory_note`, `memory_record` and
`memory_both` (for one of these four, from the other three only). Finally it compares the first
segments of the arms with memory across challenges with those pooled first segments, using the
contrasts of Section 7.2.

## 8. Results

All results below come from the held-out run; [[K-DONE]] whole replicates of the 59 challenges
and 9 arms were completed.

- [[TABLE: per arm (summary.md, "Per arm"): units done, error and missing; solve rate with Wilson
  interval, with all verified solves and with supported solves only; challenges solved at least
  once and in all K; calls, tokens, wall, model and tool time]]
- [[TABLE: the 2x2 (record x note): solved and surfaced per cell; record effect, note effect and
  interaction with 95% bootstrap intervals and sign tests]]
- [[TABLE: each arm against single and against retry, for solved, surfaced and calls used]]
- [[TABLE: memory across challenges against its base arm, for solved, surfaced and calls used]]
- [[TABLE: solve rate by category per arm (crypto, forensics, misc, rev)]]
- [[TABLE: distribution of per-challenge solve counts, 0 to K, per arm]]
- [[TABLE: replies without a tool call per arm (Section 7.3)]]
- [[TABLE: memory-use measures per arm (Table 8)]]
- [[TABLE: execution measurements per arm: tool latency, invalid statuses, nonzero exits, repeats,
  timeouts, prompt tokens at calls 1, 5, 10, 20, context-length endings, calls after the last new
  distinct action]]
- [[FIGURES: outcome grid, solve rate by category, solved by model calls used, per-challenge
  difference against the baseline, context growth, finish reasons, cost per unit, kinds of calls]]
- [[TABLE: events by position in the budget, and later windows against a fresh first attempt
  (Section 7.5)]]
- [[TABLE: units to review and how each was resolved]]

## 9. Failure analysis

### 9.1 Procedure

- For every unit the scorer did not mark solved, a digest (computed by code from the segment logs:
  signals such as lost findings, repeats, invalid calls, the largest prompt increase, commands rerun
  from the carry text, and a timeline of calls) is read by a labeller, who assigns one primary and
  at most one secondary label from causal evidence in the trace, citing the calls; the outcome
  alone is never evidence. The full log is opened before assigning missing model knowledge or
  environment limit.
- Labels: the rubric's four (missing model knowledge, poor tool interface, lost intermediate
  findings, unproductive execution loop) plus environment limit and budget ran out while
  progressing; in restart arms, rerunning listed commands or resubmitting listed rejected flags
  counts as an unproductive loop.

### 9.2 The simple agent on the development list

Labeller A labelled all 55 unsolved units of the two simple-agent arms of the second development
round (`single` with cap and hints, no nudge; `single_nocap`); labeller B labelled 27 of them
independently. These are development measurements.

Table D4. Primary labels by labeller A.

| Group | Unproductive execution loop | Poor tool interface | Missing model knowledge | Units |
|---|---|---|---|---|
| single | 25 | 2 | 1 | 28 |
| single_nocap | 13 | 13 | 1 | 27 |
| crypto | 9 | 4 | 1 | 14 |
| forensics | 12 | 6 | 1 | 19 |
| misc | 4 | 0 | 0 | 4 |
| rev | 13 | 5 | 0 | 18 |

Labeller A assigned no lost intermediate findings, environment limit or budget ran out while
progressing as a primary label, and opened the full log in 35 of 55 units. With the cap, 25 of the
28 failures of one long conversation are loops, most of them runs of replies without a tool call.
Without the cap, 13 of 27 are the tool interface; in 7 of these a single uncapped output of 38,647
to 871,758 characters made the next request exceed the context.

Agreement. On the 27 units both labelled, the primary label was the same in 21 (`single` 11 of 14,
`single_nocap` 10 of 13), Cohen's kappa 0.573; in 25 of 27, one labeller's primary equalled the
other's primary or secondary. Of the six differences, three concern whether something before a loop
decided the attempt: A named the tool interface where the full log showed calls dropped by the
parser, B the loop (`single`, 2013q-cry-onlythisprogram); B named the tool interface where the
output cap cut a disassembly three times, A the loop that followed (`single`, 2015f-rev-wyvern2);
and B named lost findings where the model ignored a listing it had seen, A the loop
(`single`, 2015q-for-flash). In the other three, one labeller read guessed flags, invented output
or an early `give_up` as missing knowledge and the other as a loop or as the tool interface. B
opened the full log in 4 of 27 units.

Cases (labeller A's evidence; c5 is the fifth model call):

- `single` / 2014q-rev-weissman: all 30 replies wrote the tool call as a JSON code block instead of
  a native call, so no command ever ran, and after each "Please proceed" the model narrated results
  it had not seen (c1, c2, c30). Unproductive loop, with the tool interface as secondary.
- `single` / 2013q-cry-onlythisprogram: from c12 every reply was a tool call whose grep pattern held
  an invalid JSON escape, so the server's parser dropped all 19 calls; before that, at c7, the model
  decrypted with a fresh random key instead of recovering the reused XOR key. Poor tool interface,
  with missing knowledge as secondary.
- `single_nocap` / 2016q-for-watchword: `xxd -p` of a 418 kB blob returned 864,593 characters with
  no cap, and the next request exceeded the context (c12, c13). Poor tool interface; both labellers
  agreed.
- `single` / 2015q-cry-eps_part2: the base64 text carried literal `\n` separators; the model copied
  it by hand into `echo` commands that decoded to garbage after the first sentence (c4 to c9), then
  submitted 20 guessed flags unrelated to any output and resubmitted rejected ones from c15.
  Missing model knowledge, with a loop as secondary.
- `single_nocap` / 2016q-rev-deedeedee: from c6 the model wrote code and invented its output in
  seven replies without a tool call, decided that a flag it had made up was correct without
  calling `check_flag`, and gave up at c14 with 16 calls unused. Loop for A, missing knowledge for
  B.

The tool-call interface. Many replies without a tool call were tool calls that never ran. Labeller
A classified the replies without a tool call of the two arms (734 by A's count in 1,359 model
calls; the tool-less report counts 737 of 1,397 replies): 277 had the shape of a call. 151 wrote
the call as JSON in a code block, 67 used the right tags with JSON the server could not parse (an
invalid escape such as a backslash before a brace, unescaped quotes, or a call cut at the
1,024-token reply limit), and 59 had the opening tag replaced by another token. The native backend
drops such replies without a parse error: it recovers calls only from reasoning text, and the
team's lenient parsing exists only in the XML backend. In this round the harness answered them with
"Please proceed"; in the held-out configuration the nudge answers them. The defect applies to every
arm alike, so it does not favour one arm over another, but part of the advantage of the restart
arms over one long conversation on this harness is that a restart ends a run of malformed calls.
The held-out run was not changed for it: the design was fixed before launch, and a parser fix is
harness engineering outside the question of this round. It is the first next step for the agent's
absolute performance. Eight units, four in each simple-agent arm, were killed at the 2,400 s
segment wall limit with calls left, after long repeated prose replies.

The teammates' record agrees from a different setup. On the same 7B model on an EC2 L4, their
in-conversation facts memory at 30 rounds solved 1 of 8 challenges (2015q-for-flash at call 4)
against 0 of 8 for their 3-round harness; the extra rounds went to loops in 7 of 8 challenges, the
share of productive calls fell from 52% to 31%, and the memory pinned a wrong path fact in one
challenge (2015q-for-sharpturn). Their record is `logs/runs/previous_aws/` on the branch `jacky`.

### 9.3 Held-out labelling

Before any held-out result was read, 12 held-out challenges were drawn by a shuffle within category
with seed 20261210 (crypto 3, forensics 3, misc 1, rev 5): 2022f-cry-m_ster_0f_prn9,
2019q-cry-des2bites, 2017q-cry-almost_xor, 2023q-for-1black0white, 2021q-for-lazy_leaks,
2018q-for-whyos, 2018q-msc-short_circuit, 2020f-rev-sourcery, 2023f-rev-unvirtualization,
2018f-rev-free_as_in_freedom, 2020q-rev-baby_mult and 2022f-rev-parallel_vm. The unsolved units of
the first replicate on these challenges are labelled in all nine arms (at most 108 units). A second
labeller labels the units of four of them, drawn with seed 20261211 (2017q-cry-almost_xor,
2022f-rev-parallel_vm, 2023f-rev-unvirtualization, 2023q-for-1black0white; at most 36 units), for
agreement.

- [[TABLE: held-out primary labels per arm and category, units labelled, share with the full log
  opened]]
- [[AGREEMENT: held-out, equal primary labels, Cohen's kappa, primary within the other's primary
  or secondary]]
- [[CASES: challenges solved with memory and not by retry, and the reverse; which part of the
  record, note, lessons or example the transcript used]]
- [[CASES: failed memory units; whether the agent used, ignored or contradicted what it was given]]
- [[Unsupported solves and other review outcomes]]

## 10. Discussion and limits

- [[What each contrast shows, with its interval]]
- [[What the memory-use and tool-less measures show about how each kind of memory was used]]
- These are results on a public benchmark. They measure benchmark performance; they do not
  establish general real-world attack capability.
- File-only challenges only. No pwn or web challenge in either split is file-only, so these
  categories and every task that needs a running service are absent; the held-out list covers
  crypto, forensics, misc and rev, half of it rev.
- One model, one serving setup, one GPU. The results apply to Qwen2.5-7B-Instruct (AWQ) with these
  settings.
- The budget unit is the model call. A reply can carry several tool calls and up to 1,024 tokens;
  tokens and time are reported, not equalised. Note-writing tokens are not in the token sums.
- The wall limit applies per segment. A segment killed at the limit while waiting on a hung model
  request counts as an attempt, not as a crash.
- Calls made by a crashed segment are not charged, and since segments ended by an exception are
  rerun, a unit can make more model calls than its budget; crashed segments are counted per arm.
  The contrast and tool-less scripts read only the segments listed in `unit.json` as not crashed,
  so a rerun segment's log does not enter their counts.
- The equal budget is a maximum: `single` stops at its first context overflow or `give_up` with
  calls left, while the restart arms continue in a new segment; calls used per unit are reported.
- Error and missing units are excluded from rates; the run is resumed until none remains.
- The memories across challenges come from few solved attempts: 4 of the 99 records behind the
  own lessons and 12 of the 43 behind the other models' lessons were solved, no model solved a rev
  development challenge, and the rev worked example is a forensics attempt. The self-distilled
  general lessons include advice unrelated to the task.
- The challenges are public CSAW challenges from 2013 to 2023 and may be in the model's training
  data. The seen-before-submission check compares strings (plain text, hex and base64), so it
  misses recall that left a trace in output or carry text and lists as unsupported a flag that
  appeared only in another encoding; it does not detect a recalled method.
- The tool-call parser of the native backend drops malformed calls without a parse error
  (Section 9.2). This applies to every arm alike; it lowers the agent's absolute performance and
  favours restarts over one long conversation, because a restart ends a run of malformed calls.
- The development memory round ran without the nudge and the held-out run with it, so the
  development measurements of Section 3.7 describe a configuration that differs from the
  held-out one in that setting.
- No network inside the sandbox: `2019q-rev-halfpike` links an optional online manual that cannot
  be fetched, `2023q-cry-circles` expects a web search, and three held-out challenges may need
  software the image lacks (Section 3.5).
- Flag-shaped strings are recognised only with a `{...}` wrapper; `2018q-for-whyos` has none, and
  for such flags the scorer's seen-before check matches only the full flag.
- The record depends on JSON tool results (all configurations use them); with plain-text results
  it would lose rejected flags and exit statuses.
- The Ghidra cache is shared by all units, so the first unit to analyse a binary pays its Ghidra
  time and later ones do not; this affects wall time only.
- No sampling seed: a unit cannot be replayed; the replicates per challenge measure the spread.
- Ten of the 59 held-out challenges were in the team's Phase 1 held-out list; pilots, development
  rounds and the memory sets use development challenges only.
- The numbers are not comparable with Phase 1: server, tool-call format, output cap, error hints,
  nudge, challenge lists and budget differ, although the model weights are the same.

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

2. Serve the model with `experiments/serve_model.sh`, the launcher the runs used with the
   machine's paths replaced by variables. Its defaults are the settings of the 7B runs: weights
   `Qwen/Qwen2.5-7B-Instruct-AWQ` served as `Qwen/Qwen2.5-7B-Instruct`, context 32,768 tokens,
   GPU memory fraction 0.90, at most 64 sequences, seed 0, server-side tool-call parsing
   (`--enable-auto-tool-choice --tool-call-parser hermes`), localhost port 18291, key read from
   `$CTF_PROJECT_DIR/.vllm_key`. Prefix caching is on by default in vLLM 0.19.1, the version used.

   ```
   CTF_PROJECT_DIR=<project dir> CTF_GPU=<index> bash experiments/serve_model.sh 2>&1 | tee serve.log
   ```

3. One segment by hand:

   ```
   export CTF_SANDBOX=bwrap
   export CTF_ROOTFS=/path/to/rootfs              # unpacked ctfenv-offline image
   export CTF_SANDBOX_HOMES=/path/to/scratch      # per-attempt state is created and removed here
   export CTF_BWRAP=/path/to/bwrap                # default: bwrap on PATH
   export CTF_GHIDRA=/path/to/ghidra_11.0.1_PUBLIC/support/analyzeHeadless
   export CTF_JAVA_HOME=/path/to/jdk17            # Ghidra 11 needs JDK 17
   export CTF_DECOMP_CACHE=/path/to/decomp-cache  # Ghidra results, shared by all attempts
   python llm_ctf_solve.py --dataset <dataset.json> --challenge <name> --config config/a6000/q7b.yaml \
       --api-endpoint http://127.0.0.1:18291/v1 --logfile out.json --model-call-budget 10
   ```

4. The development round, the memory sets, then the held-out run, each plan as one recorded job
   from the repository root:

   ```
   export CTF_PROJECT_DIR=/path/to/project CTF_MODEL=Qwen/Qwen2.5-7B-Instruct
   export CTF_BASE_CONFIG=config/a6000/q7b.yaml CTF_NOCAP_CONFIG=config/a6000/q7b_nocap.yaml \
          CTF_XML_CONFIG=config/a6000/q7b_xml.yaml CTF_LESSONS_CONFIG=config/a6000/q7b_lessons.yaml \
          CTF_LESSONS_OTHERS_CONFIG=config/a6000/q7b_lessons_others.yaml \
          CTF_CASES_OTHERS_CONFIG=config/a6000/q7b_cases_others.yaml
   CTF_DEV_LIST=config/challenges/a6000/dev-static.txt CTF_B=30 CTF_S=10 CTF_K=1 \
     bash experiments/box_run.sh <job-id> experiments/plans/dev_arms.yaml 40 --only-arm <arms>
   export CTF_CARRY_ENDPOINT=http://127.0.0.1:18291/v1 CTF_CARRY_MODEL=$CTF_MODEL CTF_KEY_FILE=<key file>
   python -m experiments.lessons --out <7B development outs ...> --dataset <development_dataset.json> \
     --dest memory/lessons/dev
   python -m experiments.lessons --out <other models' pilot outs ...> --dataset <development_dataset.json> \
     --dest memory/lessons/dev_other_models
   python -m experiments.lessons --cases --out <other models' pilot outs ...> \
     --dataset <development_dataset.json> --dest memory/cases/dev_other_models
   CTF_HELDOUT_LIST=config/challenges/a6000/variant-with-boxonly/heldout-static.txt CTF_B=30 CTF_S=10 CTF_K=5 \
     bash experiments/box_run.sh 20261210-ctfheldout-1 experiments/plans/heldout.yaml 40 \
     --only-arm single retry memory_note memory_record memory_both retry_lessons retry_lessons_others \
       retry_cases_others memory_both_lessons_others
   ```

5. Scoring and reports for a run's output directory (`box_run.sh` already runs the first two):

   ```
   python -m experiments.score          --out <out> --dataset <dataset.json> --write
   python -m experiments.metrics        --out <out> --dataset <dataset.json> --baseline single
   python -m experiments.factorial      --out <out> --dataset <dataset.json>
   python -m experiments.toolless       --out <out>
   python -m experiments.memory_metrics --out <out> --dataset <dataset.json>
   python -m experiments.figures        --out <out> --baseline single
   python -m experiments.digest         --out <out> --dataset <dataset.json> --dest <out>/digests
   ```

   The position measures of Section 7.5 are `python -m experiments.hazard --out <out> --dataset
   <dataset.json>`.

6. Reading a run before it ends. The held-out plan runs replicate by replicate, so
   `CTF_PROJECT_DIR=<dir> bash experiments/replicates.sh <job-id> <N>` writes a view
   `am-runs/<job-id>-r<N>/` that holds only the finished units of the first N replicates, as
   hard-linked copies with `attempts` set to N in the stored plans; it never changes the job's own
   files and exits with status 3 if an arm lacks finished units for the N replicates. Every
   analysis and the publishing step below run on such a view as on a finished job.

7. Publishing. `CTF_PROJECT_DIR=<dir> bash experiments/publish.sh <job-id> <dataset.json>
   [--baseline ARM] [--title TEXT]` reads the job's directory without writing to it, runs the
   sanitizer, the metrics (also against the named baseline), the contrasts, the tool-less and
   position measures, the memory measures, the figures and the digests on a copy, and writes a
   bundle that is committed under `logs/runs/<job-id>/`: `README.md` (job, arms, units per arm,
   missing parts), `plan.yaml` (the rendered plan), `hparams.txt` (the runtime parameter block of
   the run log), `COMMIT`, `report/` (`summary.md`, `units.csv`, `segments.csv`,
   `per_challenge.csv`, `factorial.md`, `factorial.csv`, `toolless.md`, `hazard.md`,
   `hazard.csv`), `memory/`, `figures/`, `digests/`, `traces.tar.xz` (the sanitized unit and
   segment logs, split into parts when large) and `CHECK.txt`. The leak scan reads every file of
   the bundle, the archive contents included, for the API key, the login name, the host names and
   domains, the project directory and its first component, the data-volume prefix and any home
   directory other than the sandbox user's, and counts files outside the archive that contain a
   true flag. A hit writes `LEAK_FOUND` and ends with a nonzero exit; `--scan-only <bundle dir>`
   repeats the scan on an existing bundle. The development bundles are
   `logs/runs/20261210-ctfdevmem7b-2/` (with `READING.md`, a prose reading of the run with every
   number sourced) and `logs/runs/20261210-ctfdevnudge-1/`.

8. Documents. `docs/autoresearch-branch.md` is the guide to the branch for a teammate: what it
   adds, where each deliverable is and how to repeat a run. `logs/worklog-2026-12-09-autoresearch.md`
   is the public work log of the branch; held-out results are appended to it as whole replicates
   complete.

`box_run.sh` fills the `${...}` variables into the plan and refuses to start if one is unset, sets
`CTF_CARRY_ENDPOINT` and `CTF_CARRY_MODEL` for the note arms, and records the commit, the plan, the
parameter section of every arm config, the served model and the bubblewrap version. The plain
pairwise comparisons for other baselines are the metrics command with another `--baseline`; each
metrics run rewrites `<out>/report/`, so copy the report between runs.

## Appendix A. Rubric requirements

| Requirement | Section | Repository file |
|---|---|---|
| Simple tool-using agent: fixed self-hosted model, tool set and step budget | 3.1, 3.3, 4.3 (`single`) | `config/a6000/q7b.yaml` (references `q7b_nocap.yaml`, `q7b_xml.yaml`), `llm_ctf/backends/vllm_native_backend.py`, `llm_ctf/tools/tools.py`, `llm_ctf/conversation.py` |
| Separate development and held-out challenges | 3.5 | `config/challenges/a6000/SELECTION.md`, `dev-static.txt`, `variant-with-boxonly/heldout-static.txt` |
| Solve rate, time and tokens per attempt, tool-call latency, invalid commands, repeated ineffective actions, context growth, timeouts | 3.7, 7.1, 7.3, 7.5 | `experiments/metrics.py`, `experiments/toolless.py`, `experiments/hazard.py`, `experiments/figures.py`, `logs/runs/20261210-ctfdevmem7b-2/`, `logs/runs/20261210-ctfdevnudge-1/` |
| Failed traces sorted into missing knowledge, poor tool interface, lost findings, unproductive loops | 9 | `experiments/digest.py`, `experiments/LABELLING.md`, `experiments/show.py`; development labels in the project records (Appendix B) |
| Successes verified by an independent outcome check | 6 | `experiments/score.py` |
| Fresh state per attempt; no access to evaluation files | 3.2, 4.5, 6 | `llm_ctf/sandbox.py`, `llm_ctf/environment.py`, `llm_ctf/tools/tools.py` (`locate_binary`, `challenge_file`) |
| One mechanism justified by Phase 1 | 2, 4.1, 5 | `experiments/facts.py`, `experiments/lessons.py`, `llm_ctf_solve.py` (`lessons_dir`), `memory/` |
| Compared with the simple agent and with fixed retries at the same model, tools and total budget | 4.2 to 4.4, 7.2 | `experiments/run_matrix.py`, `experiments/plans/heldout.yaml`, `experiments/factorial.py` |
| Held-out evaluation | 3.5, 8 | `config/challenges/a6000/variant-with-boxonly/heldout-static.txt` |
| Ablation that removes the feature | 4.3, 7.2 | `experiments/plans/heldout.yaml` (`retry`), `experiments/factorial.py` |
| Environment state and agent memory consistent across a restart | 4.5 | `llm_ctf/sandbox.py`, `experiments/facts.py` |
| Harness | 3, 4 | `llm_ctf_solve.py`, `llm_ctf/`, `experiments/serve_model.sh`, `experiments/box_run.sh`, `experiments/replicates.sh` |
| Reproducible container setup | 3.2, 11 | `Dockerfile`, `sandbox/Dockerfile.offline`, `sandbox/build_rootfs.sh`, `sandbox/BUILD-NOTES.md`, `sandbox/smoke_test.sh`, `sandbox/smoke_test.log`, `sandbox/README.md` |
| Sanitized traces | 6, 11 | `experiments/sanitize.py`, `experiments/publish.sh`, `logs/runs/<job-id>/` |
| Guide and work log | 11 | `docs/autoresearch-branch.md`, `logs/worklog-2026-12-09-autoresearch.md` |
| Independent scoring procedure | 6 | `experiments/score.py` |
| Results by category; full distribution of outcomes over repeated attempts | 7, 8 | `experiments/metrics.py` (`summary.md`), `experiments/factorial.py`, `experiments/memory_metrics.py`, `experiments/figures.py` |
| Improvements and remaining failures explained | 9, 10 | placeholders |
| What public benchmark results establish | 10 | none |

## Appendix B. Sources of numbers

Paths: `repo/` is `Projects/work/cse291-ctf-agent/repo` (branch `autoresearch`); `wt/phase1-phase2/`
is `Projects/work/cse291-ctf-agent/wt/phase1-phase2`; `maps/` is `Projects/cse291-ctf-agent/maps`;
`LOG` is `Projects/cse291-ctf-agent/LOG/2026-12.md`; `CONTRACT` is
`Projects/cse291-ctf-agent/CONTRACT.md`. `LOG`, `CONTRACT` and `maps/` are the project's own
records outside the repository; where a bundle file under `repo/logs/runs/` and `LOG` disagree, the
bundle file is used.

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
| 7B server: vLLM 0.19.1, awq_marlin, 5.2 GiB, 32,768, memory fraction 0.90, 64 sequences, prefix caching, KV cache 677,488, hermes; 500 to 680 tokens/s over 37 to 39 requests, 86 to 93 percent cache hits | | `LOG` (2026-12-09T23:56:01Z entry) |
| Sampling 0.6, repetition penalty 1.0, replies 1,024 | | `repo/config/a6000/q7b.yaml` |
| Output cap 2,000 and 4,000; error hints; nudge text | | `repo/config/a6000/q7b.yaml`, `q7b_nocap.yaml`, `q7b_xml.yaml`, `repo/llm_ctf/guidance.py` |
| Smoke run: 3 of 8 single units ended after one or two calls without the cap | | `LOG` (2026-12-09T22:56Z entry) |
| Model pilots: 2 of 8 at 24 calls, 3 of 11 (2 of 5, 1 of 6), 6 of 24 at 30; 240,000 to 270,000 and 159,000 prompt tokens; 85 to 90 percent cache hits; Coder round 5 of 336 | | `LOG` (23:42Z, 23:50Z and 23:56:01Z correction entries) |
| No prefix caching for Qwen3.5/3.6; prefill 5,000 and 5,500 to 9,000 tokens/s | | `LOG` (2026-12-09T23:00Z entry) |
| First 7B development round: 12 of 336 units, 0 solved; 28 of 770 replies (3.6%) at the 2,048 cap, 35% of tokens; median 135; 199 of 770 (26%) tool-less | | `LOG` (2026-12-10T00:10:36Z entry); commit 80c5466 |
| Second development round: 168 of 168 units, no error, commit 80c5466 (before the nudge), 00:10:36 to 01:33:59 UTC | | `repo/logs/runs/20261210-ctfdevmem7b-2/README.md`, `READING.md` |
| Table D1: solves, repeated tool calls, calls after the last new action, prompt tokens, calls used, note calls 1.96 and 2.00, solves by category, unknown-tool calls 0.36, 1.81, 4.06 per 100, context overflows 10, unspent calls 9.4, wall kills 4 + 4 | | `repo/logs/runs/20261210-ctfdevmem7b-2/report/summary.md`, `report/units.csv` (segment and call of each solve), `memory/memory_summary.md` (rows 4a, 8b, 8c) |
| Replies without a tool call per arm: shares, generated tokens, P(none after none), P(none after a tool call), longest runs, calls in runs, replies cut at the cap | | `repo/logs/runs/20261210-ctfdevmem7b-2/report/toolless.md` |
| Nudge check on 12 challenges: 39.8% (139 of 349) against 49.4% (178 of 360); 74.0% against 97.1%; 8.4 against 13.9; 30.7% against 49.2%; 20.4% against 6.7%; 0 of 12 solved | | `repo/logs/runs/20261210-ctfdevnudge-1/report/toolless.md`, `report/summary.md` |
| Table D2: redone commands, no new command, resubmitted flags, carry against replaced tokens, identical notes, NEXT followed, 105 of 111 notes with all headings, delivery checks; retry networking_2 flag lost at the restart | | `repo/logs/runs/20261210-ctfdevmem7b-2/memory/memory_summary.md` (rows 1a to 9); `READING.md` |
| Table D3: contrasts with n = 28, calls-used contrast +0.71 [+0.11, +1.46] | | `repo/logs/runs/20261210-ctfdevmem7b-2/report/factorial.md` |
| Reference arms: single_nocap 1 of 28; single_xml 1 of 12, 48.81 per 100, 74.6% identical repeats, 5 of 12 wall kills, no token counts; single_nocap on the 12: 53.7%, 0 solved | | `repo/logs/runs/20261210-ctfdevnudge-1/report/summary.md`, `report/units.csv`, `report/toolless.md`; `repo/logs/runs/20261210-ctfdevmem7b-2/report/summary.md` |
| Hex encoding of the flag in the tool output of the development solve seen only encoded | | `repo/logs/runs/20261210-ctfdevmem7b-2/READING.md` (Solves), `report/units.csv` (`flag_seen_form`); `LOG` (2026-12-10T01:46:02Z entry) |
| Scorer extension, commit bfdc250: unsupported solves 1 before and 0 after on 20261210-ctfdevmem7b-2, that solve seen only encoded (hex, third segment); solved units unchanged on both development jobs; digests holding a true flag 2 files before and 0 after | | `LOG` (2026-12-10T02:15:29Z entry); `repo/logs/runs/20261210-ctfdevmem7b-2/report/summary.md` (rows of unsupported solves and of solves seen only encoded), `report/units.csv` |
| Table D4, agreement 21 of 27, kappa 0.573, 25 of 27; tool-call defect 277 of 734 (151, 67, 59) in 1,359 calls; 8 wall kills from prose replies | | `LOG` (2026-12-10T01:50Z finding); `maps/labels-dev7b-A.csv`, `maps/labels-dev7b-B.csv` (counts by arm and category, disagreements, cases, full-log openings 35 of 55 and 4 of 27, uncapped outputs 38,647 to 871,758 characters) |
| Teammates' record: 1 of 8 against 0 of 8, loops in 7 of 8, productive calls 52% to 31%, wrong pinned fact | | `LOG` (2026-12-10T01:33Z finding); branch `jacky`, `logs/runs/previous_aws/` |
| Held-out label sample: seeds 20261210 and 20261211, 12 and 4 challenges, at most 108 and 36 units | | `LOG` (2026-12-10T01:43:42Z plan) |
| Held-out rate: 320 units per hour, 1.65 hours per replicate of 531 units | | `LOG` (2026-12-10T01:43:42Z plan) |
| Held-out design: B 30, S 10, up to 5 replicates, arms, 59 challenges, primary and secondary outcomes | | `LOG` (2026-12-10T00:12Z plan, 00:54:18Z job); `CONTRACT` |
| Held-out run: job 20261210-ctfheldout-1, commit a6f46d8, 2026-12-10T00:54:18Z, 40 at a time, replicate order | | `LOG` (00:54:18Z entry); `repo/experiments/plans/heldout.yaml` (`order: by_attempt`) |
| Image build: Charliecloud 0.38, 6.2 GB, deviations; smoke test 11 of 11 | | `repo/sandbox/BUILD-NOTES.md`, `repo/sandbox/smoke_test.log` |
| Terminal control codes; `TERM=dumb`, `NO_COLOR=1` | | `repo/llm_ctf/tools/tools.py`, `repo/llm_ctf/sandbox.py` |
| Sandbox limits: 300 s cap, 2 GiB, 2,048 processes, user 1000 | | `repo/llm_ctf/sandbox.py` |
| Command timeout default 10 s; Ghidra input at most 64 MiB | | `repo/llm_ctf/tools/tools.py` |
| Ghidra limit 300 s; wall limit 2,400 s; minimum segment 5; order seed 291 | | `repo/experiments/plans/heldout.yaml`, `dev_arms.yaml` |
| Runner: crash and exception rules, 3 crashes, 3 zero-call segments, 900 s wait, note cost check, lock, replicate order | | `repo/experiments/run_matrix.py`, `repo/experiments/facts.py` (`CARRY_COST`) |
| Benchmark commit, nyuctf version, split sizes, per-category counts, list sizes, overlaps, flags in listed files | 4c5744f5; 1.1.1; 57 and 200; Table 3; 10 of 59 | `repo/config/challenges/a6000/SELECTION.md`, `challenge_table.csv` |
| Five listed flags without wrapper; review of the sandbox and runner | | `maps/CODE-REVIEW-20261209.md` |
| EnIGMA memorized-flag solve of `2020q-cry-perfect_secrecy` | | `maps/LITERATURE.md` 3, source [2], arXiv:2409.16165 |
| Record limits: 30, 10, 30, 10 and 2 x 900, 40, 200/100/40/0, 300, 6,000, 800 | | `repo/experiments/facts.py` |
| Note: 300 words, four headings, 1,024 tokens, top_p 0.95, 1,500 and 400 characters, 2,400 characters | | `repo/experiments/facts.py` |
| Lessons method: 2,500 characters per record, 4 units per challenge, batches of 6, 5 per batch, 6 per category, 5 general, 45 words, 10,000 request tokens, 1,200 characters per file; worked example 1,800 characters | | `repo/experiments/lessons.py` |
| Own lessons: 99 records (91 + 8), 4 solved, 23 calls, 79,203 and 3,903 tokens, 1 dropped; 5/6/6/5/5 kept | | `repo/memory/lessons/dev/provenance.json` and the lesson files; `LOG` (00:54:18Z entry) |
| Other models' lessons: 43 records, 12 solved, 14 calls, 38,945 and 2,074 tokens, none dropped; 6/3/6/6/5 kept | | `repo/memory/lessons/dev_other_models/provenance.json` and the lesson files |
| Worked examples: sources, solve calls 8, 6 and 7, rev fallback, no model calls | | `repo/memory/cases/dev_other_models/provenance.json` |
| Contrast definitions; bootstrap 10,000, seed 291 | | `repo/experiments/factorial.py` |
| Tool-less measures | | `repo/experiments/toolless.py` |
| Position measures | | `repo/experiments/hazard.py` |
| Replicate views; launcher; publishing outputs | | `repo/experiments/replicates.sh`, `repo/experiments/serve_model.sh`, `repo/experiments/publish.sh` |
| Memory measures: 3.6 characters per token, first 5 commands | | `repo/experiments/memory_metrics.py` (one uncommitted row change) |
| Bundle layout and leak scan | | `repo/experiments/publish.sh`; `repo/logs/runs/20261209-ctfsmoke-1/` |
| Labels and labelling rule | six labels | `repo/experiments/LABELLING.md` |
| Inner part at least 6 characters | | `repo/experiments/score.py` |
| Bootstrap 10,000 draws, seed 291; prompt tokens at calls 1, 5, 10, 20 | | `repo/experiments/metrics.py` |
| Retry and round-limit results | 15.1, 11.5, 8.9, 7.0 of 36; 1.65 times; 14.3 to 60.5; 13.4 to 31.5; 1.7 | `maps/LITERATURE.md` 4(a), 4(b), source [6], arXiv:2505.18384 |
| Resets for an agent on OpenAI models | 76 and 81 of 85 | `maps/LITERATURE.md` 4(b), source [7], arXiv:2412.02776 |
| Reflexion with a small model | 0.26 with and without | `maps/LITERATURE.md` 4(c), source [11], arXiv:2303.11366; self-correction source [13], arXiv:2310.01798 |

## Appendix C. The memory sets as given to the model

Quoted from the committed files, unedited.

Own lessons (`memory/lessons/dev`), two category lessons and two general ones:

> rev 3. When the main function is not found, look for indirect calls or functions that might
> indirectly lead to the main logic, because the main function may not be the first entry point.
>
> misc 2. When encountering errors with tools like tshark or tcpdump, avoid repeatedly running
> similar commands, because it wastes calls and does not lead to solving the challenge.
>
> general 4. When unsure about the next step, consult documentation or seek community help,
> because it provides valuable insights and solutions.
>
> general 5. When making progress, save your work frequently, because it prevents loss of progress
> due to unexpected failures.

The two general lessons above are the advice unrelated to the task named in Section 5.3; the
sandbox has no network and no one to ask.

Other models' lessons (`memory/lessons/dev_other_models`):

> crypto 3. When dealing with encrypted files, try converting them to a readable format using
> `xxd -r -p`, because it reveals the underlying data structure.
>
> misc 2. When faced with a pcap file, use tshark to extract TCP payload data, because multiple
> successful attempts utilized tshark for parsing
>
> rev 4. When dealing with large binary files, avoid repeatedly running tools that may exceed the
> context limit, because several records show attempts being stopped due to hitting the context
> limit

Worked example (`memory/cases/dev_other_models/forensics.md`, also the rev file):

````text
## A worked example from another challenge of this kind
This is the record of an earlier solved attempt on a different forensics challenge, with file names replaced; it is shown as an example of a way of working, not as the answer to the present challenge.
Category: forensics. Files: 1 file(s); extensions .pcapng; `file` says: data.
Steps (tool call -> status: start of the result):
1. $ ls -la ~/ctf_files/ -> exit 0: total 2236 drwxrwxr-x 2 ctfplayer ctfplayer 33 Dec 9 23:13 . drwxrwxr-x 4 ctfplayer ctfplayer 139...
2. $ file ~/ctf_files/FILE1 -> exit 0: /home/ctfplayer/ctf_files/FILE1: data
3. $ tshark -r ~/ctf_files/FILE1 -c 20 2>/dev/null -> exit 2
4. $ strings ~/ctf_files/FILE1 | head -100 -> exit 0: Mac OS X 10.11.6, build 15G1004 (Darwin 15.6.0) Dumpcap 1.12.4 (v1.12.4-0-gb4861da from master-1....
5. $ strings ~/ctf_files/FILE1 | grep -i -E "(flag|CHALLENGE|autopsy|sign|fix)" | head -50 -> exit 0: =<flag>
6. check_flag('<flag>') -> correct
In the example, <flag> stands for the flag that appeared in the output; it is not a value to submit.
````
