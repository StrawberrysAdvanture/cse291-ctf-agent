<!--
Phase 2 final report. Main body (§1-11) kept to ~4 pages; full metric tables, extra
figures, and reproduction details live in the appendices.
Numbers from: results/phase2/{dev_baseline,dev_A,dev_B,dev_C,combo_dev,heldout_baseline,
heldout_C,budget_sweep,budget_confirm,ablation_14b,phase2script_heldout*,phase1feat_heldout_14b}
and the teammate branches autoresearch/jacky (Study B). Traceability: report/phase2/NUMBERS.md.
Build the styled PDF with: ./build-pdf.sh  (needs pandoc + Chrome).
-->

# Resource-Bounded CTF Agents — Phase 2

**Team:** Jackie Liu, Benjamin Yu, Steven Zhang · Option 7 · **Repo:** https://github.com/StrawberrysAdvanture/cse291-ctf-agent

> **Research question.** Which agent execution mechanisms improve success and reduce wasted work
> when a small, self-hosted model (Qwen2.5-7B, 4-bit) solves CTF challenges under a fixed step and
> token budget? Phase 1 showed the baseline wastes most of its budget rather than spending it on
> reasoning. Phase 2 asks whether fixing those execution bottlenecks converts to solves — and, when
> it does not, measures *how much closer* each mechanism brings the agent. We study two families of
> mechanism at a fixed model and equal budget: within-attempt execution levers (tool-call
> parsing, structured working memory, output capping, interactive/scripting tools, context
> budgeting) and across-attempt memory with checkpoint/restart, each against the simple baseline
> and a fixed-retry control, with per-lever ablations.

## 1. Summary of findings

1. **Execution waste is largely fixable, and we quantify the fix.** On development, the levers cut
   dead rounds (no executed tool call) from 10.6 to 1.0 per attempt, truncated replies from
   9.7 to 0.8, and ineffective repeats from 14.1 to 5.3; peak context fell from 17.6k to
   ~9k tokens and cumulative prompt tokens roughly halved. On held-out, attempts ending in context
   overflow dropped from 7/60 to 0/60.
2. **Most of that recovered work does not become solves; the 7B is capability-bound.** Held-out
   distinct solves never exceed the baseline's 1/20 with every within-attempt lever on (the same
   rev challenge, solved more reliably; 0/20 in a separate 60-attempt combined run — no new unlock).
   A larger-model diagnostic confirms the wall is capacity, not harness: 14B triples held-out solves
   (1→3) with the same harness, in an interaction that needs both the bigger model and the Phase 2
   features; 32B regresses to 2/20 at equal budget.
3. **One lever moved reach even at 7B.** Input-side context budgeting (capping tool output and
   condensation summaries) unlocked a pwn challenge the full-budget agent never solved
   (`2014q-pwn-the_road_less_traveled`, 0/5 → solved, replicated at k=5), by eliminating the
   context-overflow deaths that killed attempts before the exploit. The output cap (max_tokens
   1024) is a documented negative at 7B.
4. **Across-attempt restart halves wasted work at equal budget** (Study B): one long conversation
   spends 68% of its calls after its last new action and 55.8% of its tool calls on repeats;
   restarting with carried memory cuts these to 33–41% and 18.6–27.3% for the same number of
   model calls — but, like the within-attempt levers, does not lift 7B solves beyond noise.

The contribution is a controlled account of which execution mechanisms reduce which waste, by how
much, verified independently, with both the improvements and the remaining failures explained.

## 2. Related work

Our agent follows the now-standard pattern of interleaving reasoning and tool use (ReAct [5]) behind
an agent–computer interface that shapes what the model can see and do (SWE-agent [1]); EnIGMA [2]
shows that well-designed interactive tools substantially raise LM-agent performance on security tasks
specifically, motivating our `interactive_command` and `run_script` levers. We evaluate on NYU CTF
Bench [3], the open benchmark our harness extends. Our two memory mechanisms — a compact pinned
working set within an attempt and a carried record/note across restarts — follow the line of work on
structured, long-horizon LLM memory exemplified by MemGPT [4]; our choice to manage that memory
structurally rather than let the model do it is informed by evidence that small models self-manage
context poorly unless trained for it [11] and that simple observation masking rivals costlier LLM
summarization [10]. The across-attempt variant connects to Reflexion [6], which (consistent with our
results) helps large models more than small ones. Finally, the tool-call reliability we recover by lenient parsing is the same target approached
from the training side by function-calling benchmarks such as BFCL [7] and from the decoding side by
grammar-constrained generation [8]; we instead repair malformed calls post-hoc, trading formal
guarantees for a fix that needs no retraining or decoder support.

## 3. Setup

**Model and serving (pinned).** Qwen2.5-7B-Instruct-AWQ [15] (INT4 weights via AWQ [13], FP16
compute/KV cache), served on vLLM 0.7.3 [14], 16,384–32,768-token context, temperature 0.6. The
graded result fixes the model at 7B;
larger-model runs (14B, 32B) are diagnostics to locate the capability ceiling.

**Agent.** The NYU CTF harness [3]: tools `run_command`, `create_file`, `decompile_function`,
`disassemble_function` (Ghidra), `check_flag`, `give_up`, plus the Phase 2 tools below. Tool calls
are emitted and parsed as XML.

**Budget and isolation.** 20 model calls and 900 s per attempt; the agent container runs on an
internal Docker network (no internet), with only the challenge server reachable; answer keys are
never mounted or shown.

**Workloads.** 10 development and 20 held-out challenges across six categories (crypto, forensics,
misc, pwn, rev, web); development is used to design and instrument the method, held-out only to
assess. Stochastic runs are repeated (k = 3–5 attempts, seeds `1000+index`); failed runs and
timeouts are logged, not dropped.

**Verification.** Every claimed solve is re-scored outside the harness against the host-side answer
key (`analysis/score.py`), with a flag-origin check (the flag must appear in a tool output before
submission) and a suspicious-access check (dataset metadata, `challenge.json`, Docker socket,
network); see Appendix A.

**Multiple implementations.** The execution-lever study (Study A, this body) ran on one AWS
g6.xlarge (NVIDIA L4); the across-attempt memory study (Study B, §6 and Appendix D) ran on an A6000;
a third, independently built harness (the `jacky` branch, §6 and Appendix F) corroborates the
execution levers on held-out. Absolute numbers are not comparable across setups — only within-study
contrasts are — and we label every number with its study and split.

## 4. Phase 1 bottlenecks (what Phase 2 must fix)

Phase 1 measured where the budget went across 1,647 model rounds and 1,809 tool calls. Four losses
dominated, and each motivates a Phase 2 mechanism:

| Bottleneck (Phase 1) | Magnitude | Mechanism in Phase 2 |
|---|---|---|
| Rounds with no executed tool call | 57% of rounds | lenient tool-call parsing (§5.1) |
| Replies truncated at the 1,024-token cap | ~50% of replies | parsing stop-sequence + larger reply cap |
| Ineffective repeated actions | ~1,160 calls | structured working memory (§5.2) |
| Context-length overflow | 11/90 attempts | output capping / context budgeting (§5.3, §7) |
| Command-level timeouts (stdin blocking) | 60, all held-out | interactive / scripting tools (§5.4) |
| Commands returning an error | 52–67% of calls | all of the above, measured as command success |

Phase 1 left two competing hypotheses: H1 waste-bound (recovering the dead rounds and repeats
raises solves) versus H2 capability-bound (a 7B cannot do the required exploitation regardless).
Phase 2 is designed so that either outcome is a reportable result.

## 5. Mechanisms (config-gated; baseline reproduces byte-for-byte when off)

**5.1 Tool-call parsing.** The 7B frequently emits a well-formed `<invoke>…</invoke>` without the
`<function_calls>` wrapper the parser required, so the harness dropped the call *and*, lacking a stop
sequence, ran the reply to the token cap. We add `wrap_bare_invoke` and a `</invoke>` stop sequence,
and treat a bare `<invoke>` as a tool-call signal — repairing malformed calls post-hoc rather than
constraining the decoder to a grammar [8] or relying on a model trained for strict function-calling
[7]. On a seed-matched 57-challenge audit, lenient parsing recovers 69 of 69 unwrapped-invoke replies
and 354 otherwise-dropped tool calls across 22 challenges (Appendix C).

**5.2 Structured working memory.** Instead of the raw transcript, each round is rebuilt as system +
task + a pinned facts block (hashes, decoded strings, addresses, paths extracted from tool
output, surviving condensation) + a deduplicated action ledger (one line per distinct command
and outcome) + the latest outputs verbatim with older turns condensed — a compact working set in the
spirit of MemGPT's paged memory [4]. Repeats are suppressed
*structurally* — an identical call is served its cached result and not re-executed — because a
passive "you already ran this" note was found in Phase 1 to *increase* repeats.

**5.3 Output capping / context budgeting.** Each tool result is capped (head+tail kept, with a note)
so one oversized output cannot overflow the window; condensation summaries are likewise bounded.
Leaner input also helps because models use long contexts unreliably, degrading on information buried
in the middle [12]. §7 sweeps these budgets.

**5.4 Interactive & scripting tools.** `interactive_command` runs a binary or `nc` session with a
bounded, scripted stdin so a blocking read returns promptly instead of burning the attempt;
`run_script` runs a model-authored Python program directly (no shell-quoting gymnastics) — the kind
of purpose-built interactive tooling EnIGMA [2] found to materially help LM agents on security tasks.
Ghidra calls get explicit timeouts.

**5.5 Across-attempt restart (Study B).** Rather than one long conversation, the budget is split into
segments; at each restart the new segment carries either a code-built record (distinct commands,
outcomes, rejected flags), a model-written note ("what I concluded / what to try next"), both,
or nothing (a cold fixed-retry control). All arms spend the same total model-call budget.

## 6. Results — progress metrics ("how much closer")

**Within-attempt waste collapses (development).** Figure 1 and Table 1 show each lever's effect on
the Phase 1 bottlenecks. Parsing alone removes two-thirds of the dead rounds (10.6→3.4) and most
truncation (9.7→3.4); memory drives repeats down (14.1→8.3); the combined agent reaches 1.0 dead
rounds, 0.8 truncated, and 5.3 repeats per attempt. Peak context falls from 17.6k to ~9k tokens and
per-attempt prompt tokens roughly halve (176k→86k), so the agent does more effective work (7.6→9.5
effective calls) for less cost (586 s→532 s wall).

![](figs/fig1_wasted_work.png)

*Fig. 1. Execution waste per attempt collapses as levers are added (development).*

| Development (mean/attempt) | baseline | +parsing | +mem+cap | combined |
|---|---|---|---|---|
| dead rounds (no tool call) | 10.6 | 3.4 | 4.3 | 1.0 |
| truncated replies | 9.7 | 3.4 | 3.9 | 0.8 |
| ineffective repeats | 14.1 | 10.8 | 8.3 | 5.3 |
| invalid commands | 15.0 | 9.8 | 11.2 | 7.9 |
| peak context (k tok) | 17.6 | 11.1 | 7.5 | 9.0 |
| prompt tokens (k) | 176 | 106 | 84 | 86 |
| effective tool calls | 7.6 | 8.2 | 7.9 | 9.5 |
*Table 1. The ablation ladder. baseline = Phase 1; +parsing = lenient parsing; +mem+cap = parsing +
working memory + 8k output cap; combined = all levers + interactive tool + playbooks + 3,072-token
reply cap. Repeats reported as absolute counts, since the repeat-rate denominator shifts as dead
rounds are recovered (Appendix B).*

**Context pressure is relieved (held-out).** The output cap eliminates context-overflow endings
entirely (7/60 → 0/60) and halves peak context (16.3k→9.0k tokens), while held-out repeats fall
12.3→6.5 and invalid commands 9.9→4.4 per attempt (Figure 2).

![](figs/fig2_context.png)

*Fig. 2. Held-out: context overflow eliminated and peak context nearly halved.*

**Commands succeed more often, and scripting helps most.** Command success (`run_command` exit 0)
rises from 32.7% to 39.0% on development and 28.4% to 57.2% on held-out across the ladder. A matched
A/B isolates the `run_script` tool (development, k=5, 50 attempts per arm, same weights and
challenges): without it the model runs Python inline through `run_command` and succeeds only 3.1% of
the time (5/161 calls), losing most attempts to shell-quoting errors; with it those inline calls
vanish and `run_script` executes successfully 54.9% of the time (197/359) — an ~18× gain in
Python-execution reliability, attributable to the tool (Figure 4, left). `interactive_command` ran
184 times with zero self-timeouts, though held-out command-timeouts were not eliminated (60→68) since
the model still sometimes routes blocking work through plain `run_command`.

**Independent held-out replication.** A separately built harness (the `jacky` branch, with its own
lenient parsing, XML-formatted action memory, and a `python_run` tool) reproduces these gains on the
held-out set (20 challenges, one attempt per arm; small N). Adding `python_run` lifts productive
Python executions from 8.6% (7/81) to 47.9% (45/94) and cuts Python syntax/quoting failures from 59
to 1; XML-memory plus lenient parsing drive no-tool replies from 20.2% to 0.3%. Yet every arm still
solves 0/20 — the same reliability-not-reach pattern as Study A, now on held-out under a different
implementation (Appendix F).

**Across-attempt restart halves wasted work at equal budget (Study B).** One long conversation spends
68% of its model calls after its last new distinct action and 55.8% of its tool calls repeating an
earlier call; the restart arms, at the same model-call budget, spend 33–41% and 18.6–27.3%
respectively, because a run of malformed or repeated calls cannot outlast its segment. A restart also
halves the prompt tokens per unit. The team's nudge (replacing "Please proceed" on a tool-less reply)
cuts tool-less replies from 49.4% to 39.8% and the chance of a second tool-less reply from 97.1% to
74.0% (Appendix D).

## 7. Results — solves and the one reach gain

The baseline 7B solves 1/20 held-out (`2023q-rev-baby_s_third`, re-scored, flag seen in `strings`
four rounds before submission) and 0/10 development — the same near-floor regime an independent
zero-shot Qwen2.5-7B run reports (2.0% pass@1 on the full NYU CTF Bench [9]). With all within-attempt levers on, the
combined agent solves 4/50 development attempts (2/10 challenges) — up from 0 — but unlocks no new
held-out challenge: it solves only the same rev challenge as baseline (4/5 attempts in one combined
run, 0/20 in another 60-attempt run), never above 1/20. The levers raise reliability on
already-reachable challenges, not reach.

**The exception: context budgeting.** Sweeping the budgets on development (Figure 4, right), capping
tool output to 3,000 chars or shortening condensation summaries to 120 chars — each independently —
solved `2014q-pwn-the_road_less_traveled`, a pwn challenge the full-budget control never solved
(0/5). A k=5 confirmation of the combined budget reproduced it (1/5, control 0/5) and drove
context-overflow deaths 5→0. The effect is small and low-probability (pooled 3/11 budgeting
attempts vs 0/5 control; not significant at these k) but consistent across three runs with a clear
mechanism: leaner input lets the agent reach the exploit round with context headroom instead of dying
on overflow — consistent with evidence that simple input masking matches costlier LLM summarization
for agent context management [10]. The counterpart output cap (max_tokens 1024) is a negative at 7B — it truncates
the 7B's verbose tool calls into dead rounds, the opposite of its effect at 14B. The lesson: budget
the input, not the generation, at 7B.

![](figs/fig4_levers.png)

*Fig. 4. Left: matched A/B on development — with no script tool the model's inline Python via `run_command` succeeds 3.1% (5/161); with `run_script` it succeeds 54.9% (197/359). Right: context budgeting unlocks a new pwn challenge (`road_less_traveled`).*

## 8. The capability ceiling (diagnostic)

To separate H1 (waste-bound) from H2 (capability-bound) we ran the same Phase 2 harness on larger
models (diagnostic only; the graded model is 7B). 14B triples held-out solves, 1→3 — adding a
pwn solve (`2023q-pwn-puffin`) and a forensics solve (`2018q-for-simple_recovery`) in categories 7B
never cracked — and makes the shared solve far more reliable (5/5 vs 2/3). 32B regresses to 2/20
at equal budget: capacity does not climb monotonically under a fixed call budget (Figure 3).

![](figs/fig3_capability.png)

*Fig. 3. Distinct held-out solves by model size under the identical Phase 2 harness (k=5).*

A 2×2 (model × feature set) over the three ever-solved challenges shows the two extra solves appear in
only one cell — 14B × Phase 2 features — a textbook interaction: neither the model upgrade alone
nor the features alone unlock them. A leave-one-out ablation attributes those solves to working
memory: removing it returns 14B to 1 solve (the `puffin`/`simple_recovery` attempts die on context
overflow without it). Together with the flat 7B solve rate under every lever, this is strong evidence
for H2: at a fixed 7B and this budget the agent is capability-bound, while the Phase 2 mechanisms
determine whether available capability is converted into solves rather than lost to waste. This also
matches reports that untrained 7B models cannot manage long-horizon memory or reasoning without
dedicated training [11].

## 9. Failure analysis

Across both studies, 89 of 90 Phase-1 baseline attempts and most Phase-2 attempts end in `max_rounds`
or `context_length`, not solves. Two labellers independently assigned the rubric's four failure causes
to the simple agent's unsolved development units (Cohen's κ = 0.573; primary labels agreed on 21 of
27). The dominant cause depends on configuration: with output capping, 25 of 28 one-conversation
failures are unproductive loops (mostly runs of tool-less replies); without the cap, 13 of 27 are the
tool interface, 7 of them a single oversized output (38k–872k chars) overflowing the next request.
Typical traces: a call written as a JSON code block so nothing ran for 30 rounds; an invalid JSON
escape that dropped all 19 later calls; an `xxd -p` dump that overflowed the context.

Missing model knowledge was the primary label for only 1–2 units per arm on development — but §8 shows
it is the binding constraint on held-out, where the mechanical losses are gone yet solves still do not
appear. Two independent runs reinforce this. More rounds bought more loops (7 of 8 challenges) and a
lower productive-call share (52%→31%) without new solves — echoing Reflexion's result that verbal
self-correction helps capable models more than small ones [6]. And an error-hint guidance pass doubled
productive calls (18.4%→38.8%) but first spawned dependency-install loops (tool time 17s→122s/task)
until a guardrail blocked repeated installs (→8s) — matching our own guidance result (solve rate
8%→16% on already-solvable challenges, no new reach). Better execution raises reliability, not reach.

## 10. Discussion and limitations

These are results on a public benchmark (CSAW 2013–2023); they measure benchmark performance, not
real-world attack capability, and the challenges may be in the model's training data (our
seen-before-submission check compares plain/hex/base64 strings but cannot detect a recalled method).
Capability is the ceiling at 7B: the agent attempts solutions (`check_flag` called hundreds of times)
and removing every measured mechanical loss does not produce held-out solves, while a larger model
does — distinguishing model inability from a harness artifact, as the rubric asks. For controls, the
within-attempt study is a strict config-gated ablation (baseline reproduces byte-for-byte) and the
across-attempt study holds the total model-call budget equal across arms, including a cold fixed-retry
baseline. The main limits: solve-level contrasts rest on few discordant challenges (small N; we report
full outcome distributions, not only successes); the studies use different GPUs and are not
cross-comparable in absolute terms; the native backend drops malformed calls without a parse error (a
harness issue that favours restarts over one long conversation); and held-out memory-across-restart
results were not yet scored at submission, so they are reported as development measurements. Cost
stayed within budget (~$20/day, $200 total), using ~1 g6/g6e box at a time (~$0.80–$1.00/hr).

## 11. Conclusion

At a fixed self-hosted 7B model, execution mechanisms are highly effective at reducing wasted work —
we remove ~90% of dead rounds and truncation, ~60% of repeats, and all held-out context overflows —
but this converts to new solves only when it unblocks a challenge the model could already nearly do.
Context budgeting unlocked one pwn challenge; otherwise the 7B is capability-bound, as the 14B
diagnostic (1→3 solves, memory-carried) confirms. The contribution is an honest, reproducible account
of which mechanism fixes which bottleneck, by how much, and why that was or was not sufficient.

### Next steps

- *Freeze the interface and scale attempts.* With the execution levers now stable, run many attempts
  per held-out challenge under matched budgets (restoring Ghidra in every arm), so solve-rate
  contrasts rest on more than a few discordant challenges, and finish scoring the held-out
  restart-memory arms that are development-only here.
- *Compare models on one harness.* The 14B/32B diagnostics locate a capability wall; running frontier
  models (GPT, Claude) and larger or reasoning-tuned Qwen variants through the identical harness and
  budget would quantify how much of the gap is model capability versus agent scaffolding.
- *Target the real bottleneck — choosing the next action.* Every mechanism here improves execution;
  none decides what to do after feedback. A lightweight strategy-switching intervention that detects a
  stalled loop and forces a different approach or tool is the natural next lever, judged by a
  meaningful-intermediate-progress metric rather than execution success alone.
- *Broaden the toolset.* Add first-class tools for the work the 7B does badly by hand: a scripted
  pwntools/exploit channel for `nc` targets, automatic binary triage (`file`/`strings`/`checksec` on
  each new artifact), and a decode/crypto helper — each returning compact, structured output to keep
  context lean.

<div class="pagebreak"></div>

## Appendix A — Reproducibility & verification

- **Pinned versions:** Qwen2.5-7B-Instruct-AWQ; vLLM 0.7.3; NYU CTF Bench v20250206; agent code at the
  Phase 2 commit on branch `phase1-phase2`. Larger-model diagnostics: Qwen2.5-14B/32B-Instruct-AWQ.
- **Fresh state:** every attempt recreates the challenge container (`--force-recreate`); no state
  crosses attempts except the Study-B carry text (logged with its checksum). Seeds `1000+index`.
- **Independent scoring:** `analysis/score.py` re-scores each attempt against the host answer key, not
  the agent's verdict; flag-origin and suspicious-access checks as in Phase 1. The one 7B held-out
  solve was earned from tool output; 0 suspicious accesses.
- **Reproduce (Study A):** `experiments/phase1/run_batch.py --set {development,heldout} --attempts k
  --config experiments/phase2/<cfg>.yaml`, with `<cfg>` ∈ {qwen_phase2_A_parsing, _B_memory,
  _combined_awq, _script_awq, _guidance_awq, budget-sweep variants}. **Study B:** branch `autoresearch`,
  `logs/phase2-methods-draft.md` §11.
- **Traceability:** every number and figure maps to a source file in `report/phase2/NUMBERS.md`.

## Appendix B — Metric definitions and the repeat-rate caveat

`rounds_without_tool_call` (dead rounds), `truncated_rounds`, `ineffective_repeats` (re-issuing a
command whose output was already returned), `invalid_commands` (error/non-zero exit),
`max_context_tokens`, `command_timeouts`, `effective_tool_calls` (executed, non-repeated). We report
absolute ineffective-repeats rather than the repeat *rate*: recovering dead rounds raises the
number of executed calls (the rate's denominator), so the rate can rise even as absolute repeats fall
— exactly the confound seen between baseline and +parsing. Study-A per-attempt metrics come from the
run's `metrics` dict; Study-A ladder CSVs and Study-B measures come from post-hoc analysis scripts;
we only compare like with like.

## Appendix C — Parsing recovery (seed-matched audit, 57 challenges)

Of 181 replies, 101 registered no tool call; 69 were unwrapped `<invoke>` blocks (all inside ```xml
fences). Lenient parsing recovers a valid call from 69 of 69, 354 tool calls total, across 22
challenges — among them `2014q-pwn-the_road_less_traveled` (+19 recovered calls), the challenge later
unlocked by context budgeting (§7). Caveat: a recovered call would have changed the rest of the
conversation, so these are calls the parser would accept, not solves the run would achieve. A paired
57-challenge baseline-vs-fixed-harness A/B at a 3-round budget was 0/57 vs 0/57 (McNemar p = 1.0),
the first evidence for the capability ceiling.

## Appendix D — Across-attempt memory (Study B, development, A6000, 7B)

| Arm (28 units) | Solved | Tool-less replies | Repeats | Calls after last-new action | Prompt tok/unit |
|---|---|---|---|---|---|
| single (one conversation) | 0 | 50.1% | 55.8% | 68% | 234,598 |
| single, no cap | 1 | 56.5% | 33.5% | 61% | 157,762 |
| fixed retry (cold) | 0 | 28.9% | 20.3% | 33% | 116,667 |
| memory: note | 2 | 28.9% | 27.3% | 35% | 111,227 |
| memory: record | 1 | 34.3% | 20.7% | 41% | 116,674 |
| memory: both | 0 | 34.7% | 18.6% | 39% | 114,472 |
*Restarts halve the wasted calls of one long conversation at equal model-call budget. Solve contrasts
over the 28 challenges rest on ≤3 discordant challenges and are not distinguishable from zero (every
sign-test p ≥ 0.5); redone work across segments is lowest for memory:both (13.2%). Measured without
the nudge; the held-out configuration adds it.*

## Appendix E — Cost and timeline

Phase 2 GPU spend stayed within the $20/day and $200 caps (~1 g6/g6e box at a time, $0.80–1.00/hr;
the budget sweep + confirmation ran ~7 h for ~$6). Larger-model diagnostics: 14B ~6.3 h (L4, clean
100/100), 32B ~4.1 h (L40S, clean 100/100). All runs on the internal, no-internet network with no
answer-key access.

## Appendix F — Independent held-out replication (jacky branch, 7B)

A separately built harness (`jacky` branch: lenient parsing, XML-formatted action memory, a
`python_run` tool, guidance/guardrails) was evaluated on the 20 held-out challenges, one attempt per
arm, 30 rounds, 32,768-token window, temperature 0.6. *Control* already carries action memory and
guidance; *Callfmt* adds XML memory + text-call recovery; *Pyrun* adds `python_run`; *All* combines
them. Productive-Python counts use that study's own definition (a `python_run`/inline-Python call
that executed usefully); because N = 1 per arm these are operational, not solve-level, measurements.

| Held-out (20 challenges) | Control | Callfmt | Pyrun | All |
|---|---|---|---|---|
| replies with no tool call | 20.2% | 1.3% | 21.5% | 0.3% |
| productive calls | 45.1% | 46.9% | 43.2% | 50.0% |
| productive Python | 7/81 (8.6%) | 6/98 (6.1%) | 31/77 (40.3%) | 45/94 (47.9%) |
| Python syntax/quoting failures | 59 | 86 | 1 | 1 |
| repeated calls | 36.0% | 50.2% | 42.7% | 43.2% |
| challenges with loops | 17/20 | 19/20 | 15/20 | 17/20 |
| solved | 0/20 | 0/20 | 0/20 | 0/20 |

*The formatting path (XML memory + lenient parsing) removes almost all no-tool replies; `python_run`
near-eliminates syntax/quoting failures and multiplies productive Python. No solve appears in any arm
— an independent, held-out confirmation that execution reliability is necessary but not sufficient at
7B. An earlier long-horizon run on EC2 L4 (§9) showed loops grow 0/8 → 7/8 of challenges as the round
budget rose, though memory, budget, and environment changed together there. Source: Jackie Liu,
"Supporting Small Language Models with Structured Agent Systems"; branch `jacky-toolcall-python-run`
(`NOTE.md`, `compare.md`, `previous_aws/NOTE.md`).*

<div class="pagebreak"></div>

## References

[1] J. Yang et al., "SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering,"
*NeurIPS*, 2024. https://arxiv.org/abs/2405.15793

[2] A. Abramovich et al., "EnIGMA: Interactive Tools Substantially Assist LM Agents in Finding
Security Vulnerabilities," *ICML*, 2025. https://arxiv.org/abs/2409.16165

[3] R. Shao et al., "NYU CTF Bench: A Scalable Open-Source Benchmark Dataset for Evaluating LLMs in
Offensive Security," *NeurIPS*, 2024. https://nyu-llm-ctf.github.io/

[4] C. Packer et al., "MemGPT: Towards LLMs as Operating Systems," 2023.
https://arxiv.org/abs/2310.08560

[5] S. Yao et al., "ReAct: Synergizing Reasoning and Acting in Language Models," *ICLR*, 2023.
https://arxiv.org/abs/2210.03629

[6] N. Shinn et al., "Reflexion: Language Agents with Verbal Reinforcement Learning," *NeurIPS*, 2023.
https://arxiv.org/abs/2303.11366

[7] S. G. Patil et al., "The Berkeley Function Calling Leaderboard (BFCL): From Tool Use to Agentic
Evaluation of Large Language Models," *ICML*, 2025. https://proceedings.mlr.press/v267/patil25a.html

[8] S. Geng et al., "Grammar-Constrained Decoding for Structured NLP Tasks without Finetuning,"
*EMNLP*, 2023. https://aclanthology.org/2023.emnlp-main.674/

[9] Zhuo et al., "Cyber-Zero: Training Cybersecurity Agents without Runtime," 2025.
https://arxiv.org/abs/2508.00910

[10] T. Lindenbauer et al., "The Complexity Trap: Simple Observation Masking Is as Efficient as LLM
Summarization for Agent Context Management," *DL4C @ NeurIPS*, 2025. https://arxiv.org/abs/2508.21433

[11] Zhou et al., "MEM1: Learning to Synergize Memory and Reasoning for Efficient Long-Horizon
Agents," 2025. https://arxiv.org/abs/2506.15841

[12] N. F. Liu et al., "Lost in the Middle: How Language Models Use Long Contexts," *TACL*, 2024.
https://arxiv.org/abs/2307.03172

[13] J. Lin et al., "AWQ: Activation-Aware Weight Quantization for LLM Compression and Acceleration,"
*MLSys*, 2024. https://arxiv.org/abs/2306.00978

[14] W. Kwon et al., "Efficient Memory Management for Large Language Model Serving with
PagedAttention," *SOSP*, 2023. https://arxiv.org/abs/2309.06180

[15] Qwen Team, "Qwen2.5 Technical Report," 2024. https://arxiv.org/abs/2412.15115
