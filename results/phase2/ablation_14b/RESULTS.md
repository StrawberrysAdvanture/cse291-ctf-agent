# Phase 2 — 14B per-feature ablation: which feature carries the 2 extra solves?

**Question.** On the 14B diagnostic, the full Phase 2 stack solves 3/3 of the ever-solved
challenges (baby_s_third, puffin, simple_recovery) while Phase-1-features-only solves 1/3
(baby only — see `../phase1feat_heldout_14b/RESULTS.md`). The two extra solves (puffin,
simple_recovery) are a model×features interaction. **Which Phase 2 feature carries them?**

**Design.** Leave-one-out from the full 14B stack, on the 3 solved challenges only, k=5 attempts
each (15 genuine/run after error pruning), paired seeds (base 1000 + attempt index). All runs
14B-AWQ, max_model_len 16384, served on g6.xlarge (L4). Control (`full`) reused from the earlier
14B run; the four ablations run fresh. Model is a **diagnostic** (graded spec is 7B).

## Results (solved attempts / genuine attempts)

| run | baby_s_third | puffin | simple_recovery | distinct |
|---|---:|---:|---:|---:|
| **full (control)** | 5/5 | 1/5 | 1/5 | **3/3** |
| − scripting | 5/5 | 1/5 | 0/5 | 2/3 |
| − **memory** | 5/5 | **0/5** | **0/5** | **1/3** |
| − tokens (3072→1024) | 5/5 | **3/5** | 1/5 | 3/3 |
| − recon | 5/5 | 1/5 | 0/5 | 2/3 |

## Carrier: structured working memory (context management)

`-memory` is the **only** ablation that zeroes both non-trivial solves, reverting to the
Phase-1-features baseline (1/3, baby only). The mechanism is explicit in the puffin failures:

```
-memory puffin, 5 attempts:  4× finish_reason=context_length (6–14 rounds), 1× max_time
                             (incl. one attempt that spam-submitted 32 wrong flags)
```

Our `memory:` block bundles repeat-dedup, fact-pinning, round condensation, **and** the
`max_tool_output_chars: 8000` cap. puffin is an output-heavy pwn challenge (disassembly, hexdumps,
`nc` transcripts); without condensation + the output cap its context overflows the 16k window in
~10 rounds and the attempt dies before it can finish. Memory is load-bearing because it keeps the
context from blowing up, not because of the dedup bookkeeping per se.

Corroboration from `-tokens`: cutting the per-reply cap 3072→1024 **raised** puffin to 3/5. Shorter
replies grow the context more slowly, buying more productive rounds before overflow — the same
root cause (context budget), seen from the other side. So the 3072-token lever was not necessary
for these solves and, if anything, the smaller cap is better here.

scripting and recon each drop simple_recovery (1→0) but leave puffin at 1/5, so neither is the
carrier; they contribute to simple_recovery specifically.

## Caveats

k=5 is small: the control's puffin rate was 1/5 here vs 2/5 in the earlier replicate, and a
single-attempt Δ (1/5 = 20%) is within binomial noise (Wilson 95% intervals span ~0–60%). The
robust, mechanistic signal is the **`context_length` death pattern under `-memory`**, reinforced
by the `-tokens` direction — both independent of the exact solve counts. baby_s_third is
model-trivial (5/5 everywhere) and unaffected by any lever.

**Bottom line.** Of the Phase 2 levers, **context management (the memory block + output cap)
carries the two extra 14B solves**; scripting/recon help only simple_recovery; the enlarged
token cap was unnecessary. This points next experiments at tighter context budgeting rather than
more tooling.
