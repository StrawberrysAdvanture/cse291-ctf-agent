# Replies without a tool call

| run | arm | units | replies | without a tool call | cut at the reply cap | generated tokens in tool-less replies | P(none after none) | P(none after a tool call) | calls in tool-less runs of 2+ | longest run per segment, mean / max |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261210-ctfdevnudge-1 | single | 12 | 349 | 139 (39.8%) | 58 (16.6%) | 70.3% | 74.0% (n=131) | 20.4% (n=206) | 107 (30.7%) | 8.4 / 25 |
| 20261210-ctfdevnudge-1 | single_xml | 12 | 293 | 143 (48.8%) | - | - | 90.5% (n=137) | 11.1% (n=144) | 132 (45.1%) | 11.2 / 30 |
