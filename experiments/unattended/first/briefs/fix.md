# Stage fix (marker: `__RUN__/markers/fix.done`)

Read `__RUN__/verify/findings.md`, written by an independent checker of the final report.

If its first line is `VERDICT: PASS` and it lists no HIGH or MEDIUM finding, make no correction and go to the status line below.

Otherwise, for each finding: check it yourself against the bundle `logs/runs/20261210-ctfheldout-1/`. If the finding is right, correct the named text in `logs/phase2-report.md`, `logs/runs/20261210-ctfheldout-1/READING.md` or `logs/worklog-2026-12-09-autoresearch.md`. If it is wrong, leave the text and record why in `__RUN__/verify/fix-notes.md`. A correction changes only what the finding names; do not rewrite sections.

The status line. In both cases, replace the line under the title of `logs/phase2-report.md` that begins with `Status:` (add one there if it is missing) by one line of this form, with the counts from what you did: `Status: checked against the bundle by an independent checker on 2026-12-10 (verdict PASS or FIX_FIRST; N findings corrected, M left unchanged for a stated reason).` A reader of the report learns from this line whether it was checked, so write it only when the corrections are made.

Then commit the changed files with a message that lists the corrections, one per line (or says that the check passed and only the status line changed), and write the marker after the commit.
