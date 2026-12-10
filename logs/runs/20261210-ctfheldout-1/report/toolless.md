# Replies without a tool call

| run | arm | units | replies | without a tool call | cut at the reply cap | generated tokens in tool-less replies | P(none after none) | P(none after a tool call) | calls in tool-less runs of 2+ | longest run per segment, mean / max |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261210-ctfheldout-1-r5 | memory_both | 295 | 8095 | 2607 (32.2%) | 696 (8.6%) | 57.0% | 65.6% (n=2209) | 21.5% (n=5014) | 1811 (22.4%) | 2.3 / 10 |
| 20261210-ctfheldout-1-r5 | memory_both_lessons_others | 295 | 8112 | 2378 (29.3%) | 619 (7.6%) | 52.4% | 68.1% (n=1979) | 18.3% (n=5260) | 1665 (20.5%) | 2.1 / 10 |
| 20261210-ctfheldout-1-r5 | memory_note | 295 | 8109 | 2527 (31.2%) | 796 (9.8%) | 59.3% | 63.9% (n=2138) | 21.3% (n=5099) | 1718 (21.2%) | 2.2 / 10 |
| 20261210-ctfheldout-1-r5 | memory_record | 295 | 8647 | 2658 (30.7%) | 735 (8.5%) | 55.9% | 67.6% (n=2283) | 18.5% (n=5494) | 1894 (21.9%) | 2.3 / 10 |
| 20261210-ctfheldout-1-r5 | retry | 295 | 8563 | 2234 (26.1%) | 812 (9.5%) | 55.0% | 70.4% (n=1875) | 15.4% (n=5826) | 1656 (19.3%) | 2.1 / 10 |
| 20261210-ctfheldout-1-r5 | retry_cases_others | 295 | 8545 | 1878 (22.0%) | 648 (7.6%) | 48.7% | 80.0% (n=1568) | 9.7% (n=6115) | 1553 (18.2%) | 1.9 / 10 |
| 20261210-ctfheldout-1-r5 | retry_lessons | 295 | 8662 | 2012 (23.2%) | 588 (6.8%) | 46.2% | 71.1% (n=1677) | 13.0% (n=6116) | 1479 (17.1%) | 1.9 / 10 |
| 20261210-ctfheldout-1-r5 | retry_lessons_others | 295 | 8640 | 2227 (25.8%) | 633 (7.3%) | 50.3% | 73.2% (n=1841) | 14.7% (n=5930) | 1690 (19.6%) | 2.1 / 9 |
| 20261210-ctfheldout-1-r5 | single | 295 | 8569 | 4092 (47.8%) | 1652 (19.3%) | 77.1% | 75.3% (n=3901) | 26.1% (n=4373) | 3232 (37.7%) | 10.2 / 30 |
