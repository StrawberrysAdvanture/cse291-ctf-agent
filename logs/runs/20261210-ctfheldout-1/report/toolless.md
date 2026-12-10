# Replies without a tool call

| run | arm | units | replies | without a tool call | cut at the reply cap | generated tokens in tool-less replies | P(none after none) | P(none after a tool call) | calls in tool-less runs of 2+ | longest run per segment, mean / max |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261210-ctfheldout-1-r1 | memory_both | 59 | 1639 | 525 (32.0%) | 128 (7.8%) | 56.6% | 62.9% (n=448) | 22.4% (n=1015) | 347 (21.2%) | 2.2 / 10 |
| 20261210-ctfheldout-1-r1 | memory_both_lessons_others | 59 | 1634 | 470 (28.8%) | 160 (9.8%) | 56.5% | 72.2% (n=389) | 16.5% (n=1070) | 349 (21.4%) | 2.2 / 10 |
| 20261210-ctfheldout-1-r1 | memory_note | 59 | 1630 | 513 (31.5%) | 183 (11.2%) | 62.2% | 63.2% (n=432) | 21.8% (n=1023) | 340 (20.9%) | 2.2 / 9 |
| 20261210-ctfheldout-1-r1 | memory_record | 59 | 1721 | 506 (29.4%) | 143 (8.3%) | 54.6% | 75.2% (n=435) | 15.1% (n=1113) | 392 (22.8%) | 2.4 / 10 |
| 20261210-ctfheldout-1-r1 | retry | 59 | 1715 | 429 (25.0%) | 121 (7.1%) | 49.0% | 70.6% (n=361) | 14.1% (n=1181) | 320 (18.7%) | 2.0 / 9 |
| 20261210-ctfheldout-1-r1 | retry_cases_others | 59 | 1729 | 351 (20.3%) | 134 (7.8%) | 49.0% | 78.6% (n=294) | 9.3% (n=1261) | 291 (16.8%) | 1.8 / 10 |
| 20261210-ctfheldout-1-r1 | retry_lessons | 59 | 1727 | 435 (25.2%) | 109 (6.3%) | 49.5% | 67.7% (n=359) | 15.6% (n=1195) | 302 (17.5%) | 1.9 / 10 |
| 20261210-ctfheldout-1-r1 | retry_lessons_others | 59 | 1707 | 415 (24.3%) | 108 (6.3%) | 47.9% | 67.4% (n=341) | 15.3% (n=1194) | 297 (17.4%) | 1.8 / 9 |
| 20261210-ctfheldout-1-r1 | single | 59 | 1738 | 864 (49.7%) | 339 (19.5%) | 79.9% | 77.7% (n=824) | 26.0% (n=855) | 706 (40.6%) | 11.2 / 30 |
