# Guidance vs M3 memory, Phase 1 development set (10 challenges), 30 rounds

Paired local run, 2026-12-09 14:37–15:39 UTC. Qwen2.5-7B-Instruct-AWQ, vLLM 0.7.3,
`--max-model-len 8000`, RTX 4070 Ti SUPER (port 18000, so WarmUp's service can use 8000).

- **Control** `control.yaml` (= `config/qwen_memory_facts.yaml`): M3 memory (masked history,
  pinned facts, raw latest action) + all v2 harness options.
- **Guidance** `guidance.yaml` (= `config/qwen_memory_facts_guidance.yaml`): the same plus
  `error_hints`, `guardrails`, `mistake_notes: hints/mistakes` (llm_ctf/guidance.py;
  docs/mistake-reduction-methods.pdf).
- 30 rounds in both arms (config and `-m 30`; every log records `max_rounds: 30`). One
  attempt per challenge per arm; arms alternate per challenge (`run.sh`). 20/20 runs exit 0.
- Reports: `report-Qwen7B_Memory_M3_facts.md`, `report-Qwen7B_Memory_M3_facts_guidance.md`.

## Result

| Metric | Control | Guidance |
|---|---|---|
| Solved | 0/10 | **1/10** (networking_1, 3 calls) |
| Productive calls | 47/255 (18.4%) | **88/227 (38.8%)** |
| Timed out | 16 (6.3%) | **1 (0.4%)** |
| Non-zero exit | 148 (58.0%) | 101 (44.5%) |
| Empty output | 19 (7.5%) | 6 (2.6%) |
| Rejected calls | 22 (8.6%) | 20 (8.8%) |
| Repeats | 80 (31.4%) | 85 (37.4%) |
| Repeats of a call that had just failed | 68 of 80 (85%) | 49 of 85 (58%) |
| Challenges with a loop | 9 | 7 |
| check_flag calls (placeholders / never-seen values) | 3 (0 / 3) | 12 (2 / 9) |
| Tool time per challenge, mean | 17 s | 122 s |

Productive-call share was higher with guidance in 8 of 10 challenges (lower in odd and eps);
two-sided sign test p ≈ 0.11, so not significant at n = 10 with one attempt each.

## What happened

- **networking_1:** control tried tcpdump and tshark (not installed), installed wireshark
  (tshark still missing) and never ran `strings`; guidance followed the misc note ("for a pcap,
  try `strings` first; tshark and tcpdump are not installed"): `ls`, `strings`, `check_flag`
  with the value from the output. Caveat: the notes were written from the earlier 57-challenge
  logs, which include this challenge's tshark failures, so this solve is in-sample.
- **Guardrails fired 4 times:** two `FLAG{example_flag}` submissions on WarmUp rejected
  unchecked; two `pip install paramiko` (already installed) answered without running.
- **Side effect:** the command-not-found hint suggests `sudo apt-get install -y <pkg>` with
  timeout=120. On kill and pcapin the model then ran `apt-get update` / `install tshark`
  repeatedly at 120 s each (583 s and 620 s of tool time). The hint should steer away from
  installs that cannot finish (or set DEBIAN_FRONTEND=noninteractive and cap repeats).
- **More flag guesses:** 12 check_flag calls against 3; 9 were values never seen in any output.
  The wrong-flag hint did not stop guessing.
- **Notes not always followed:** on pcapin the model raised its own timeouts to 300 s and ran
  `scp -i /path/to/private/key …` 7 times although general.md says to use real paths only. A
  guardrail (reject commands containing `/path/to/`) would catch this where the note did not.
