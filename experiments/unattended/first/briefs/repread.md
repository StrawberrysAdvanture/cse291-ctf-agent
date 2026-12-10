# Stage repread-__K__ (marker: `__RUN__/markers/repread-__K__.done`)

The pipeline has analysed the first __K__ whole replicate(s) of the held-out run (job __HJ__: 59 held-out challenges, nine arms, 30 model calls per unit in segments of 10, up to 5 replicates run one whole replicate at a time). The bundle is `logs/runs/20261210-ctfheldout-1/` in the clone: its file `REPLICATES` holds __K__, `README.md` lists the contents, `report/`, `memory/`, `figures/` and `digests/` (first-replicate digests only) hold the analysis. The trace archive is added with the final bundle. The run may still be going: these are interim results over whole replicates only.

Do:

1. Read the bundle: `README.md`, `report/summary.md`, `report/summary.vs-retry.md`, `report/factorial.md`, `report/hazard.md`, `report/toolless.md`, `memory/memory_summary.md`, `CHECK.txt`. If `CHECK.txt` does not end with `RESULT: clean`, write the failed marker and stop.
2. Append to `logs/worklog-2026-12-09-autoresearch.md` a section "Held-out run, first __K__ replicate(s)". Keep any section for a smaller number of replicates and add the new one after it. Contents:
   - time now (UTC, and Pacific in parentheses); units done, error and missing per arm (README.md, report/summary.md);
   - a per-arm table: units, solved units and rate with its interval, solves by the form in which the flag was seen (plain, only encoded, unsupported), units with the flag in tool output, calls used per unit, replies without a tool call, repeated tool calls (report/summary.md, report/factorial.md, report/toolless.md);
   - solved challenges per arm by category;
   - the contrasts of `report/factorial.md` for its three outcomes, each with its interval and sign test: record effect, note effect, interaction, each arm against `retry` and against `single`, each memory from other challenges against its base arm;
   - the three tables of `report/hazard.md` in compact form (counts);
   - the memory measures of `memory/memory_summary.md`: redone commands, later segments with no new command, resubmitted rejected flags, size of the carried text against the transcript it replaces, identical notes;
   - three to six sentences on what can and cannot be said at this point, each tied to an interval or a count. Mark the whole section as interim: __K__ of up to 5 replicates.
3. Commit the directory `logs/runs/20261210-ctfheldout-1` and the worklog.
