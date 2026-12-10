# Replies without a tool call

| run | arm | units | replies | without a tool call | cut at the reply cap | generated tokens in tool-less replies | P(none after none) | P(none after a tool call) | calls in tool-less runs of 2+ | longest run per segment, mean / max |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261210-ctfsecond-1-r3 | retry | 177 | 5220 | 1309 (25.1%) | 495 (9.5%) | 53.8% | 67.8% (n=1105) | 15.3% (n=3590) | 930 (17.8%) | 2.0 / 9 |
| 20261210-ctfsecond-1-r3 | retry_pool | 177 | 5042 | 1672 (33.2%) | 561 (11.1%) | 59.2% | 70.2% (n=1457) | 19.0% (n=3075) | 1245 (24.7%) | 2.6 / 10 |
| 20261210-ctfsecond-1-r3 | retry_pool_history | 177 | 5046 | 1688 (33.5%) | 499 (9.9%) | 56.2% | 75.5% (n=1476) | 16.5% (n=3058) | 1339 (26.5%) | 2.7 / 10 |
| 20261210-ctfsecond-1-r3 | retry_skills | 177 | 5164 | 1720 (33.3%) | 370 (7.2%) | 54.5% | 76.3% (n=1487) | 17.3% (n=3157) | 1355 (26.2%) | 2.8 / 9 |
| 20261210-ctfsecond-1-r3 | retry_team_notes | 177 | 5162 | 1576 (30.5%) | 417 (8.1%) | 56.1% | 66.6% (n=1349) | 19.1% (n=3294) | 1112 (21.5%) | 2.3 / 10 |
| 20261210-ctfsecond-1-r3 | single_team_harness | 177 | 4962 | 140 (2.8%) | - | - | 0.8% (n=131) | 3.0% (n=4654) | 2 (0.0%) | 0.2 / 2 |
| 20261210-ctfsecond-1-r3 | single_team_memory | 177 | 5213 | 1075 (20.6%) | - | - | 0.0% (n=1045) | 26.9% (n=3991) | 0 (0.0%) | 1.0 / 1 |
