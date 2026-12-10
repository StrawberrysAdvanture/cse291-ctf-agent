#!/usr/bin/env bash
# Tests of coord2.sh with stand-ins for the clock, the experiment box, the alerts and the remote.
# Nothing outside a temporary directory is touched, no ssh is made, nothing is pushed anywhere
# but to a repository inside that directory.
#   test_coord2.sh <directory holding coord2.sh and coord2.env>
# Each case sources coord2.sh with COORD2_LIB=1 (its main does not run), replaces what reaches
# outside, calls one function, and compares what it printed.
set -u
unset COORD2_LIB
SRC=$(cd "$1" && pwd)
HERE=$(cd "$(dirname "$0")" && pwd)
fail=0
ok()  { echo "ok    $*"; }
bad() { echo "FAIL  $*"; fail=1; }
fresh() { T=$(mktemp -d); cp "$SRC/coord2.sh" "$SRC/coord2.env" "$T/"; }
# run <shell text>: runs the text after coord2.sh has been sourced from the temporary directory
run() { COORD2_LIB=1 bash -c '. "$0"; '"$1" "$T/coord2.sh" > "$T/out.txt" 2>&1; }
expect() {   # expect <name> <pattern that must be there> [pattern that must not be there]
  if grep -q -E -- "$2" "$T/out.txt" && { [ -z "${3:-}" ] || ! grep -q -E -- "$3" "$T/out.txt"; }; then
    ok "$1: $(grep -E -- "$2" "$T/out.txt" | head -1 | cut -c1-105)"
  else
    bad "$1: wanted '$2'${3:+, not '$3'}"; sed 's/^/        /' "$T/out.txt" | head -30
  fi
}
G="git -c user.name=test -c user.email=test@example.invalid"

echo "== watch_job: when the job is stopped (launch 09:16 UTC, stop time 14:30 UTC, five replicates at most)"
schedule() {   # schedule <name> <minutes of replicates 1..5> <whole replicates expected> <pattern> [environment]
  fresh
  COORD2_LIB=1 BOUNDS="$2" env ${5:-} bash -c '. "$0"; . "$1"; watch_job; echo "WATCH_RC $?"; echo "WHOLE_AT_RETURN $(whole_reps)"' \
      "$T/coord2.sh" "$HERE/fakes_watch_job.sh" > "$T/out.txt" 2>&1
  if [ "$(sed -n 's/^WHOLE_AT_RETURN //p' "$T/out.txt")" = "$3" ]; then expect "$1 ($3 whole)" "$4"
  else bad "$1: whole replicates at return are not $3"; sed 's/^/        /' "$T/out.txt" | tail -12; fi
  rm -rf "$T"
}
schedule "68 minutes per replicate"  "68 136 204 272 340"  4 "replicate 5 could not be whole by the stop time: interrupting"
schedule "60 minutes per replicate"  "60 120 180 240 300"  5 "the second job has ended"
schedule "80 minutes per replicate"  "80 160 240 320 400"  3 "replicate 4 could not be whole by the stop time: interrupting"
schedule "75 minutes per replicate"  "75 150 225 300 375"  4 "replicate 5 could not be whole by the stop time: interrupting"
schedule "slows after replicate 3"   "60 120 180 320 400"  3 "stop time reached: interrupting"
schedule "no replicate by the stop"  "400 800 1200 1600 2000" 0 "stop time reached: interrupting"
schedule "exactly on the stop time"  "78 156 234 314 392"  4 "replicate 5 could not be whole by the stop time: interrupting"
# the mean (80 minutes at replicate 3) would stop the job at 13:16; the last replicate took 70 and the fourth fits
schedule "a slow first replicate does not cost the fourth" "100 170 240 310 380" 4 "14:26:00Z replicate 5 could not be whole by the stop time: interrupting"
schedule "the box never answers the session poll" "68 136 204 272 340" 4 "replicate 5 could not be whole by the stop time: interrupting" "JOB_STATE=unknown"
schedule "the session is gone, no JOB line" "400 800 1200 1600 2000" 0 "09:18:00Z the second job's session is gone without a JOB line" "JOB_STATE=no"
schedule "a yes between two no answers starts the count again" "60 120 180 240 300" 5 "the second job has ended" "STATE_SEQ=no_no_yes"
schedule "two interrupt calls get no answer" "80 160 240 320 400" 3 "13:17:00Z replicate 4 could not be whole by the stop time: interrupting the runner: signal sent to 4242" "INT_FAILS=2"
schedule "the job ignores the first interrupt" "80 160 240 320 400" 3 "no JOB line 10 minutes after the interrupt; sending it again: signal sent to 4242" "INT_NEEDED=2"
# a restart at 13:16 with replicate 3 whole since 12:16: the start itself must not count as a replicate boundary
schedule "a restart of the coordinator in the middle" "60 120 180 250 400" 4 "14:30:00Z stop time reached: interrupting" "CLOCK0=240 MARKS=60_120_180"
schedule "the count of replicates never gets an answer" "60 120 180 240 300" "none" "WATCH_RC 1" "NO_ANSWER=1"

echo "== job_state, launch, released: single functions"
fresh
run 'for ANSWER in yes no "" garbage; do box() { [ -n "$ANSWER" ] && echo "$ANSWER"; }; echo "STATE[$ANSWER]=$(job_state)"; done'
expect "an empty answer is unknown, not no" "STATE\[\]=unknown" "STATE\[\]=no"
expect "yes stays yes" "STATE\[yes\]=yes"
expect "no stays no" "STATE\[no\]=no"
expect "anything else is unknown" "STATE\[garbage\]=unknown"
run 'say() { echo "$*"; }; job_state() { echo yes; }; box() { echo "BOX_CALLED $*"; }; launch; echo "LAUNCH_RC $?"'
expect "an existing session is taken as launched, the launcher is not called" "LAUNCH_RC 0" "BOX_CALLED"
run 'say() { echo "$*"; }; job_state() { echo no; }; box() { echo "LAUNCHED stand-in"; }; launch; echo "LAUNCH_RC $?"'
expect "without a session the launcher is called" "launch: LAUNCHED stand-in"
run 'yn() { if released; then echo "$1 released"; else echo "$1 not released"; fi; }
  echo "RELEASE_REFUSED 3 solver processes" > "$RUN/full/release_gpu.log"; yn A; echo "RELEASE_DONE x" > "$RUN/full/release_gpu.log"; yn B; rm "$RUN/full/release_gpu.log"; yn C'
expect "a refused release does not count as released" "^A not released$"
expect "a finished release counts" "^B released$"
expect "no release log does not count" "^C not released$"
rm -rf "$T"

echo "== first_progress: the gate after the launch"
gate() {   # gate <name> <environment> <pattern>
  fresh
  COORD2_LIB=1 env $2 bash -c '. "$0"
    sleep() { :; }; say() { echo "$*"; }; job_state() { echo "${JOB_STATE:-yes}"; }
    box() {
      local k; k=$(cat "$RUN/calls" 2>/dev/null || echo 0); k=$((k+1)); echo "$k" > "$RUN/calls"
      case "$*" in
        *"grep -c -E"*PLAN_ERROR*) [ "$k" -le "${EMPTY_FIRST:-0}" ] && return 0; echo "${ERRORS:-0}";;
        *"grep -m1 -E"*PLAN_ERROR*) echo "ERROR: stand-in plan error";;
        *"endpoint ok"*) echo "${ENDPOINT_OK:-1}";;
      esac
    }
    first_progress; echo "GATE_RC $? after $(cat "$RUN/calls") calls"' "$T/coord2.sh" > "$T/out.txt" 2>&1
  expect "$1" "$3"; rm -rf "$T"
}
gate "passes at once"                          "X=1"            "GATE_RC 0 after 2 calls"
gate "six polls without an answer, then passes" "EMPTY_FIRST=6"  "GATE_RC 0 after 8 calls"
gate "a plan error fails it"                   "ERRORS=1"       "GATE_RC 1"
gate "no endpoint line fails it after 45 polls" "ENDPOINT_OK=0"  "GATE_RC 1 after 90 calls"
gate "session state unknown never passes"      "JOB_STATE=unknown" "GATE_RC 1 after 90 calls"

echo "== leak_scan and guarded_push on a scratch repository"
fresh
(
  cd "$T" && git init -q --bare remote.git && git clone -q remote.git clone 2>/dev/null && cd clone
  git checkout -q -b main
  echo base > a.txt; $G add a.txt; $G commit -q -m base; $G push -q origin main
  echo "the file is under <mount root 2>/somewhere" > notes.md; $G add notes.md; $G commit -q -m "adds a machine path"
  echo "the file is on the experiment box" > notes.md; $G add notes.md; $G commit -q -m "removes it"
  echo "<mount root 2>/inside-an-archive" > traces.tar.xz; $G add traces.tar.xz; $G commit -q -m "an archive, not scanned"
) > /dev/null 2>&1
A=$(git -C "$T/clone" log --format=%h --grep='adds a machine path' | head -1)
PRE='REPO=$RUN/clone; MAIN_BRANCH=main; CODE_BRANCH=main; printf "%s\n" "flag{planted_for_the_test}" > "$RUN/flags.txt"; alert() { :; }; say() { echo "$*"; }; '
run "$PRE"'echo "HITS[$(leak_scan origin/main..main)]"'
expect "a path that a later commit removed is found in its commit" "HITS\[$A:notes.md \]" "traces"
run "$PRE"'guarded_push main; echo "PUSH_RC $?"; echo "REMOTE $(git -C "$REPO" ls-remote origin main | cut -c1-7) LOCAL $(git -C "$REPO" rev-parse --short=7 main)"'
expect "the push of that branch is blocked" "PUSH_BLOCKED main: leak scan hit in: $A:notes.md" "pushed main"
( cd "$T/clone" && git checkout -q -b clean origin/main && echo fine > b.txt && $G add b.txt && $G commit -q -m "a clean commit" ) > /dev/null 2>&1
run "$PRE"'echo "HITS[$(leak_scan origin/main..clean)]"; guarded_push clean; echo "REMOTE_HAS_CLEAN $(git -C "$REPO" ls-remote origin clean | wc -l)"'
expect "a clean branch has no hit and is pushed" "REMOTE_HAS_CLEAN 1" "PUSH_BLOCKED"
( cd "$T/clone" && git checkout -q -b flagged origin/main && echo "it printed flag{planted_for_the_test} at the end" > c.txt && $G add c.txt && $G commit -q -m "a flag" ) > /dev/null 2>&1
run "$PRE"'guarded_push flagged; echo "REMOTE_HAS_FLAGGED $(git -C "$REPO" ls-remote origin flagged | wc -l)"'
expect "a true flag blocks the push" "REMOTE_HAS_FLAGGED 0" "pushed flagged"
# a file that keeps tool output can hold NUL bytes; grep takes it for binary unless told to read it
( cd "$T/clone" && git checkout -q -b nulflag origin/main && printf 'tool output \000\001 then flag{planted_for_the_test}\n' > d.md && $G add d.md && $G commit -q -m "a flag in a file with a NUL byte" ) > /dev/null 2>&1
N1=$(git -C "$T/clone" log --format=%h -1 nulflag)
run "$PRE"'echo "HITS[$(leak_scan origin/main..nulflag)]"; guarded_push nulflag; echo "REMOTE_HAS_NULFLAG $(git -C "$REPO" ls-remote origin nulflag | wc -l)"'
expect "a flag in a file with NUL bytes is found, in the tree and in its commit" "HITS\[d.md $N1:d.md \]"
expect "and it blocks the push" "REMOTE_HAS_NULFLAG 0" "pushed nulflag"
( cd "$T/clone" && git checkout -q -b nulpath origin/main && printf 'bytes \000 and a path under <mount root 2>/x\n' > e.md && $G add e.md && $G commit -q -m "a machine path in a file with a NUL byte" ) > /dev/null 2>&1
run "$PRE"'echo "HITS[$(leak_scan origin/main..nulpath)]"'
expect "a machine path in a file with NUL bytes is found" "HITS\[e.md [0-9a-f]+:e.md \]"
( cd "$T/clone" && git checkout -q -b nulclean origin/main && printf 'bytes \000\377\001 and nothing else\n' > f.md && echo "flag{planted_for_the_test}" > fig.png && $G add f.md fig.png && $G commit -q -m "NUL bytes without a hit, and a figure" ) > /dev/null 2>&1
run "$PRE"'echo "HITS[$(leak_scan origin/main..nulclean)]"; guarded_push nulclean; echo "REMOTE_HAS_NULCLEAN $(git -C "$REPO" ls-remote origin nulclean | wc -l)"'
expect "NUL bytes alone are no hit, a figure is not scanned, the branch is pushed" "REMOTE_HAS_NULCLEAN 1" "PUSH_BLOCKED"
rm -rf "$T"

echo "== commit_bundle_alone: what goes into the commit when no report was written"
bundle() {   # bundle <name> <setup shell text run in the clone> <pattern> [pattern that must not be there]
  fresh
  ( cd "$T" && git init -q clone && cd clone && git checkout -q -b autoresearch-round2 && echo x > x.txt && $G add x.txt && $G commit -q -m base
    mkdir -p logs/runs/20261210-ctfsecond-1/report memory/pool/heldout_first_run memory/pool/heldout_first_run_history
    echo 3 > logs/runs/20261210-ctfsecond-1/REPLICATES; echo "arm,solved" > logs/runs/20261210-ctfsecond-1/report/units.csv
    echo "what earlier attempts found" > memory/pool/heldout_first_run/chal-a.md; echo "the same with failures" > memory/pool/heldout_first_run_history/chal-a.md
    eval "$2" ) > /dev/null 2>&1
  run 'REPO=$RUN/clone; export GIT_AUTHOR_NAME=test GIT_AUTHOR_EMAIL=test@example.invalid GIT_COMMITTER_NAME=test GIT_COMMITTER_EMAIL=test@example.invalid
    printf "%s\n" "flag{planted_for_the_test}" > "$RUN/flags.txt"; alert() { :; }; say() { echo "$*"; }
    commit_bundle_alone; echo "COMMIT_RC $?"; echo "IN_COMMIT[$(git -C "$REPO" show --name-only --format= HEAD | sort | tr "\n" " ")]"; echo "SUBJECT $(git -C "$REPO" log -1 --format=%s)"'
  expect "$1" "$3" "${4:-}"; rm -rf "$T"
}
bundle "clean bundle and records are committed" ':' "IN_COMMIT\[logs/runs/20261210-ctfsecond-1/REPLICATES logs/runs/20261210-ctfsecond-1/report/units.csv memory/pool/heldout_first_run/chal-a.md memory/pool/heldout_first_run_history/chal-a.md \]"
bundle "a record with a machine path keeps its directory out" 'echo "see <mount root 2>/somewhere" >> memory/pool/heldout_first_run_history/chal-a.md' "NOT_COMMITTED memory/pool/heldout_first_run_history" "IN_COMMIT.*heldout_first_run_history"
bundle "a record with a true flag keeps its directory out" 'echo "it printed flag{planted_for_the_test}" >> memory/pool/heldout_first_run/chal-a.md' "IN_COMMIT\[logs/runs/20261210-ctfsecond-1/REPLICATES logs/runs/20261210-ctfsecond-1/report/units.csv memory/pool/heldout_first_run_history/chal-a.md \]"
bundle "a record with NUL bytes and a true flag keeps its directory out" 'printf "bytes \000 and flag{planted_for_the_test}\n" >> memory/pool/heldout_first_run/chal-a.md' "NOT_COMMITTED memory/pool/heldout_first_run:" "IN_COMMIT.*heldout_first_run/chal-a.md"
bundle "a record with NUL bytes and a machine path keeps its directory out" 'printf "bytes \000 under <mount root 2>/x\n" >> memory/pool/heldout_first_run_history/chal-a.md' "NOT_COMMITTED memory/pool/heldout_first_run_history" "IN_COMMIT.*heldout_first_run_history"
bundle "records with NUL bytes and no hit are committed; an archive and a figure are not scanned" 'printf "bytes \000\001 only\n" >> memory/pool/heldout_first_run/chal-a.md; mkdir -p logs/runs/20261210-ctfsecond-1/figures; echo "<mount root 2>/in-an-archive" > logs/runs/20261210-ctfsecond-1/traces.tar.xz; echo "flag{planted_for_the_test}" > logs/runs/20261210-ctfsecond-1/figures/a.png' "IN_COMMIT\[.*logs/runs/20261210-ctfsecond-1/traces.tar.xz memory/pool/heldout_first_run/chal-a.md memory/pool/heldout_first_run_history/chal-a.md \]" "NOT_COMMITTED"
bundle "what a failed agent left staged stays out" 'mkdir -p logs && echo "half a report" > logs/phase2-second-comparison.md && git add logs/phase2-second-comparison.md' "SUBJECT Bundle of the second held-out comparison" "IN_COMMIT.*phase2-second-comparison"

echo "== bundle_with_retry: a failed bundle step is tried once more"
retry() {   # retry <name> <number of failing calls of build_bundle> <pattern> [pattern that must not be there]
  fresh
  FAILS=$2 COORD2_LIB=1 bash -c '. "$0"
    sleep() { echo "SLEPT $1"; }; say() { echo "$*"; }
    build_bundle() { local k; k=$(cat "$RUN/calls" 2>/dev/null || echo 0); k=$((k+1)); echo "$k" > "$RUN/calls"; echo "BUILD call $k for n=$1"; [ "$k" -gt "$FAILS" ]; }
    if bundle_with_retry 3; then echo "BUNDLE_RC 0 after $(cat "$RUN/calls") calls"; else echo "BUNDLE_RC 1 after $(cat "$RUN/calls") calls"; fi' "$T/coord2.sh" > "$T/out.txt" 2>&1
  expect "$1" "$3" "${4:-}"; rm -rf "$T"
}
retry "a bundle that works is built once"            0 "BUNDLE_RC 0 after 1 calls" "SLEPT"
retry "a bundle that fails once is built again"       1 "BUNDLE_RC 0 after 2 calls"
retry "the second try comes after a pause"            1 "SLEPT 180"
retry "a bundle that fails twice is reported failed"  2 "BUNDLE_RC 1 after 2 calls"

echo "== finish_branches: what is merged"
decide() {   # decide <name> <setup shell text> <pattern> [pattern that must not be there]
  fresh
  ( cd "$T" && git init -q clone && cd clone && git checkout -q -b autoresearch-round2 \
    && echo x > x.txt && $G add x.txt && $G commit -q -m base ) > /dev/null 2>&1
  run 'REPO=$RUN/clone; alert() { :; }; say() { echo "$*"; }; merge_and_push() { echo "CALLED merge_and_push"; }; guarded_push() { echo "CALLED guarded_push $1"; }; first_coordinator_done() { [ "${FIRST_DONE:-1}" = 1 ]; }
    report() { mkdir -p "$REPO/logs" && echo r > "$REPO/logs/phase2-second-comparison.md" && git -C "$REPO" add logs && git -C "$REPO" -c user.name=test -c user.email=test@example.invalid commit -q -m report; }
    '"$2"'; finish_branches'
  expect "$1" "$3" "${4:-}"; rm -rf "$T"
}
decide "no report marker"                    ':'                                                    "NOT_MERGED there is no committed report" "CALLED merge_and_push"
decide "marker but the report is not committed" 'touch "$M/report.done"'                              "NOT_MERGED there is no committed report" "CALLED merge_and_push"
decide "report, but the check did not finish" 'report; touch "$M/report.done"; mkdir -p "$RUN/verify"; echo "VERDICT: FIX_FIRST" > "$RUN/verify/findings.md"' "NOT_MERGED the check of the report did not run to its end \(its first line: VERDICT: FIX_FIRST\)" "CALLED merge_and_push"
decide "checked, first coordinator still runs" 'report; touch "$M/report.done" "$M/fix.done"; FIRST_DONE=0' "NOT_MERGED the first coordinator has not finished" "CALLED merge_and_push"
decide "checked and the first coordinator is done" 'report; touch "$M/report.done" "$M/fix.done"'     "CALLED merge_and_push" "NOT_MERGED"

[ $fail = 0 ] && echo "ALL_OK" || echo "SOME_FAILED"
exit $fail
