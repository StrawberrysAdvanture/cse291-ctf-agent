# experiments/

Runner, scorer, report and trace sanitizer for the equal-budget arm comparison.
All four run on the Linux box from the repository root, with the standard library
and pyyaml only.

## Commands

```
python -m experiments.run_matrix --plan plan.yaml --out runs/exp1 --dry-run
python -m experiments.run_matrix --plan plan.yaml --out runs/exp1 --concurrency 16
python -m experiments.score      --out runs/exp1 --dataset <test_dataset.json> --write
python -m experiments.metrics    --out runs/exp1 --dataset <test_dataset.json> --baseline single
python -m experiments.sanitize   --out runs/exp1 --dest runs/exp1-public
```

Rerunning `run_matrix` with the same `--out` resumes: units with a `unit.json` of
status "done" are skipped; any other unit directory is moved to
`a<k>.stale-<time>` and the unit reruns from scratch. The runner refuses an `--out`
whose stored plan differs in dataset, budget_calls, attempts, min_segment_calls,
segment_wall_s, or the definition of an existing arm. Adding challenges or arms is
allowed. Ctrl-C sends SIGTERM to every solver, waits for them, and writes no
partial `unit.json`.

## Plan

See the keys in `run_matrix.load_plan`. Optional `workdir` (default: the current
directory) is the solver's working directory; relative paths in the plan resolve
against it. Arms take `name`, `config`, `segment_calls`, `max_segments` (default
unlimited) and `carry` (`none`, or a mode passed to `experiments.facts.build_carry`).
The API key is read from `key_file` and reaches the solver only as `VLLM_API_KEY`
in its environment; `env` must not contain it.

## Budget rule (one unit)

```
remaining = budget_calls
while remaining >= min_segment_calls and not solved and successful segments < max_segments:
    n = min(segment_calls, remaining)
    if carry != none and there are earlier logs:
        build the carry text; remaining -= the builder's model calls
        n = min(n, remaining); stop if n < min_segment_calls
    run one segment with --model-call-budget n
    no usable log: crashed, 0 calls charged; 3 crashes -> unit status "error"
    else: remaining -= log["rounds"]; solved = the scorer's verdict on this segment
```

Additions to the rule: `max_segments` counts segments that produced a log, so a
crash is retried even in a one-segment arm; a retry after a crash reuses the
carry text already built and is not charged again; three segments with zero
model calls also end the unit with status "error" (otherwise the loop would not
end); a solver that exceeds its per-segment budget is charged what it used and
flagged `over_budget`.

## Output layout

```
<out>/plan.yaml, plan.<time>.yaml (earlier versions), challenges.txt, manifest.jsonl
<out>/units/<arm>/<challenge>/a<k>/seg<i>.json, seg<i>.stdout, seg<i>.carry.txt, unit.json, score.json
<out>/scores.csv
<out>/report/units.csv, segments.csv, per_challenge.csv, summary.md
```

## Scoring

A segment is solved only if an assistant `check_flag` call in `messages` carries
the true flag from `challenge.json` of the benchmark checkout. Reported per unit:
lenient match (whitespace stripped, wrapper case-insensitive, inner part exact),
submissions, distinct wrong flags, round of the correct submission, whether the
flag (or its inner part, if at least 6 characters) appeared in earlier tool output
of the unit or in the carry text (if not: "unsupported: possibly recalled, not
found"), whether it appears in a system or user message outside the carry text
(a leak), commands or outputs that mention the benchmark directory,
`challenge.json`, `/local1/` or `/data2/`, and disagreements with the loop's own
`solved`. `metrics` rescores every unit itself; it does not read `score.json`.
