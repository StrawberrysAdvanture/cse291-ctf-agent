#!/usr/bin/env bash
# Coordinator of the second held-out comparison of the CSE 291 CTF experiments
# (job 20261210-ctfsecondcoord-1). It runs on the agent box, drives the experiment box over ssh,
# and starts one `claude -p` agent per stage with a brief from briefs/. All waiting happens here
# in bash, never inside an agent. A stage counts as done only when its marker file exists.
# It never touches the first coordinator's clone or run directory, and it pushes to the branch
# autoresearch only after the first coordinator has finished, and only a report whose check ran
# to its end; if the first coordinator still runs at the merge deadline, nothing is merged.
# usage: coord2.sh [--dry]    --dry: go through the steps, launch nothing, start no agent, push nothing
set -u
RUN=$(cd "$(dirname "$0")" && pwd)
. "$RUN/coord2.env"
export PATH="$HOME/.local/bin:$PATH"
DRY=0; [ "${1:-}" = "--dry" ] && DRY=1
LOG=$RUN/coord2.log
M=$RUN/markers
mkdir -p "$M" "$RUN/agents" "$RUN/full" "$RUN/verify" "$RUN/context"

say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
now() { date -u +%s; }
ts() { date -u -d "$1" +%s; }
# ServerAlive ends a call whose connection dropped silently after two minutes instead of hours.
SSH_OPTS="-o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=30 -o ServerAliveCountMax=4"
box() { ssh -n $SSH_OPTS "$BOX" "$@" 2>/dev/null; }
alert() {
  local flag=()
  if [ "${1:-}" = "--ping" ]; then flag=(--ping); shift; fi
  if [ $DRY = 1 ]; then say "DRY alert: $*"; return 0; fi
  if [ -x "$ALERT" ]; then
    "$ALERT" "${flag[@]}" "ctf291 second coordinator: $*" >/dev/null 2>&1 < /dev/null || echo "$(date -u +%FT%TZ) alert not sent (rc=$?): $*" >> "$LOG"
  fi
  return 0
}

first_job_ended() { [ "$(box "grep -c -E '^JOB_(DONE|FAIL)' $PX/am-runs/$HJ1/run.log" | tail -1)" = "1" ]; }
job_ended() { [ "$(box "grep -c -E '^JOB_(DONE|FAIL)' $PX/am-runs/$SJ/run.log" | tail -1)" = "1" ]; }
# job_state: yes while the job's session or its runner process exists, no when neither does,
# unknown when the experiment box did not answer. A call that got no answer says nothing about
# the job: only "no" counts towards the job being gone.
job_state() {
  local a
  a=$(box "if tmux has-session -t '=am-$SJ' 2>/dev/null || pgrep -u \$(id -u) -f '[e]xperiments.run_matrix --plan $PX/am-runs/$SJ/plan.yaml' >/dev/null; then echo yes; else echo no; fi" | tail -1)
  case "$a" in yes|no) echo "$a";; *) echo unknown;; esac
}
rep_count() { box "ls $PX/am-runs/$SJ/out/units/*/*/a$(( $1 - 1 ))/unit.json 2>/dev/null | wc -l" | tail -1; }
units_done() { box "grep -c -E '^\[[0-9]+/' $PX/am-runs/$SJ/run.log 2>/dev/null" | tail -1; }
whole_reps() {
  local k c n=0
  for k in $(seq 1 "$MAX_REP"); do
    c=$(rep_count "$k")
    case "$c" in ''|*[!0-9]*) echo "none"; return 1;; esac
    if [ "$c" -ge "$PER_REP" ]; then n=$k; else break; fi
  done
  echo "$n"
}

setup_clone() {
  if [ ! -d "$REPO/.git" ]; then
    mkdir -p "$(dirname "$REPO")" || return 1
    git clone -q --branch "$CODE_BRANCH" "$REMOTE" "$REPO" || return 1
  fi
  git -C "$REPO" fetch -q origin || return 1
  git -C "$REPO" checkout -q "$CODE_BRANCH" || return 1
  git -C "$REPO" merge -q --ff-only "origin/$CODE_BRANCH" || return 1
  GIT_AUTHOR_NAME=$(git -C "$REPO" log -1 --format=%an "origin/$MAIN_BRANCH")
  GIT_AUTHOR_EMAIL=$(git -C "$REPO" log -1 --format=%ae "origin/$MAIN_BRANCH")
  GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME
  GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL
  export GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL
  [ -n "$GIT_AUTHOR_NAME" ] && [ -n "$GIT_AUTHOR_EMAIL" ]
}

fetch_flags() {
  if [ ! -s "$RUN/flags.txt" ]; then
    ( umask 077; box "nice -n 5 $PX/tools/harness-env/bin/python $PX/src/list_flags.py $PX/bench/NYU_CTF_Bench" > "$RUN/flags.txt" )
  fi
  [ "$(wc -l < "$RUN/flags.txt")" -ge 200 ]
}

# leak_scan <rev range>: text files that hold a host detail or a true flag, in the working tree
# for the files the range changes, and in every commit of the range as committed (a line that a
# later commit removed would still be pushed with the history). Prints up to five names; a name
# from a single commit is "<commit>:<file>". Every byte of a file is read (grep -a): a pooled
# record or a digest keeps tool output and can hold NUL bytes, and grep would otherwise take such
# a file for binary and pass it unread (12 of the 59 pooled records of each kind hold some).
# Archives and figures are left out by name.
leak_scan() {
  local tmp=$RUN/full/scan.$$ c f
  {
    ( cd "$REPO" && git diff --name-only --no-renames --diff-filter=AM "$1" | while IFS= read -r f; do
        [ -f "$f" ] || continue
        case "$f" in *.xz|*.xz.part*|*.png) continue;; esac
        if grep -q -a -i -E "$LEAK_RE" "$f" || grep -q -a -F -f "$RUN/flags.txt" "$f"; then echo "$f"; fi
      done )
    git -C "$REPO" rev-list --no-merges "$1" | while IFS= read -r c; do
      git -C "$REPO" diff-tree --no-commit-id --name-only -r --no-renames --diff-filter=AM "$c" | while IFS= read -r f; do
        case "$f" in *.xz|*.xz.part*|*.png) continue;; esac
        git -C "$REPO" show "$c:$f" > "$tmp" 2>/dev/null || continue
        if grep -q -a -i -E "$LEAK_RE" "$tmp" || grep -q -a -F -f "$RUN/flags.txt" "$tmp"; then echo "$(git -C "$REPO" rev-parse --short "$c"):$f"; fi
      done
    done
  } | head -5 | tr '\n' ' '
  rm -f "$tmp"
}

# Push one branch when it is ahead of its remote, the remote has not moved, and the scan is clean.
guarded_push() {
  local br=$1 ahead behind hits
  git -C "$REPO" fetch -q origin || { say "PUSH_SKIPPED fetch failed ($br)"; return 1; }
  if git -C "$REPO" rev-parse -q --verify "origin/$br" >/dev/null; then
    ahead=$(git -C "$REPO" rev-list --count "origin/$br..$br")
    behind=$(git -C "$REPO" rev-list --count "$br..origin/$br")
    hits=$(leak_scan "origin/$br..$br")
  else
    ahead=new; behind=0; hits=$(leak_scan "origin/$MAIN_BRANCH..$br")
  fi
  if [ "$ahead" = 0 ]; then say "push $br: nothing new"; return 0; fi
  if [ "$behind" != 0 ]; then say "PUSH_BLOCKED $br: the remote branch moved ($behind commits); not forcing"; return 1; fi
  if [ -n "$hits" ]; then say "PUSH_BLOCKED $br: leak scan hit in: $hits"; alert --ping "push blocked by the leak scan"; return 1; fi
  if [ $DRY = 1 ]; then say "DRY push of $br ($ahead commits)"; return 0; fi
  if git -C "$REPO" push -q origin "$br"; then
    say "pushed $br ($ahead commits), head $(git -C "$REPO" rev-parse --short "$br")"
  else
    say "PUSH_FAILED $br"; alert --ping "push of $br failed"; return 1
  fi
}

model_name() { case "$1" in *opus-5-5*) echo "Claude Opus 5.5";; *sonnet-5-5*) echo "Claude Sonnet 5.5";; *) echo "Claude";; esac; }

# run_agent <stage> <model> <timeout seconds> [attempts]: brief = briefs/COMMON.md + briefs/<stage>.md
run_agent() {
  local stage=$1 model=$2 tmo=$3 tries=${4:-2}
  local brief=$RUN/agents/$stage.brief.md attempt=1 rc t0 dur
  [ -f "$M/$stage.done" ] && { say "agent $stage: marker exists, skipped"; return 0; }
  [ -f "$RUN/briefs/$stage.md" ] || { say "STAGE_FAILED $stage: no brief"; return 1; }
  if [ $DRY = 1 ]; then say "DRY agent $stage model=$model timeout=$tmo"; return 0; fi
  while [ $attempt -le "$tries" ]; do
    rm -f "$M/$stage.failed"
    cat "$RUN/briefs/COMMON.md" "$RUN/briefs/$stage.md" | sed -e "s#__RUN__#$RUN#g" -e "s#__REPO__#$REPO#g" \
        -e "s#__BOX__#$BOX#g" -e "s#__PX__#$PX#g" -e "s#__ACOMMIT__#$ACOMMIT#g" -e "s#__SJ__#$SJ#g" -e "s#__HJ1__#$HJ1#g" \
        -e "s#__N__#${N:-0}#g" -e "s#__CODE_BRANCH__#$CODE_BRANCH#g" -e "s#__BUNDLE__#$BUNDLE_DIR#g" \
        -e "s#__MODEL_NAME__#$(model_name "$model")#g" > "$brief"
    say "agent $stage start attempt=$attempt model=$model"
    t0=$(now)
    ( cd "$REPO" && timeout -k 120 "$tmo" claude -p --model "$model" --effort high --dangerously-skip-permissions --output-format json \
        < "$brief" > "$RUN/agents/$stage.a$attempt.json" 2> "$RUN/agents/$stage.a$attempt.err" )
    rc=$?
    dur=$(( $(now) - t0 ))
    say "agent $stage end attempt=$attempt rc=$rc seconds=$dur marker=$([ -f "$M/$stage.done" ] && echo yes || echo no)"
    [ -f "$M/$stage.done" ] && return 0
    attempt=$((attempt+1))
    model=$FALLBACK_MODEL
    if [ "$dur" -lt 180 ]; then sleep 600; else sleep 60; fi    # a quick failure is usually a limit or a login problem
  done
  say "STAGE_FAILED $stage: no marker after $tries attempts"
  alert --ping "stage $stage failed"
  return 1
}

launch() {
  local out
  if [ $DRY = 1 ]; then say "DRY launch $SJ from wt/$RUN_COMMIT"; return 0; fi
  # An earlier call may have started the job without its answer reaching this box; a second
  # call would then be refused although the job runs. The first-progress gate decides after this.
  if [ "$(job_state)" = yes ]; then say "launch: the session of $SJ exists already; taken as launched"; return 0; fi
  out=$(box "bash $PX/src/launch_second.sh $RUN_COMMIT $SJ $MAX_REP $CONC $HJ1" | tail -1)
  say "launch: ${out:-no answer from the experiment box}"
  case "$out" in LAUNCHED*) return 0;; esac
  return 1
}

# First-progress gate: the job must reach the model server and stay alive, and must not report
# a plan error. A poll that gets no answer from the experiment box decides nothing and is repeated.
first_progress() {
  local i e
  for i in $(seq 1 45); do
    sleep 20
    e=$(box "grep -c -E 'PLAN_ERROR|^ERROR:' $PX/am-runs/$SJ/run.log 2>/dev/null" | tail -1)
    case "$e" in ''|*[!0-9]*) continue;; esac
    if [ "$e" -gt 0 ]; then
      say "the job reported: $(box "grep -m1 -E 'PLAN_ERROR|^ERROR:' $PX/am-runs/$SJ/run.log" | tail -1 | cut -c1-200)"; return 1
    fi
    if [ "$(box "grep -c 'endpoint ok' $PX/am-runs/$SJ/run.log 2>/dev/null" | tail -1)" = "1" ] && [ "$(job_state)" = yes ]; then return 0; fi
  done
  return 1
}

# Send SIGINT to the job's runner, by process id, and repeat until the experiment box has
# answered. Only the runner gets the signal: it ends its solvers, and box_run.sh then scores
# what is there and writes the JOB line. The bracket keeps pgrep off its own command line.
interrupt_runner() {
  local i a
  for i in $(seq 1 10); do
    a=$(box "p=\$(pgrep -u \$(id -u) -f '[e]xperiments.run_matrix --plan $PX/am-runs/$SJ/plan.yaml' | head -1); if [ -n \"\$p\" ]; then kill -INT \$p && echo \"signal sent to \$p\"; else echo 'no runner process found'; fi" | tail -1)
    case "$a" in "signal sent"*|"no runner process found") echo "$a"; return 0;; esac
    sleep 30
  done
  echo "no answer from the experiment box in 10 tries"
  return 1
}

build_bundle() {
  local n=$1 last
  if [ $DRY = 1 ]; then say "DRY build_bundle n=$n"; return 0; fi
  box "cd $PX/wt/$ACOMMIT && export CTF_PROJECT_DIR=$PX TMPDIR=$PX/cache/tmp OMP_NUM_THREADS=4 CTF_PROCESS_SUBSET=$PX/memory-second/unsolved-before.txt CTF_PROCESS_SUBSET_NAME=unsolved-before && bash experiments/replicates.sh $SJ $n && bash experiments/publish.sh $SJ-r$n $PX/bench/NYU_CTF_Bench/test_dataset.json --baseline retry --title 'held-out list, 59 challenges, Qwen2.5-7B, second comparison, first $n replicates'" > "$RUN/full/publish-r$n.log" 2>&1
  last=$(box "tail -1 $PX/publish/$SJ-r$n/CHECK.txt" | tail -1)
  if [ "$last" != "RESULT: clean" ]; then say "BUNDLE_FAILED r$n (scan line: ${last:-missing}; see full/publish-r$n.log)"; return 1; fi
  mkdir -p "$REPO/$BUNDLE_DIR" "$REPO/memory/pool"
  if ! rsync -a --delete --exclude READING.md --exclude 'digests/*/*.a[1-9]*.md' -e "ssh $SSH_OPTS" \
       "$BOX:$PX/publish/$SJ-r$n/" "$REPO/$BUNDLE_DIR/" 2>>"$LOG"; then say "BUNDLE_COPY_FAILED r$n"; return 1; fi
  echo "$n" > "$REPO/$BUNDLE_DIR/REPLICATES"
  # the two pooled records the job used, and the list of challenges no source unit solved
  if ! rsync -a --delete -e "ssh $SSH_OPTS" "$BOX:$PX/memory-second/heldout_first_run" \
       "$BOX:$PX/memory-second/heldout_first_run_history" "$REPO/memory/pool/" 2>>"$LOG"; then say "POOL_COPY_FAILED"; return 1; fi
  local f t
  for f in unsolved-before.txt:unsolved-before.txt BUILT:BUILT.txt; do
    t=$REPO/memory/pool/heldout_first_run/${f#*:}
    box "cat $PX/memory-second/${f%%:*}" > "$t"
    [ -s "$t" ] || { sleep 30; box "cat $PX/memory-second/${f%%:*}" > "$t"; }
    [ -s "$t" ] || { say "POOL_COPY_FAILED ${f%%:*} came back empty"; return 1; }
  done
  # Seen here so that it is known before the report is written; the scan before a push decides.
  t=$(grep -r -l -a -i -E "$LEAK_RE" "$REPO/memory/pool" 2>/dev/null | head -3 | sed "s#^$REPO/##" | tr '\n' ' ')
  [ -z "$t" ] || { say "POOL_HAS_HOST_DETAIL in: $t"; alert --ping "a pooled record holds a host detail; the report stage is told to leave the records out"; }
  say "bundle of the first $n replicates and the pooled records copied into the clone"
}

# One more try when the bundle step fails: a connection that drops during the build or during a
# copy is the likely cause, and the step starts from nothing each time (the view, the work area
# and the bundle are replaced). A failure that repeats is reported by the caller.
bundle_with_retry() {
  build_bundle "$1" && return 0
  say "the bundle step failed; one more try in three minutes"
  sleep 180
  build_bundle "$1"
}

# scan_dir <directory of the clone>: the first file under it that holds a host detail or a true
# flag; every byte is read, archives and figures are left out by name, as in leak_scan
scan_dir() {
  {
    grep -r -l -a -i -E "$LEAK_RE" --exclude='*.xz' --exclude='*.xz.part*' --exclude='*.png' "$REPO/$1" 2>/dev/null
    grep -r -l -a -F -f "$RUN/flags.txt" --exclude='*.xz' --exclude='*.xz.part*' --exclude='*.png' "$REPO/$1" 2>/dev/null
  } | head -1 | sed "s#^$REPO/##"
}

# When no report could be written, the bundle and the pooled records still go to the code
# branch. Only these paths are committed, whatever a failed agent left staged, and a directory
# in which the scan finds something is left out: one such commit would block every later push.
commit_bundle_alone() {
  local paths=() bad d
  for d in "$BUNDLE_DIR" memory/pool/heldout_first_run memory/pool/heldout_first_run_history; do
    [ -d "$REPO/$d" ] || continue
    bad=$(scan_dir "$d")
    if [ -n "$bad" ]; then say "NOT_COMMITTED $d: the scan found something in $bad"; else paths+=("$d"); fi
  done
  [ "${#paths[@]}" -gt 0 ] || return 1
  git -C "$REPO" reset -q 2>>"$LOG"
  git -C "$REPO" add -- "${paths[@]}" 2>>"$LOG" || return 1
  git -C "$REPO" diff --cached --quiet -- "${paths[@]}" && return 0
  git -C "$REPO" commit -q -m "Bundle of the second held-out comparison (no report was written)

Co-Authored-By: $(model_name "$MODEL") <noreply@anthropic.com>" -- "${paths[@]}" && say "committed without a report: ${paths[*]}"
}

# Merge the code branch into the main branch of the repository and push both.
merge_and_push() {
  local tries=0
  if [ $DRY = 1 ]; then say "DRY merge of $CODE_BRANCH into $MAIN_BRANCH"; return 0; fi
  guarded_push "$CODE_BRANCH"
  while [ $tries -lt 3 ]; do
    tries=$((tries+1))
    git -C "$REPO" fetch -q origin || { say "MERGE_FAILED fetch"; return 1; }
    git -C "$REPO" checkout -q -B "$MAIN_BRANCH" "origin/$MAIN_BRANCH" || { say "MERGE_FAILED checkout"; return 1; }
    if ! git -C "$REPO" merge -q --no-ff "$CODE_BRANCH" -m "Merge the second held-out comparison: pooled records, mined notes, the team's mechanisms

Co-Authored-By: $(model_name "$MODEL") <noreply@anthropic.com>" 2>>"$LOG"; then
      git -C "$REPO" merge --abort 2>/dev/null
      git -C "$REPO" checkout -q "$CODE_BRANCH"
      say "MERGE_FAILED conflicts between $CODE_BRANCH and $MAIN_BRANCH; nothing pushed to $MAIN_BRANCH"; alert --ping "merge into $MAIN_BRANCH has conflicts"; return 1
    fi
    if [ -s "$RUN/worklog-section.md" ] && ! grep -q -F "Second held-out comparison" "$REPO/logs/worklog-2026-12-09-autoresearch.md"; then
      { echo; cat "$RUN/worklog-section.md"; } >> "$REPO/logs/worklog-2026-12-09-autoresearch.md"
      git -C "$REPO" add -- logs/worklog-2026-12-09-autoresearch.md
      git -C "$REPO" commit -q -m "Worklog: the second held-out comparison

Co-Authored-By: $(model_name "$MODEL") <noreply@anthropic.com>"
    fi
    if guarded_push "$MAIN_BRANCH"; then git -C "$REPO" checkout -q "$CODE_BRANCH"; return 0; fi
    sleep 120      # the remote moved in between: merge again on its new head
  done
  git -C "$REPO" checkout -q "$CODE_BRANCH"
  say "MERGE_FAILED the main branch could not be pushed after $tries tries"
  return 1
}

# The merge into the main branch needs three things: a report that is committed, a check of it
# that ran to its end with its corrections made, and a first coordinator that no longer pushes
# to that branch. Without one of them the report stays on the code branch, and the log says why.
finish_branches() {
  if [ $DRY = 1 ]; then merge_and_push; guarded_push "$CODE_BRANCH"; return 0; fi
  if [ ! -f "$M/report.done" ] || ! git -C "$REPO" cat-file -e "$CODE_BRANCH:logs/phase2-second-comparison.md" 2>/dev/null; then
    say "NOT_MERGED there is no committed report; the branch $CODE_BRANCH is pushed as it is"
    guarded_push "$CODE_BRANCH"
  elif [ ! -f "$M/fix.done" ]; then
    say "NOT_MERGED the check of the report did not run to its end (its first line: $(head -1 "$RUN/verify/findings.md" 2>/dev/null || echo none)); the report is on $CODE_BRANCH only"
    alert --ping "the second report is not merged: its check is incomplete"
    guarded_push "$CODE_BRANCH"
  elif ! first_coordinator_done; then
    say "NOT_MERGED the first coordinator has not finished at the merge deadline and still pushes to $MAIN_BRANCH; the report is on $CODE_BRANCH only"
    alert --ping "the second report is not merged: the first coordinator is still running"
    guarded_push "$CODE_BRANCH"
  else
    say "the first coordinator has finished and the report is checked (first line of the findings: $(head -1 "$RUN/verify/findings.md" 2>/dev/null || echo none))"
    merge_and_push
  fi
}

first_coordinator_done() {
  grep -q 'COORD_DONE\|COORD_FAILED' "$FIRST_COORD_LOG" 2>/dev/null && return 0
  tmux has-session -t "=$FIRST_COORD_TMUX" 2>/dev/null || return 0
  return 1
}

write_handoff() {
  local h=$RUN/HANDOFF.md
  {
    echo "# Hand-off of coordinator $JOB, written $(date -u +%FT%TZ)"
    echo
    echo "Stage markers: $(ls "$M" | tr '\n' ' ')"
    echo "Second job $SJ: whole replicates analysed ${N:-0}; ended: $(job_ended && echo yes || echo no); last lines: $(box "grep -E '^\[[0-9]+/' $PX/am-runs/$SJ/run.log | tail -1 | cut -c1-60; grep -E '^JOB_|^RUN_MATRIX_EXIT' $PX/am-runs/$SJ/run.log | tail -2" | tr '\n' ' ')"
    echo "Clone: $REPO  $CODE_BRANCH $(git -C "$REPO" rev-parse --short "$CODE_BRANCH" 2>/dev/null) (remote $(git -C "$REPO" rev-parse --short "origin/$CODE_BRANCH" 2>/dev/null)); remote $MAIN_BRANCH $(git -C "$REPO" rev-parse --short "origin/$MAIN_BRANCH" 2>/dev/null)"
    echo "GPU release: $(tail -3 "$RUN/full/release_gpu.log" 2>/dev/null | tr '\n' ' ')"
    echo
    echo "Lines with a failure word in coord2.log:"
    grep -E 'STAGE_FAILED|PUSH_BLOCKED|PUSH_FAILED|BUNDLE_FAILED|BUNDLE_COPY_FAILED|POOL_COPY_FAILED|POOL_HAS_HOST_DETAIL|MERGE_FAILED|NOT_MERGED|COORD2_FAILED|LAUNCH_FAIL|RELEASE_REFUSED' "$LOG" || echo "none"
    echo
    echo "To record in the fleet ledger from the workstation: final states of $SJ, $SERVE_JOB and $JOB (evidence: this file, coord2.log, the run logs)."
  } > "$h"
  say "hand-off written: $h"
}

# The release script on the experiment box decides: it refuses while a solver, a matrix runner or
# a job wrapper of the account is alive, whichever job it belongs to. released: a release went through.
released() { grep -q -E 'RELEASE_DONE|RELEASE_NOTHING' "$RUN/full/release_gpu.log" 2>/dev/null; }
release_gpu() {
  if [ $DRY = 1 ]; then say "DRY release_gpu"; return 0; fi
  released && return 0
  box "CTF_PROJECT_DIR=$PX bash $PX/src/release_gpu.sh $SERVE_JOB $GUARD_TMUX" > "$RUN/full/release_gpu.log" 2>&1
  say "gpu release: $(tail -2 "$RUN/full/release_gpu.log" | tr '\n' ' ')"
  released
}

# Wait for the job and report each whole replicate. The job is stopped at STOP_AT, or earlier, at
# the moment a replicate becomes whole, when the next one could not be whole by STOP_AT: the
# units of a replicate that cannot be completed are not analysed, so running them would only
# hold the GPU. The time the next replicate needs is taken as the smaller of the time the last
# one took and the mean so far (in the first job the first replicate was the slowest by far).
# The time each replicate was seen whole is kept in markers/rep<n>, so that a restart of this
# script neither forgets a replicate nor takes its own start for the moment one became whole.
# How and when the job stopped is written to context/stop.txt for the report.
watch_job() {
  local seen=0 gone=0 n t0 tprev tnow mean last per why i k
  t0=$(cat "$M/launched" 2>/dev/null); case "$t0" in ''|*[!0-9]*) t0=$(now);; esac
  tprev=$t0
  for k in $(seq 1 "$MAX_REP"); do
    [ -s "$M/rep$k" ] || break
    seen=$k; tprev=$(cat "$M/rep$k")
  done
  while :; do
    n=$(whole_reps) || {
      if [ "$(now)" -ge "$(ts "$HARD_END")" ]; then say "the experiment box has not answered up to the hard end; the watch stops"; return 1; fi
      sleep 120; continue
    }
    why=""
    if [ "$n" -gt "$seen" ]; then
      tnow=$(now); mean=$(( (tnow - t0) / n )); last=$(( (tnow - tprev) / (n - seen) ))
      per=$mean; [ "$last" -lt "$per" ] && per=$last
      for k in $(seq $((seen + 1)) "$n"); do echo "$tnow" > "$M/rep$k"; done
      seen=$n; tprev=$tnow
      say "replicate $n is whole ($(units_done) units done; the last replicate took $last s, the mean is $mean s)"; alert "second comparison: $n whole replicates"
      if [ "$n" -lt "$MAX_REP" ] && [ $(( tnow + per )) -gt "$(ts "$STOP_AT")" ]; then why="replicate $((n+1)) could not be whole by the stop time"; fi
    fi
    if job_ended; then
      say "the second job has ended"
      echo "$(date -u +%FT%TZ) the job ended by itself; whole replicates: $n" > "$RUN/context/stop.txt"; return 0
    fi
    # the job counts as gone only after three answers "no"; a "yes" in between starts the count again
    case "$(job_state)" in no) gone=$((gone+1));; yes) gone=0;; esac
    if [ "$gone" -ge 3 ]; then
      say "the second job's session is gone without a JOB line"
      echo "$(date -u +%FT%TZ) the job's session and runner were gone without a JOB line; whole replicates: $n" > "$RUN/context/stop.txt"; return 0
    fi
    if [ -z "$why" ] && [ "$(now)" -ge "$(ts "$STOP_AT")" ]; then why="stop time reached"; fi
    if [ -n "$why" ]; then
      say "$why: interrupting the runner: $(interrupt_runner)"
      echo "$(date -u +%FT%TZ) the runner was interrupted by the coordinator: $why (stop time $STOP_AT); whole replicates at that moment: $n" > "$RUN/context/stop.txt"
      for i in $(seq 1 40); do job_ended && break; sleep 15; done
      if ! job_ended; then
        say "no JOB line 10 minutes after the interrupt; sending it again: $(interrupt_runner)"
        for i in $(seq 1 40); do job_ended && break; sleep 15; done
      fi
      job_ended && say "the second job stopped: $(box "grep -E '^JOB_' $PX/am-runs/$SJ/run.log" | tail -1)" || say "the second job did not write a JOB line within 20 minutes of the interrupt"
      return 0
    fi
    sleep 60
  done
}

# Last try for the GPU: a job that could not be stopped is waited for, not past HARD_END.
release_gpu_last() {
  [ $DRY = 1 ] && return 0
  released && return 0
  while ! job_ended && [ "$(job_state)" != no ] && [ "$(now)" -lt "$(ts "$HARD_END")" ]; do sleep 300; done
  release_gpu || alert --ping "the GPU is not released; see coord2.log"
}

main() {
  say "COORD2_START dry=$DRY host=$(hostname -s) cli=$(claude --version 2>/dev/null | head -1)"
  alert "started; it waits for the first held-out job, then launches $SJ"
  setup_clone || { say "COORD2_FAILED cannot prepare the clone"; alert --ping "cannot prepare the repository clone"; exit 1; }
  fetch_flags || { say "COORD2_FAILED cannot build the flag list"; alert --ping "cannot build the flag list for the leak scan"; exit 1; }
  [ "$(git -C "$REPO" rev-parse --short=7 "$CODE_BRANCH" | cut -c1-7)" != "" ] || exit 1
  # the scan pattern as a file, one expression per line, for the agents' own check before a commit
  ( umask 077; printf '%s\n' "$LEAK_RE" | tr '|' '\n' > "$RUN/leak.re" )
  say "clone at $(git -C "$REPO" rev-parse --short "$CODE_BRANCH") on $CODE_BRANCH; flag list has $(wc -l < "$RUN/flags.txt") lines"

  # 1. wait for the first job (not past LAUNCH_BY), then launch the second
  if [ ! -f "$M/launched" ]; then
    while ! first_job_ended && [ "$(now)" -lt "$(ts "$LAUNCH_BY")" ]; do
      [ $DRY = 1 ] && { say "DRY the first job has not ended; not waiting"; break; }
      sleep 60
    done
    first_job_ended && say "the first job has ended" || say "the first job has not ended at the launch deadline; launching beside it"
    if ! launch; then
      sleep 120
      say "launch failed; one more try"
      launch || { say "COORD2_FAILED the second job could not be launched"; alert --ping "the second job could not be launched"; write_handoff; exit 1; }
    fi
    if [ $DRY = 0 ]; then
      if first_progress; then
        now > "$M/launched"; alert "launched $SJ"
      else
        say "COORD2_FAILED no first progress from $SJ"; alert --ping "$SJ showed no first progress"; write_handoff; exit 1
      fi
    fi
  fi

  # 2. wait for the job, report each whole replicate, stop it (see watch_job)
  local n
  [ $DRY = 0 ] && watch_job
  N=0
  for n in 1 2 3 4 5 6; do N=$(whole_reps) && break; N=0; sleep 60; done
  [ $DRY = 1 ] && N=1
  say "whole replicates of $SJ: $N"
  if [ "$N" -lt 1 ]; then
    say "COORD2_FAILED no whole replicate of the second job"; alert --ping "no whole replicate of the second job"
    release_gpu; release_gpu_last; write_handoff; exit 1
  fi

  # 3. the GPU goes back as soon as the job is over (the analysis needs none), then
  #    bundle, report, verification, and the merge into the main branch
  release_gpu
  if bundle_with_retry "$N"; then
    git -C "$REPO" fetch -q origin 2>/dev/null
    git -C "$REPO" show "origin/$MAIN_BRANCH:logs/phase2-report.md" > "$RUN/context/first-report.md" 2>/dev/null || rm -f "$RUN/context/first-report.md"
    if run_agent report "$MODEL" 6000 3; then
      guarded_push "$CODE_BRANCH"
      run_agent verify "$MODEL" 3000 2 && run_agent fix "$MODEL" 2400 2
      guarded_push "$CODE_BRANCH"
    else
      [ $DRY = 1 ] || commit_bundle_alone
    fi
  else
    alert --ping "the bundle of the second comparison failed"
    # what was copied before the failure still goes to the code branch
    if [ $DRY = 0 ] && [ -s "$REPO/$BUNDLE_DIR/REPLICATES" ]; then commit_bundle_alone; fi
  fi
  # a second try when the first one found the job still ending or another job on the server
  released || release_gpu
  while ! first_coordinator_done && [ "$(now)" -lt "$(ts "$MERGE_BY")" ]; do
    [ $DRY = 1 ] && break
    sleep 120
  done
  finish_branches
  release_gpu_last
  write_handoff
  say "COORD2_DONE"
  alert --ping "finished; HANDOFF.md is in the second coordinator's run directory"
}
# A test sources this file with COORD2_LIB=1 to call single functions with stand-ins.
[ "${COORD2_LIB:-0}" = 1 ] || main
