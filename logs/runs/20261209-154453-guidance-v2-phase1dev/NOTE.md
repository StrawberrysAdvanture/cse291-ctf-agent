# Guidance v2 rerun, Phase 1 development set (10 challenges), 30 rounds

Guidance arm only, 2026-12-09 15:45–16:04 UTC; same model, vLLM (8000 tokens), config and
challenges as `../20261209-143638-guidance-vs-m3-phase1dev/`, whose control arm is the comparison (its config is
unchanged). 10/10 runs exit 0, every log records `max_rounds: 30`.

Changes since v1 (after v1's install loops and `/path/to/` calls):
- "command not found" hint points to installed tools; no longer suggests `apt-get install`
  (the container has no outside network: DNS gives IPv6 only and there is no IPv6 route).
- Guardrail: after one failed install in a challenge, later `apt-get install/update` and
  `pip install` are not run. apt runs with `DEBIAN_FRONTEND=noninteractive`.
- Guardrail: calls with a `/path/to/` argument are not run; the file list is returned.
- Notes: forensics/misc no longer suggest installing tools.

| Metric | Control | Guidance v1 | **Guidance v2** |
|---|---|---|---|
| Solved | 0/10 | 1/10 | **1/10** (networking_1 again) |
| Productive calls | 18.4% | 38.8% | **37.9%** |
| Non-zero exit | 58.0% | 44.5% | **37.9%** |
| Timed out | 16 | 1 | 6 |
| Function not found (Ghidra) | 15 | 12 | **4** |
| Repeats of a call that had just failed | 85% | 58% | **53%** |
| Repeats (all) | 31.4% | 37.4% | 33.9% |
| Challenges with a loop | 9 | 7 | 8 |
| check_flag calls (placeholders) | 3 (0) | 12 (2) | 3 (0) |
| Tool time per challenge | 17 s | 122 s | **8 s** |
| Wall time per challenge | 126 s | 221 s | **103 s** |

- The v1 cost is gone: tool time 122 s -> 8 s per challenge (no apt loops; the install guardrail
  fired twice, in pcapin, after one failed install). No `/path/to/` call was made this time.
- Empty outputs rose (6 -> 30); most are commands writing to a file (`... > genTables.py`,
  empty stdout by design) or greps with no match, not a new mistake.
- One attempt per challenge per arm: v1 and v2 differ by run-to-run variation as much as by the
  changes. networking_1 was solved in both guidance runs and in no control run.
