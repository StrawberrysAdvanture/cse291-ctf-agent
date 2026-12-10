# Replies without a tool call: the nudge check on the 12 pilot challenges

How this file was made: experiments/toolless.py of commit bfdc250 was run by hand on 2026-12-10, not by publish.sh, as `python -m experiments.toolless --out <copy 1> --out <copy 2>`. Copy 1 holds the 12 finished units of this job's arm `single` (the simple agent with the nudge after a reply without a tool call; config/a6000/q7b.yaml at commit e81d54e). Copy 2 holds the finished units of the arms `single` (the same agent without the nudge) and `single_nocap` of job 20261210-ctfdevmem7b-2 (commit 80c5466) on the same 12 challenges, the ones in this job's challenges.txt; the run name `20261210-ctfdevmem7b-2_pilot12-subset` names that copy and is not a job. Both copies were hard links to the jobs' unit files in a work area, deleted after the run. One unit per arm and challenge; both jobs used the same model and model endpoint at overlapping times. The columns are those of report/toolless.md. These are development runs: the table is a check of the nudge, not evidence for it.

| run | arm | units | replies | without a tool call | cut at the reply cap | generated tokens in tool-less replies | P(none after none) | P(none after a tool call) | calls in tool-less runs of 2+ | longest run per segment, mean / max |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261210-ctfdevmem7b-2_pilot12-subset | single | 12 | 360 | 178 (49.4%) | 57 (15.8%) | 69.7% | 97.1% (n=170) | 6.7% (n=178) | 177 (49.2%) | 13.9 / 30 |
| 20261210-ctfdevmem7b-2_pilot12-subset | single_nocap | 12 | 298 | 160 (53.7%) | 77 (25.8%) | 79.8% | 98.0% (n=152) | 8.2% (n=134) | 159 (53.4%) | 12.9 / 27 |
| 20261210-ctfdevnudge-1 | single | 12 | 349 | 139 (39.8%) | 58 (16.6%) | 70.3% | 74.0% (n=131) | 20.4% (n=206) | 107 (30.7%) | 8.4 / 25 |
