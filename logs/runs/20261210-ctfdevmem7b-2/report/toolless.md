# Replies without a tool call

| run | arm | units | replies | without a tool call | cut at the reply cap | generated tokens in tool-less replies | P(none after none) | P(none after a tool call) | calls in tool-less runs of 2+ | longest run per segment, mean / max |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261210-ctfdevmem7b-2 | memory_both | 28 | 784 | 272 (34.7%) | 94 (12.0%) | 59.7% | 91.6% (n=227) | 12.9% (n=473) | 250 (31.9%) | 3.0 / 9 |
| 20261210-ctfdevmem7b-2 | memory_note | 28 | 769 | 222 (28.9%) | 88 (11.4%) | 56.4% | 77.1% (n=188) | 14.7% (n=498) | 179 (23.3%) | 2.3 / 9 |
| 20261210-ctfdevmem7b-2 | memory_record | 28 | 836 | 287 (34.3%) | 119 (14.2%) | 61.6% | 91.5% (n=247) | 10.9% (n=504) | 268 (32.1%) | 3.2 / 10 |
| 20261210-ctfdevmem7b-2 | retry | 28 | 840 | 243 (28.9%) | 147 (17.5%) | 66.1% | 86.0% (n=200) | 12.8% (n=556) | 212 (25.2%) | 2.6 / 9 |
| 20261210-ctfdevmem7b-2 | single | 28 | 820 | 411 (50.1%) | 162 (19.8%) | 75.1% | 96.9% (n=391) | 7.7% (n=401) | 405 (49.4%) | 14.1 / 30 |
| 20261210-ctfdevmem7b-2 | single_nocap | 28 | 577 | 326 (56.5%) | 163 (28.2%) | 83.6% | 94.2% (n=310) | 13.8% (n=239) | 314 (54.4%) | 10.6 / 27 |
