# Unattended pipeline of the two held-out comparisons

These are the scripts that ran the two held-out comparisons of this branch without a person present, and the briefs given to the LLM agents that read each replicate, labelled failures, wrote the two reports, checked them independently and corrected them. `first/` holds the first coordinator (job 20261210-ctfcoord-1), `second/` the second (job 20261210-ctfsecondcoord-1). Each coordinator ran on the agent box and drove the experiment box (the GPU machine with the model server, the run data and the analysis checkout) over ssh.

They are a record of what ran on 2026-12-10. They are not maintained. The coordinators, their settings, their briefs, the launcher and the GPU release script were compared by checksum with the copies on the machines and are the same. Machine details were replaced by placeholders and nothing else was changed:

- `<user>`: the account name on the machines; `<experiment box>`: the host name of the experiment box.
- `<project dir>`: the project directory on the experiment box (what the scripts call `PX` and pass as `CTF_PROJECT_DIR`).
- `<coordinator dir>`: the directory on the agent box that held the coordinators' repository clones.
- `<run root>`: the directory on the agent box that held the coordinators' run directories.
- `<alert script>`: the script that posted status messages to the operator.
- `<user name>`, `<host name part>`, `<domain>`: the user name, the part common to the machines' host names, and the institution's domain, in the leak-scan pattern and in the sanitizer settings.
- `<mount root 1>`, `<mount root 2>`: the two mount points of the machines' data volumes.

Settings to fill in before any of them could run again:

- `first/coord.env.example`, `second/coord2.env.example`: copy to `coord.env` and `coord2.env` beside the coordinator and fill in. With the placeholders they are not valid shell. `coord.sh` and `coord2.sh` themselves hold no placeholder and pass `bash -n`.
- `second/launch_second.sh` (lines 8 and 38) and `second/prep_checkout.sh` (lines 9, 39 and 47): the project directory, the sanitizer settings and, in `prep_checkout.sh`, the scan pattern. As they are, both fail `bash -n`.
- `second/test_coord2.sh`: passes `bash -n`, but it needs a filled-in `coord2.env` in the directory it is given, and its leak-scan cases plant paths written `<mount root 2>/...` that must be paths the filled-in pattern matches.
- `second/briefs/report.md` and `second/briefs/verify.md`: the sanitizer settings in the command that runs the imitation tool; `first/briefs/COMMON.md` and `second/briefs/COMMON.md`: the mount named in rule 2.

Other files: `release_gpu.sh` stops the model server and its watchdog; `list_flags.py` lists the benchmark's true flags for the leak scan (both ran from `<project dir>/src/`); `agree.py` computes the agreement of the two failure labellers; `launch_second.sh` builds the pooled records from the first job and launches the second job; `test_coord2.sh` with `fakes_watch_job.sh` tests single functions of `coord2.sh` with stand-ins; `prep_checkout.sh` prepared the analysis checkout of the second job and compared the pooled records built by two checkouts; `timing.py` estimated the time one replicate of the second job would take.

## How the agents ran

Every agent ran as `claude -p --model <model> --effort high --dangerously-skip-permissions --output-format json` under `timeout`, in the coordinator's repository clone, with `briefs/COMMON.md` followed by the stage's brief on standard input (the coordinator fills in `__RUN__`, `__PX__` and the other `__..__` fields). The model is the one named in the env example files: `MODEL` (claude-opus-5-5) for every stage except the second failure labeller, which ran on `MODEL_LIGHT` (claude-sonnet-5-5), and `FALLBACK_MODEL` (claude-sonnet-5-5) for the second and third attempts of a stage. An agent's commit ends with a `Co-Authored-By` line that names its model; the commits the second coordinator makes itself carry one too.

## First coordinator (`first/coord.sh`), in order

1. Setup: clone of branch `autoresearch`, the list of true flags built on the experiment box. No commit.
2. `devread` (`briefs/devread.md`): checks and finishes the reading of the development run; commits that READING.md, the labels README if changed, and the methods draft. Push.
3. For each replicate k from 1 to 5, once it is whole (531 units) and before the cutoff: the bundle of the first k replicates is built and scanned on the experiment box and copied into the clone, without the trace archive. No agent, no commit.
4. After replicate 1: `labelA` and `labelB` (`briefs/labelA.md`, `briefs/labelB.md`) label the failures of the first replicate, independently and at the same time, on 12 and on 4 challenges. They write files in the run directory and commit nothing.
5. `repread-k` (`briefs/repread.md`): adds the interim worklog section for k replicates; commits the bundle directory and the worklog. Push.
6. Final bundle with the trace archive; the labels and their agreement (`agree.py`) are copied into it.
7. `report` (`briefs/report.md`): writes the report with its status line, the secondary contrasts, the bundle's READING.md, the worklog section and the guide entry; commits these with the bundle, and the contrast script and its test if they ran. Push.
8. `verify` (`briefs/verify.md`): independent check; writes its findings outside the repository; no commit.
9. `fix` (`briefs/fix.md`), only after `verify` succeeded: corrects what the findings name and replaces the status line; commits the changed files. Push.
10. After the held-out job has ended (waited for until the hard end; otherwise the GPU is kept): `release_gpu.sh` on the experiment box, then a hand-off file in the run directory.

## Second coordinator (`second/coord2.sh`), in order

1. Setup: clone of branch `autoresearch-round2`, the flag list, and the scan pattern as a file for the agents' own check. No commit.
2. Launch: waits for the first held-out job to end (not past the launch deadline), runs `launch_second.sh` on the experiment box, then a first-progress gate (the job reached the model server, its session lives, no plan error).
3. Watch: notes each whole replicate (413 units). The runner is interrupted at the stop time, or earlier, at the moment a replicate becomes whole, if the next one could not be whole by the stop time; the next replicate's duration is taken as the smaller of the last replicate's and the mean so far. The stop and its reason are written to `context/stop.txt`.
4. GPU release (`release_gpu.sh`), then the bundle of the whole replicates, the two pooled records and the list of challenges no source unit solved, copied into the clone (one retry). No commit.
5. `report` (`briefs/report.md`): computes the imitation measure on the experiment box, writes the report with its status line, the bundle's READING.md and a worklog section kept outside the repository, and scans for flags and host details before it commits; commits the report, the bundle, the pooled records and, if it ran, the imitation tool and its test. If the stage fails, the coordinator commits the bundle and the pooled records alone, leaving out any directory the scan matches. Push of the code branch.
6. `verify` (`briefs/verify.md`): independent check that also runs the imitation tool again and compares checksums; writes its findings outside the repository; no commit.
7. `fix` (`briefs/fix.md`), only after `verify` succeeded: corrections and the status line; commits the changed files. Push of the code branch.
8. Merge: waits for the first coordinator (not past the merge deadline). The code branch is merged into `autoresearch` only when the report is committed, `fix` has its marker, and the first coordinator has finished; the worklog section is then appended and committed, and `autoresearch` is pushed. Otherwise only the code branch is pushed. A merge conflict aborts the merge and nothing is pushed to `autoresearch`.
9. A last GPU release try, then a hand-off file.

## Safeguards

- A stage counts only when its marker file exists; an agent that ends without it is run again, and after the last attempt the stage is reported as failed.
- Before every push the scan reads the branch for host details and for the benchmark's true flags and blocks the push on a match; a push is also blocked when the remote branch has moved, and nothing is forced. The second coordinator reads every commit of the range, every byte (`grep -a`). The first reads the files the range adds or changes as they are at the head of the branch, and its `grep -I` skips a file it takes for binary.
- The report carries a status line saying that it is not yet checked until an independent check and its corrections are done.
- The second report is merged into `autoresearch` only after that check.

## Left out

- One-off helpers used to install, swap, test, rehearse and watch the coordinators and to check the pooled records, and the working directories in which the two analysis scripts were written.
- Earlier revisions of the second coordinator, replaced before any stage ran under them, and earlier revisions of some briefs, replaced on the machines by the versions here.
- The private project log that the agents were given as context. The two analysis scripts the report stages were given beside it reach the repository separately.
