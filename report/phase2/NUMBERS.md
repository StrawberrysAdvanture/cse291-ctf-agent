# Phase 2 report — sources of numbers (traceability)

Every quantitative claim in `report.md` maps to a committed source below. Study A = our branch
`phase1-phase2` (L4, 7B). Study B = teammate branches `autoresearch`/`jacky` (A6000 / EC2 L4).
Analysis scripts are in the session scratchpad (`analyze_ladder.py`, `script_success.py`, `figs.py`);
they read only the committed CSV/JSON below.

## Ablation ladder (Study A, development; §5, Table 1, Fig 1)
Source: `results/phase2/{dev_baseline,dev_A,dev_B,combo_dev}/attempts.csv` (means per attempt);
cross-checked against each dir's `by_set.csv`.
- dead rounds 10.6/3.4/4.3/1.0 ; truncated 9.7/3.4/3.9/0.8 ; ineffective_repeats 14.1/10.8/8.3/5.3 ;
  invalid 15.0/9.8/11.2/7.9 ; max_context_tokens 17568/11124/7490/8976 ; prompt_tokens(k) 176/106/84/86 ;
  effective_tool_calls 7.6/8.2/7.9/9.5. (baseline=dev_baseline set=development; +parsing=dev_A;
  +mem+cap=dev_B; combined=combo_dev k=5.)

## Held-out context relief (Study A; §5, Fig 2)
Source: `results/phase2/{heldout_baseline,heldout_C}/attempts.csv` + `by_set.csv`.
- context_length endings 7→0 ; max_context_tokens 16294→9022 ; repeats 12.27→6.45 ;
  invalid 9.93→4.43 ; prompt_tokens 156472→105366 ; command_timeouts 60→68 (NOT reduced — stated honestly).

## Command / script success (Study A; §5, Fig 4 left)
Source: `tool_calls.csv` returncode column (run_command success) in dev_baseline/combo_dev/
heldout_baseline/heldout_C; `script_success.py` over `results/phase2/phase2script_dev/*.json`.
- run_command success dev 32.7%→39.0%, held-out 28.4%→57.2%.
- scripting run (within phase2script_dev): run_script 54.9% (359), run_command 27.2% (397),
  interactive_command 45.7% (184), 0 interactive self-timeouts.
- **Matched A/B (dev, k=5, 50 genuine attempts each arm, same weights/challenges):** source
  `results/phase2/noscript_dev/logs/*.json` (NO run_script, config qwen_phase2_combined_awq.yaml)
  vs `results/phase2/phase2script_dev/*.json` (WITH run_script). Scored by `script_success.py`
  (python-via-run_command = run_command whose args match `python|python3|<<EOF|.py`).
  no-script arm: python-via-run_command 5/161 = 3.1% (0 run_script, tool absent);
  script arm: python-via-run_command 0/50 (tool absorbs it), run_script 197/359 = 54.9%.
  Headline: 3.1% → 54.9% Python-execution success, ~18×, attributable to the tool (only diff).

## Solves (Study A; §6)
Source: `combo_dev/by_set.csv` (dev 4/50, 2/10); `heldout_baseline` (1/20 baby_s_third);
`heldout_combo_awq_logs/*.json` (1 distinct = baby_s_third, 4 solved attempts/81 genuine);
`heldout_C` (0/20). Re-scored via `analysis/score.py`.

## Context-budgeting reach (Study A; §6, Fig 4 right)
Source: `results/phase2/budget_sweep/RESULTS.md` + `budget_confirm/RESULTS.md` (and their logs).
- road_less_traveled: control 0/5 ; capout3k 1/3 ; sum120 1/3 ; combo confirm 1/5 ; ctxlen deaths 5→0.
- max_tokens=1024 negative (tok1024/tight arms, no unlock, highest truncation).

## Capability ceiling (Study A diagnostic; §7, Fig 3)
Source: `phase2script_heldout_14b/RESULTS.md` (3/20), `phase2script_heldout_32b/RESULTS.md` (2/20),
`phase2script_heldout/RESULTS.md` (7B 1/20), `phase1feat_heldout_14b/RESULTS.md` (2×2 interaction),
`ablation_14b/RESULTS.md` (−memory → 1 solve; memory carries the two).

## Independent held-out replication (jacky branch; §2, §5, §8, App F)
Source: Jackie Liu, "Supporting Small Language Models with Structured Agent Systems"
(`report/phase2/teammate_report.pdf`); branch `jacky-toolcall-python-run` (`NOTE.md`, `compare.md`).
Dec-10 held-out, 20 challenges, 1 attempt/arm, 30 rounds, 32k window, 7B-AWQ.
- no-tool replies 20.2%→1.3% (callfmt)→0.3% (all); productive Python 7/81 (8.6%)→45/94 (47.9%);
  Python syntax/quoting failures 59→1 (pyrun/all); repeats 36.0%→43.2%; loops 17/20→17/20; solved 0/20 all arms.
- guidance (10 dev tasks): productive calls 18.4%→38.8% (v1)→37.9% (v2); tool time 17s→122s (v1)→8s (v2);
  solved 0/10→1/10. Our own guidance_dev: solve rate 8%→15.8% on the 2 already-solvable dev challenges.

## Failure analysis + parsing recovery + Study B (§5, §7, §8, App C/D)
Source (Study B): `git show origin/autoresearch:logs/phase2-methods-draft.md` §3.7 (Tables D1/D2),
§9.2 (Table D4, κ=0.573), nudge; `…/lenient-parsing-recovery.md` (69/69, 354 calls, 22 challenges);
`…/paired-vs-baseline.md` (0/57 vs 0/57, McNemar p=1.0); `jacky` `logs/runs/previous_aws/`
(facts memory 1/8@30r vs 0/8@3r, productive-call share 52%→31%).
