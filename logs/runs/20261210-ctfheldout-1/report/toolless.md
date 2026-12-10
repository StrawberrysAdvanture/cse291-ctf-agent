# Replies without a tool call

| run | arm | units | replies | without a tool call | cut at the reply cap | generated tokens in tool-less replies | P(none after none) | P(none after a tool call) | calls in tool-less runs of 2+ | longest run per segment, mean / max |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261210-ctfheldout-1-r3 | memory_both | 177 | 4865 | 1538 (31.6%) | 412 (8.5%) | 56.4% | 62.6% (n=1311) | 22.1% (n=3030) | 1027 (21.1%) | 2.2 / 10 |
| 20261210-ctfheldout-1-r3 | memory_both_lessons_others | 177 | 4847 | 1469 (30.3%) | 409 (8.4%) | 54.5% | 71.7% (n=1225) | 17.6% (n=3100) | 1079 (22.3%) | 2.2 / 10 |
| 20261210-ctfheldout-1-r3 | memory_note | 177 | 4887 | 1524 (31.2%) | 490 (10.0%) | 59.7% | 64.4% (n=1298) | 21.0% (n=3064) | 1045 (21.4%) | 2.2 / 10 |
| 20261210-ctfheldout-1-r3 | memory_record | 177 | 5176 | 1568 (30.3%) | 426 (8.2%) | 55.2% | 68.8% (n=1348) | 17.9% (n=3307) | 1138 (22.0%) | 2.3 / 10 |
| 20261210-ctfheldout-1-r3 | retry | 177 | 5127 | 1306 (25.5%) | 434 (8.5%) | 52.2% | 69.7% (n=1095) | 15.1% (n=3515) | 955 (18.6%) | 2.0 / 9 |
| 20261210-ctfheldout-1-r3 | retry_cases_others | 177 | 5142 | 1087 (21.1%) | 412 (8.0%) | 49.3% | 78.1% (n=905) | 9.7% (n=3719) | 887 (17.3%) | 1.8 / 10 |
| 20261210-ctfheldout-1-r3 | retry_lessons | 177 | 5213 | 1235 (23.7%) | 346 (6.6%) | 46.3% | 70.7% (n=1028) | 13.4% (n=3662) | 901 (17.3%) | 1.9 / 10 |
| 20261210-ctfheldout-1-r3 | retry_lessons_others | 177 | 5159 | 1335 (25.9%) | 347 (6.7%) | 49.2% | 71.3% (n=1098) | 15.5% (n=3541) | 983 (19.1%) | 2.0 / 9 |
| 20261210-ctfheldout-1-r3 | single | 177 | 5141 | 2381 (46.3%) | 971 (18.9%) | 75.6% | 76.6% (n=2273) | 23.6% (n=2691) | 1919 (37.3%) | 10.1 / 30 |
