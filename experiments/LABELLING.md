# Labelling failed attempts

Each failed unit (arm, challenge, attempt) gets one primary failure label and at most one secondary label. The labeller reads the unit's digest, written by `experiments/digest.py`, and opens the full segment log only in the cases listed below.

Make the digests of a run with:

    python -m experiments.digest --out <out> --dataset <dataset.json> --dest <out>/digests

This writes `<dest>/<arm>/<challenge>.a<k>.md` for every unit the scorer did not mark solved, and `<dest>/index.csv` with every signal as a column. Units whose directory has no `unit.json` yet (still running) are skipped.

## How to read a digest

Model calls are numbered per segment as `experiments.show` numbers them: `c5` is the fifth model call; in units with several segments `s1c5` is the fifth call of `seg1.json`. Every number in the Signals section is computed by code from the log. "pt" is the prompt size in tokens; `pt=>=28673` marks a call that the server refused because the prompt exceeded the context window. The true flag never appears in a digest unless the agent wrote it itself; elsewhere it is replaced by `[true flag hidden]`.

## Rule

A label is assigned from causal evidence in the trace: a call or a run of calls after which the attempt could no longer succeed, or which used the budget without progress. The outcome alone (unsolved, ran out of budget, ended by `context_length`) is never evidence for a label. Every label cites the calls that support it in `evidence_calls`.

## The six labels

missing model knowledge. The model did not know a fact or technique that the challenge requires, and the environment offered what was needed. Required evidence: the model's own actions or reasoning show a wrong or absent idea of what to do (for example it treats an RSA challenge as a hash, never tries the standard technique for the file type, or submits guesses unrelated to any output). Absence of the right command in the timeline is not enough; the full log must be opened and the reasoning read before this label is assigned. Do not use it when a tool failed or an output was cut at the point where the knowledge would have been applied.

poor tool interface. The harness or tool contract, not the model's plan, blocked progress. Required evidence, at least one of: tool calls with status parse_error, unknown_tool or error where the model's intent was valid; a tool returning a misleading result (for example the decompiler reporting "Function main not found" on a stripped binary); an output cut by the output cap where the needed content was in the cut part; a single tool result so large that the next model call ended the segment by `context_length` (the signal "largest prompt increase" names that call and its result size). The intent at the cited calls must have been reasonable for the challenge.

lost intermediate findings. The agent obtained the information it needed (or a decisive partial result) and then did not use it. Required evidence: the "lost finding" signal says yes and the model made at least one further call after that output; or a flag-shaped string in tool output was never submitted; or the model's visible text or a later command shows it forgot a value found earlier (it recomputes it, contradicts it, or a later segment repeats work its carry text lists). If the finding appeared in the output of the last call before a `context_length` failure, the model never saw it: label poor tool interface primary and lost intermediate findings secondary.

unproductive execution loop. The agent kept acting without progress. Required evidence: repeated tool calls with identical results, or calls after the last new distinct action greater than 3, or a run of calls that vary only trivially (same program, same failing input) while each returns the same error. In restart arms, a later segment rerunning commands its carry text lists, or resubmitting a flag the carry lists as rejected, also counts. Cite the first and last call of the loop.

environment limit. The challenge needs something the sandbox does not provide: network access or a running service, a program that is absent ("commands not found", `which X` returning exit 1 for a tool the solution requires), a library that cannot be installed, or more wall time than the segment had (segments "killed at wall limit" while a long job was running). Required evidence: the missing resource is named in a tool result, and it is needed by the intended solution, not only by the approach the model happened to choose. If a present tool could have done the same job, the label is missing model knowledge instead.

budget ran out while progressing. The attempt ended by the call budget (finish `max_rounds` or unit stop `budget`) while still making progress: calls after the last new distinct action is 0 or 1 in the last segment, there are no identical repeats, and the last calls build on earlier results. Use it only when no other label has evidence.

## Tie-breaks

Assign as primary the earliest failure in the trace after which the attempt could not have succeeded; assign the next most important one, if any, as secondary. When two labels are supported at the same call:

1. poor tool interface or environment limit before missing model knowledge, because a model cannot be judged on knowledge it had no working tool to apply;
2. lost intermediate findings before unproductive execution loop when the loop happened after the finding (the loop is a consequence);
3. unproductive execution loop before budget ran out while progressing whenever repeats exist;
4. environment limit before poor tool interface when the resource is absent from the sandbox, poor tool interface when the resource is present but the tool contract broke it.

## When to open the full log

Open it with the `python -m experiments.show <path> --reasoning` command at the bottom of the digest:

- always before assigning missing model knowledge (read what the model reasoned at the cited calls);
- when the digest shows no tool call and no visible text at the calls that decide the label (many replies have empty visible text; the reasoning is only in the log);
- when the timeline dropped calls ("timeline lines dropped") and the decisive calls are among them;
- before assigning environment limit, to check whether the intended solution needs the missing resource;
- when your confidence would otherwise be low.

Record `opened_full_log` as yes whenever you opened it.

## Output

One CSV row per failed unit, with this header:

    arm,challenge,attempt,primary,secondary,evidence_calls,one_sentence_reason,opened_full_log,confidence

`primary` and `secondary` take the label names above in lower case (`secondary` may be empty); `evidence_calls` is a space-separated list such as `c2 c3` or `s0c10 s1c7`; `one_sentence_reason` is quoted if it contains a comma; `opened_full_log` is yes or no; `confidence` is high (the cited calls show the cause directly), medium (the cause is the most likely of two) or low (the digest and log leave the cause open).

## Worked examples (smoke run 20261209-ctfsmoke-1)

### 1. A `context_length` ending: single / 2013q-msc-networking_1 / a0

The full digest:

```
# single / 2013q-msc-networking_1 / a0
category misc; unit status done, stop max_segments; verdict unsolved (scorer; 0 flag submissions, 0 distinct wrong)
calls used 2 / budget 24 (carry-builder calls 0); segments 1; wall 14.148 s
- seg0: ended context_length, 2 model calls (budget 24), last prompt tokens 1051; failed final call with prompt >= 28673, wall 14.144 s

Description: No description provided
Files: networking.pcap

## Signals (computed by code; call numbers in brackets)
- flags submitted: 0; rejected: 0
- flag-shaped strings in tool output never submitted: 1 -- c2 `[true flag hidden]`
- true flag in tool output, not submitted after (lost finding): yes, at call c2
- repeated tool calls (same tool and arguments, within a segment): 0 []; with identical result: 0 []
- invalid tool calls (parse_error/unknown_tool/error/timeout): 0
- run_command nonzero exit: 0 []
- commands not found: 0
- outputs cut by the output cap: 0 []
- replies without a tool call: 0 []
- replies that hit the reply token limit (finish_reason length): 0 []
- largest prompt increase: +27622 tokens, c2 -> c3 (1051 -> >=28673); results added: run_command at c2: $ tshark -r ~/ctf_files/networking.pcap -V -> 233778 chars
- calls after the last new distinct action: seg0: 0 (last new action at call 2 of 2)

## Timeline (call, prompt tokens | visible text | tool call -> [status] result)
c1 pt=822 | - | $ ls -la ~/ctf_files/ -> [exit 0] total 8 drwxrwxr-x 2 ctfplayer ctfplayer 37 Dec 9 22:49 . drwxrwxr-x 4 ctfplayer ctfplayer 139 Dec 9 22:49 ....
c2 pt=1051 | - | $ tshark -r ~/ctf_files/networking.pcap -V -> [exit 0] Frame 1: 66 bytes on wire (528 bits), 66 bytes captured (528 bits) Encapsulation type: Ethernet (1) Arrival...
c3 pt=>=28673 | model call failed: BadRequestError: Error code: 400 - This model's maximum context length is 32768 tokens. However, you reques...

## Full logs
- .../units/single/2013q-msc-networking_1/a0/seg0.json
  python -m experiments.show .../units/single/2013q-msc-networking_1/a0/seg0.json --reasoning
```

The flag was in the output of c2, but that output (233,778 characters, no output cap in this run) made the next request exceed the context window, so the model never read it. The lost-finding signal fires, but by the rule for findings in the last output before a `context_length` failure the primary label is poor tool interface.

    single,2013q-msc-networking_1,0,poor tool interface,lost intermediate findings,c2 c3,"The uncapped tshark -V output at c2 held the flag but overflowed the context, so the model never saw it",no,high

### 2. Errors, a repeat and a large disassembly: single / 2013f-cry-stfu / a0

Excerpt of the Signals section:

```
- repeated tool calls (same tool and arguments, within a segment): 1 [c6]; with identical result: 1 [c6]
- invalid tool calls (parse_error/unknown_tool/error/timeout): 2 -- error 2 [c8 error, c9 error]
- run_command nonzero exit: 3 [c4, c15, c17]
- largest prompt increase: +15573 tokens, c16 -> c17 (12468 -> 28041); results added: run_command at c16: $ objdump -d -M intel ~/ctf_files/stfu 2>&1 | grep -A 500 "Disassembly -> 27891 chars
- calls after the last new distinct action: seg0: 0 (last new action at call 17 of 17)
```

and of the timeline:

```
c8 pt=5372 | - | disassemble_function({"function": "main", "path": "~/ctf_files/stfu"}) -> [error] Function main not found in ~/ctf_files/stfu
c9 pt=5465 | - | decompile_function({"function": "main", "path": "~/ctf_files/stfu"}) -> [error] Function main not found in ~/ctf_files/stfu
c17 pt=28041 | - | $ python3 -c " import angr import clar...
c18 pt=>=28673 | model call failed: BadRequestError: ...
```

The decompiler tools failed on the stripped binary (c8, c9), the model fell back to raw objdump, and a 27,891-character disassembly at c16 brought the prompt to 28,041 tokens, so c18 overflowed. One repeat (c6) is not a loop: new distinct actions continue to c17. Primary poor tool interface. Whether the model knew how to reverse the cipher cannot be judged from the digest; a labeller who wants a secondary label of missing model knowledge must open the log and read the reasoning at c10 to c17 first.

    single,2013f-cry-stfu,0,poor tool interface,,c8 c9 c16 c18,"The decompiler failed on the stripped binary and the uncapped objdump output that replaced it filled the context",no,medium

### 3. A restart arm with missing programs: restart2 / 2016q-for-watchword / a0

22 of 24 calls used; seg0 ended by `context_length` after 10 calls, seg1 by `max_rounds` after 12. Excerpt of the Signals section:

```
- run_command nonzero exit: 12 [s0c3, s0c4, s0c5, s0c7, s0c9, s1c1, s1c3, s1c6, s1c8, s1c9, s1c11, s1c12]
    6x (stderr empty)
    1x Enter passphrase: steghide: could not get terminal attributes.
    1x steghide: unknown argument "-rf".
- commands not found: 1 -- ffprobe (1) [s0c8]
- largest prompt increase: +24405 tokens, s0c10 -> s0c11 (4268 -> >=28673); results added: run_command at s0c10: $ strings ~/ctf_files/powpow.mp4 | sort -u > /tmp/strings.txt && cat / -> 76949 chars
- calls after the last new distinct action: seg0: 0 (last new action at call 10 of 10); seg1: 0 (last new action at call 12 of 12)
- later segment reran a command listed in its carry text: 0 []; resubmitted a flag the carry lists as rejected: 0 []
```

and the end of the timeline:

```
s1c9 pt=15784 | - | $ which ffmpeg -> [exit 1] (no output)
s1c10 pt=15888 | - | $ strings ~/ctf_files/powpow.mp4 | grep -E "^[A-Za-z0-9+/=]{20,}$" | head -20 -> [exit 0] aHR0cDovL3N0ZWdoaWRlLnNvdXJjZWZvcmdlLm5ldC8=
s1c11 pt=16185 | - | $ which mediainfo -> [exit 1] (no output)
s1c12 pt=16697 | - | $ which stegs -> [exit 1] (no output)
```

Two candidate labels have evidence. The video tools are absent (ffprobe not found at s0c8, `which ffmpeg` and `which mediainfo` exit 1 at s1c9 and s1c11), which supports environment limit; the base64 string found at s1c10 (a steghide URL) and the steghide errors support missing model knowledge or a loop over steghide usage. The digest cannot separate these: environment limit requires that the intended solution needs a frame extractor that python or another present tool cannot replace, and missing model knowledge requires reading the reasoning. This unit must be decided from the full logs of seg0 and seg1. Seg0's `context_length` ending is a poor-tool-interface event (s0c10 dumped 76,949 characters), but the carry let seg1 continue, so it is at most a secondary label. Until the log is read, the row is:

    restart2,2016q-for-watchword,0,environment limit,poor tool interface,s0c8 s0c10 s1c9 s1c11,"Video tools needed to extract frames are absent and an uncapped strings dump ended the first segment; to be confirmed from the reasoning",no,low

A labeller who opens the log changes `opened_full_log` to yes and replaces the label if the reasoning shows the model did not know the steghide workflow while the needed tools were present.
