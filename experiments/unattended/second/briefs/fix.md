# Stage fix (marker: `__RUN__/markers/fix.done`)

Read `__RUN__/verify/findings.md`, written by an independent checker of the report of the second comparison.

If its first line is `VERDICT: PASS` and it lists no HIGH or MEDIUM finding, make no correction and go to the status line below.

Otherwise, for each finding: check it yourself against the bundle `__BUNDLE__/` and the files under `memory/`. If the finding is right, correct the named text in `logs/phase2-second-comparison.md`, `__BUNDLE__/READING.md` or `__RUN__/worklog-section.md`. If it is wrong, leave the text and record why in `__RUN__/verify/fix-notes.md`. A correction changes only what the finding names; do not rewrite sections.

A finding that names a true flag or a host detail in a file under `memory/pool/`: never edit that file. Look whether the two `memory/pool` directories are in a commit of this branch (`git log --oneline -- memory/pool` prints a line if they are). If they are committed, write the failed marker with the file name and stop. If they are not, the report stage left them out as it was told to: record that in `__RUN__/verify/fix-notes.md`, make sure sections 3 and 9 of the report say so, and go on.

The status line. In both cases, replace the line under the title of `logs/phase2-second-comparison.md` that begins with `Status:` (add one there if it is missing) by one line of this form, with the counts from what you did: `Status: checked against the bundle by an independent checker on 2026-12-10 (verdict PASS or FIX_FIRST; N findings corrected, M left unchanged for a stated reason).` A reader of the report learns from this line whether it was checked, so write it only when the corrections are made.

Before committing, run the two checks of the report stage over the files you changed and over `__RUN__/worklog-section.md`; both must print nothing (never print the pattern files or a matching line): `grep -l -a -F -f __RUN__/flags.txt <files>` and `grep -l -a -i -E -f __RUN__/leak.re <files>` (with `-a`, so that a file holding NUL bytes is read and not passed as binary; leave archives and figures out of the file list). The pipeline scans every commit before it pushes, so a host name, user name, machine path or flag in a commit blocks the push even when a later commit removes it.

Then commit the changed repository files with a message that lists the corrections, one per line (or says that the check passed and only the status line changed), and write the marker after the commit.
