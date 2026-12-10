# Replies without a tool call

| run | arm | units | replies | without a tool call | cut at the reply cap | generated tokens in tool-less replies | P(none after none) | P(none after a tool call) | calls in tool-less runs of 2+ | longest run per segment, mean / max |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261210-ctfheldout-1-r4 | memory_both | 236 | 6466 | 2025 (31.3%) | 517 (8.0%) | 55.1% | 64.1% (n=1715) | 21.3% (n=4054) | 1376 (21.3%) | 2.2 / 10 |
| 20261210-ctfheldout-1-r4 | memory_both_lessons_others | 236 | 6499 | 1939 (29.8%) | 515 (7.9%) | 53.5% | 69.7% (n=1615) | 18.1% (n=4185) | 1386 (21.3%) | 2.2 / 10 |
| 20261210-ctfheldout-1-r4 | memory_note | 236 | 6504 | 1998 (30.7%) | 631 (9.7%) | 58.9% | 63.4% (n=1695) | 21.0% (n=4110) | 1351 (20.8%) | 2.1 / 10 |
| 20261210-ctfheldout-1-r4 | memory_record | 236 | 6921 | 2156 (31.2%) | 585 (8.5%) | 56.5% | 67.2% (n=1853) | 19.0% (n=4372) | 1529 (22.1%) | 2.4 / 10 |
| 20261210-ctfheldout-1-r4 | retry | 236 | 6838 | 1756 (25.7%) | 627 (9.2%) | 53.7% | 71.4% (n=1471) | 14.8% (n=4678) | 1311 (19.2%) | 2.1 / 9 |
| 20261210-ctfheldout-1-r4 | retry_cases_others | 236 | 6853 | 1480 (21.6%) | 520 (7.6%) | 48.5% | 80.2% (n=1237) | 9.5% (n=4925) | 1231 (18.0%) | 1.9 / 10 |
| 20261210-ctfheldout-1-r4 | retry_lessons | 236 | 6937 | 1615 (23.3%) | 451 (6.5%) | 45.7% | 70.6% (n=1347) | 13.2% (n=4894) | 1182 (17.0%) | 1.9 / 10 |
| 20261210-ctfheldout-1-r4 | retry_lessons_others | 236 | 6909 | 1761 (25.5%) | 492 (7.1%) | 49.6% | 73.0% (n=1454) | 14.6% (n=4760) | 1336 (19.3%) | 2.0 / 9 |
| 20261210-ctfheldout-1-r4 | single | 236 | 6853 | 3266 (47.7%) | 1293 (18.9%) | 76.9% | 76.8% (n=3115) | 24.7% (n=3502) | 2636 (38.5%) | 10.4 / 30 |
