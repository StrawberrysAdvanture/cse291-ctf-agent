#!/usr/bin/env bash
# Coordinator of the CSE 291 CTF experiments after the interactive session closed
# (job 20261210-ctfcoord-1). It runs on the agent box, drives the experiment box over ssh, and
# starts one `claude -p` agent per stage with a brief from briefs/. All waiting happens here in
# bash, never inside an agent. A stage counts as done only when its marker file exists.
# usage: coord.sh [--dry]    --dry: go through the steps, start no agent, push nothing, wait for nothing
set -u
RUN=$(cd "$(dirname "$0")" && pwd)
. "$RUN/coord.env"
export PATH="$HOME/.local/bin:$PATH"
DRY=0; [ "${1:-}" = "--dry" ] && DRY=1
LOG=$RUN/coord.log
M=$RUN/markers
mkdir -p "$M" "$RUN/agents" "$RUN/labels" "$RUN/full" "$RUN/verify"

say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
now() { date -u +%s; }
box() { ssh -n -o BatchMode=yes -o ConnectTimeout=15 "$BOX" "$@" 2>/dev/null; }
alert() {
  local flag=()
  if [ "${1:-}" = "--ping" ]; then flag=(--ping); shift; fi
  if [ $DRY = 1 ]; then say "DRY alert: $*"; return 0; fi
  if [ -x "$ALERT" ]; then
    "$ALERT" "${flag[@]}" "ctf291 coordinator: $*" >/dev/null 2>&1 < /dev/null || echo "$(date -u +%FT%TZ) alert not sent (rc=$?): $*" >> "$LOG"
  fi
  return 0
}
CUT=$(date -u -d "$CUTOFF" +%s)
END=$(date -u -d "$HARD_END" +%s)

setup_clone() {
  if [ ! -d "$REPO/.git" ]; then
    mkdir -p "$(dirname "$REPO")" || return 1
    git clone -q --branch "$BRANCH" "$REMOTE" "$REPO" || return 1
  fi
  git -C "$REPO" fetch -q origin || return 1
  git -C "$REPO" checkout -q "$BRANCH" || return 1
  git -C "$REPO" merge -q --ff-only "origin/$BRANCH" || return 1
  GIT_AUTHOR_NAME=$(git -C "$REPO" log -1 --format=%an "origin/$BRANCH")
  GIT_AUTHOR_EMAIL=$(git -C "$REPO" log -1 --format=%ae "origin/$BRANCH")
  GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME
  GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL
  export GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL
  [ -n "$GIT_AUTHOR_NAME" ] && [ -n "$GIT_AUTHOR_EMAIL" ]
}

# The list of true flags, for the scan before every push. Mode 600, never printed.
fetch_flags() {
  if [ ! -s "$RUN/flags.txt" ]; then
    ( umask 077; box "nice -n 5 $PX/tools/harness-env/bin/python $PX/src/list_flags.py $PX/bench/NYU_CTF_Bench" > "$RUN/flags.txt" )
  fi
  [ "$(wc -l < "$RUN/flags.txt")" -ge 200 ]
}

# Push the branch when it is ahead, the remote has not moved, and no changed text file holds a
# host detail or a true flag. Never forces.
guarded_push() {
  local ahead behind files hits
  git -C "$REPO" fetch -q origin || { say "PUSH_SKIPPED fetch failed"; return 1; }
  ahead=$(git -C "$REPO" rev-list --count "origin/$BRANCH..$BRANCH")
  behind=$(git -C "$REPO" rev-list --count "$BRANCH..origin/$BRANCH")
  if [ "$ahead" = 0 ]; then say "push: nothing new"; return 0; fi
  if [ "$behind" != 0 ]; then say "PUSH_BLOCKED the remote branch moved ($behind commits); not forcing"; alert --ping "push blocked: the remote branch moved"; return 1; fi
  files=$(git -C "$REPO" diff --name-only --diff-filter=AM "origin/$BRANCH..$BRANCH")
  hits=$(cd "$REPO" && printf '%s\n' "$files" | while IFS= read -r f; do
           [ -f "$f" ] || continue
           case "$f" in *.xz|*.xz.part*|*.png) continue;; esac
           if grep -q -I -i -E "$LEAK_RE" "$f" || grep -q -I -F -f "$RUN/flags.txt" "$f"; then echo "$f"; fi
         done | head -5 | tr '\n' ' ')
  if [ -n "$hits" ]; then say "PUSH_BLOCKED leak scan hit in: $hits"; alert --ping "push blocked by the leak scan"; return 1; fi
  if [ $DRY = 1 ]; then say "DRY push of $ahead commits"; return 0; fi
  if git -C "$REPO" push -q origin "$BRANCH"; then
    say "pushed $ahead commits, head $(git -C "$REPO" rev-parse --short "$BRANCH")"
  else
    say "PUSH_FAILED"; alert --ping "push failed"; return 1
  fi
}

model_name() { case "$1" in *opus-5-5*) echo "Claude Opus 5.5";; *sonnet-5-5*) echo "Claude Sonnet 5.5";; *) echo "Claude";; esac; }

# run_agent <stage> <model> <timeout seconds> [attempts]: brief = briefs/COMMON.md + briefs/<base>.md,
# where <base> is the stage name up to the first "-" and __K__ is what follows it.
run_agent() {
  local stage=$1
  local model=$2
  local tmo=$3
  local tries=${4:-2}
  local base=${stage%%-*}
  local k=${stage#*-}
  local brief=$RUN/agents/$stage.brief.md
  local attempt=1
  local rc t0 dur
  [ -f "$M/$stage.done" ] && { say "agent $stage: marker exists, skipped"; return 0; }
  [ -f "$RUN/briefs/$base.md" ] || { say "STAGE_FAILED $stage: no brief $base.md"; return 1; }
  if [ $DRY = 1 ]; then say "DRY agent $stage model=$model timeout=$tmo"; return 0; fi
  while [ $attempt -le "$tries" ]; do
    rm -f "$M/$stage.failed"
    cat "$RUN/briefs/COMMON.md" "$RUN/briefs/$base.md" | sed -e "s#__K__#$k#g" -e "s#__RUN__#$RUN#g" -e "s#__REPO__#$REPO#g" \
        -e "s#__BOX__#$BOX#g" -e "s#__PX__#$PX#g" -e "s#__ACOMMIT__#$ACOMMIT#g" -e "s#__HJ__#$HJ#g" \
        -e "s#__MODEL_NAME__#$(model_name "$model")#g" > "$brief"
    say "agent $stage start attempt=$attempt model=$model"
    t0=$(now)
    ( cd "$REPO" && timeout "$tmo" claude -p --model "$model" --effort high --dangerously-skip-permissions --output-format json \
        < "$brief" > "$RUN/agents/$stage.a$attempt.json" 2> "$RUN/agents/$stage.a$attempt.err" )
    rc=$?
    dur=$(( $(now) - t0 ))
    say "agent $stage end attempt=$attempt rc=$rc seconds=$dur marker=$([ -f "$M/$stage.done" ] && echo yes || echo no)"
    [ -f "$M/$stage.done" ] && return 0
    attempt=$((attempt+1))
    model=$FALLBACK_MODEL
    if [ "$dur" -lt 180 ]; then sleep 900; else sleep 60; fi    # a quick failure is usually a limit or a login problem
  done
  say "STAGE_FAILED $stage: no marker after $tries attempts"
  alert --ping "stage $stage failed"
  return 1
}

rep_count() { box "ls $PX/am-runs/$HJ/out/units/*/*/a$(( $1 - 1 ))/unit.json 2>/dev/null | wc -l" | tail -1; }
job_ended() { [ "$(box "grep -c -E '^JOB_(DONE|FAIL)' $PX/am-runs/$HJ/run.log" | tail -1)" = "1" ]; }

# wait_rep <k>: 0 when replicate k is whole; 1 when it will not be (the job ended or the cutoff passed).
wait_rep() {
  local k=$1
  local c
  while :; do
    c=$(rep_count "$k")
    case "$c" in
      ''|*[!0-9]*) say "no count for replicate $k (experiment box not reachable?)";;
      *) [ "$c" -ge "$PER_REP" ] && return 0
         if job_ended; then c=$(rep_count "$k"); [ "${c:-0}" -ge "$PER_REP" ] && return 0; return 1; fi;;
    esac
    [ "$(now)" -ge "$CUT" ] && return 1
    if [ $DRY = 1 ]; then say "DRY wait_rep $k: count=${c:-none} of $PER_REP"; return 1; fi
    sleep 120
  done
}

# build_bundle <k> <final 0|1>: view of the first k replicates and its bundle on the experiment box,
# then the bundle into the clone (interim copies leave the trace archive out).
build_bundle() {
  local k=$1
  local final=$2
  local last
  if [ $DRY = 1 ]; then say "DRY build_bundle k=$k final=$final"; return 0; fi
  box "cd $PX/wt/$ACOMMIT && export CTF_PROJECT_DIR=$PX TMPDIR=$PX/cache/tmp OMP_NUM_THREADS=4 && bash experiments/replicates.sh $HJ $k && bash experiments/publish.sh $HJ-r$k $PX/bench/NYU_CTF_Bench/test_dataset.json --baseline retry --title 'held-out list, 59 challenges, Qwen2.5-7B, first $k replicates'" > "$RUN/full/publish-r$k.log" 2>&1
  last=$(box "tail -1 $PX/publish/$HJ-r$k/CHECK.txt" | tail -1)
  if [ "$last" != "RESULT: clean" ]; then say "BUNDLE_FAILED r$k (scan line: ${last:-missing}; see full/publish-r$k.log)"; return 1; fi
  mkdir -p "$REPO/$BUNDLE_DIR"
  local ex=(--exclude READING.md --exclude 'labels/' --exclude 'REPLICATES' --exclude 'digests/*/*.a[1-9]*.md')
  [ "$final" = 1 ] || ex+=(--exclude 'traces.tar.xz*')
  if ! rsync -a --delete "${ex[@]}" -e "ssh -o BatchMode=yes -o ConnectTimeout=15" "$BOX:$PX/publish/$HJ-r$k/" "$REPO/$BUNDLE_DIR/" 2>>"$LOG"; then
    say "BUNDLE_COPY_FAILED r$k"; return 1
  fi
  echo "$k" > "$REPO/$BUNDLE_DIR/REPLICATES"
  say "bundle of the first $k replicates copied into the clone (final=$final)"
}

start_labels() {
  [ -f "$M/labels.started" ] && return 0
  if [ $DRY = 1 ]; then say "DRY start_labels"; return 0; fi
  mkdir -p "$RUN/labels/digests" && cp -r "$REPO/$BUNDLE_DIR/digests/." "$RUN/labels/digests/" || { say "labels: cannot copy digests"; return 1; }
  touch "$M/labels.started"
  ( run_agent labelA "$MODEL" 10800 ) &
  ( run_agent labelB "$MODEL_LIGHT" 7200 ) &
  say "labellers started"
}

collect_labels() {
  local d=$REPO/$BUNDLE_DIR/labels
  ls "$RUN"/labels/labels-*.csv >/dev/null 2>&1 || { say "labels: none to collect"; return 0; }
  mkdir -p "$d"
  cp "$RUN"/labels/labels-*.csv "$d/" 2>/dev/null
  cp "$RUN"/labels/notes-*.md "$d/" 2>/dev/null
  if [ -f "$d/labels-A.csv" ] && [ -f "$d/labels-B.csv" ]; then
    python3 "$RUN/agree.py" "$d/labels-A.csv" "$d/labels-B.csv" > "$d/agreement.txt" 2>>"$LOG" || rm -f "$d/agreement.txt"
  fi
  say "labels collected: $(ls "$d" | tr '\n' ' ')"
}

final_stage() {
  local n=$1
  build_bundle "$n" 1 || { alert --ping "the final bundle failed"; return 1; }
  say "waiting for the labellers"
  wait
  collect_labels
  run_agent report "$MODEL" 7200 3 || return 1
  guarded_push
  run_agent verify "$MODEL" 3600 2 && run_agent fix "$MODEL" 2700 2
  guarded_push
}

write_handoff() {
  local h=$RUN/HANDOFF.md
  {
    echo "# Hand-off of coordinator $JOB, written $(date -u +%FT%TZ)"
    echo
    echo "Stage markers: $(ls "$M" | tr '\n' ' ')"
    echo "Whole replicates analysed: ${N:-0}"
    echo "Clone: $REPO  local head $(git -C "$REPO" rev-parse --short "$BRANCH" 2>/dev/null), remote head $(git -C "$REPO" rev-parse --short "origin/$BRANCH" 2>/dev/null), commits not pushed: $(git -C "$REPO" rev-list --count "origin/$BRANCH..$BRANCH" 2>/dev/null)"
    echo "Held-out job ended: $(job_ended && echo yes || echo no); last progress line: $(box "grep -E '^\[[0-9]+/' $PX/am-runs/$HJ/run.log | tail -1 | cut -c1-60; grep -E '^JOB_' $PX/am-runs/$HJ/run.log | tail -1")"
    echo "GPU release: $(tail -3 "$RUN/full/release_gpu.log" 2>/dev/null | tr '\n' ' ')"
    echo
    echo "Lines with STAGE_FAILED, PUSH_BLOCKED, BUNDLE_FAILED or COORD_FAILED in coord.log:"
    grep -E 'STAGE_FAILED|PUSH_BLOCKED|PUSH_FAILED|BUNDLE_FAILED|BUNDLE_COPY_FAILED|COORD_FAILED' "$LOG" || echo "none"
    echo
    echo "To record in the fleet ledger from the workstation: final states of $HJ, $SERVE_JOB and $JOB (evidence: this file, coord.log, the run logs)."
  } > "$h"
  say "hand-off written: $h"
}

main() {
  say "COORD_START dry=$DRY host=$(hostname -s) cli=$(claude --version 2>/dev/null | head -1)"
  alert "started; held-out job $HJ is being watched"
  setup_clone || { say "COORD_FAILED cannot prepare the clone"; alert --ping "cannot prepare the repository clone"; exit 1; }
  fetch_flags || { say "COORD_FAILED cannot build the flag list"; alert --ping "cannot build the flag list for the leak scan"; exit 1; }
  say "clone at $(git -C "$REPO" rev-parse --short "$BRANCH"); flag list has $(wc -l < "$RUN/flags.txt") lines"
  run_agent devread "$MODEL" 5400 && guarded_push
  N=0
  local k
  for k in $(seq 1 "$MAX_REP"); do
    if ! wait_rep "$k"; then say "replicate $k will not be whole (the job ended or the cutoff passed)"; break; fi
    say "replicate $k is whole"
    if build_bundle "$k" 0; then
      N=$k
      [ "$k" = 1 ] && start_labels
      run_agent "repread-$k" "$MODEL" 3600 && guarded_push
      alert "the first $k replicates are analysed"
    else
      alert --ping "the bundle of replicate $k failed"
    fi
  done
  if [ $DRY = 1 ]; then say "DRY end of the pass (N=$N)"; exit 0; fi
  say "final stage on $N whole replicates"
  if [ "$N" -ge 1 ]; then final_stage "$N"; else say "COORD_FAILED no whole replicate"; alert --ping "no whole replicate to report"; fi
  while ! job_ended && [ "$(now)" -lt "$END" ]; do sleep 300; done
  if job_ended; then
    box "CTF_PROJECT_DIR=$PX bash $PX/src/release_gpu.sh $SERVE_JOB $GUARD_TMUX" > "$RUN/full/release_gpu.log" 2>&1
    say "gpu release: $(tail -2 "$RUN/full/release_gpu.log" | tr '\n' ' ')"
  else
    say "GPU kept: the held-out job was still running at the hard end"
    echo "not released: the held-out job was still running at $(date -u +%FT%TZ)" > "$RUN/full/release_gpu.log"
  fi
  write_handoff
  say "COORD_DONE"
  alert --ping "finished; HANDOFF.md is in the coordinator run directory"
}
main
