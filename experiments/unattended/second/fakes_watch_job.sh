# Stand-ins sourced after coord2.sh by test_coord2.sh for the tests of watch_job. State lives in
# files because the coordinator calls several of these functions inside command substitutions.
#   BOUNDS      minutes after the launch at which replicates 1..5 become whole
#   JOB_STATE   what every poll of the job answers (yes, no, unknown); default yes
#   STATE_SEQ   instead of JOB_STATE: the answers of successive polls, repeated from the start
#   INT_FAILS   number of interrupt calls that get no answer before one goes through
#   INT_NEEDED  number of interrupts the job needs before it ends; default 1
#   CLOCK0      minutes after the launch at which watch_job starts (a restart of the coordinator)
#   MARKS       minutes after the launch of the markers rep1.. left by an earlier start
#   NO_ANSWER   1: the count of whole replicates never gets an answer
# The schedules of the test are written for a launch at 09:16 UTC and a stop time of 14:30 UTC,
# whatever coord2.env holds.
STOP_AT="2026-12-10 14:30:00 UTC"
HARD_END="2026-12-10 16:00:00 UTC"
# the test passes lists with "_" between their items
STATE_SEQ=${STATE_SEQ:-}; STATE_SEQ=${STATE_SEQ//_/ }
MARKS=${MARKS:-}; MARKS=${MARKS//_/ }
T0=$(date -u -d "2026-12-10 09:16:00 UTC" +%s)
echo "$T0" > "$M/launched"
echo $(( T0 + ${CLOCK0:-0} * 60 )) > "$RUN/clock"
k=0; for b in ${MARKS:-}; do k=$((k+1)); echo $(( T0 + b * 60 )) > "$M/rep$k"; done
now() { cat "$RUN/clock"; }
sleep() { echo $(( $(cat "$RUN/clock") + $1 )) > "$RUN/clock"; }
say() { echo "$(date -u -d "@$(now)" +%FT%TZ) $*"; }
alert() { :; }
units_done() { echo 0; }
# the job's own clock stops at the first interrupt: no replicate becomes whole after it
job_clock() {
  local c; c=$(now)
  if [ -f "$RUN/int_first" ] && [ "$c" -gt "$(cat "$RUN/int_first")" ]; then c=$(cat "$RUN/int_first"); fi
  echo "$c"
}
whole_reps() {
  local n=0 b c
  if [ "${NO_ANSWER:-0}" = 1 ]; then echo none; return 1; fi
  c=$(job_clock)
  for b in $BOUNDS; do
    if [ $(( T0 + b * 60 )) -le "$c" ]; then n=$((n+1)); fi
  done
  [ "$n" -gt "$MAX_REP" ] && n=$MAX_REP
  echo "$n"
}
job_state() {
  local k
  if [ -n "${STATE_SEQ:-}" ]; then
    k=$(cat "$RUN/state_calls" 2>/dev/null || echo 0); echo $((k+1)) > "$RUN/state_calls"
    set -- $STATE_SEQ; shift $(( k % $# )); echo "$1"
  else
    echo "${JOB_STATE:-yes}"
  fi
}
# the job ends by itself when the last replicate is whole, or two minutes after the interrupt it needed
job_ended() {
  [ "${NO_ANSWER:-0}" = 1 ] && return 1
  [ "$(whole_reps)" -ge "$MAX_REP" ] && return 0
  [ "$(cat "$RUN/int_ok" 2>/dev/null || echo 0)" -ge "${INT_NEEDED:-1}" ] && [ "$(now)" -ge $(( $(cat "$RUN/int_last") + 120 )) ]
}
box() {
  local k
  case "$*" in
    *"kill -INT"*)
      k=$(cat "$RUN/int_calls" 2>/dev/null || echo 0); k=$((k+1)); echo "$k" > "$RUN/int_calls"
      if [ "$k" -le "${INT_FAILS:-0}" ]; then return 0; fi          # this call gets no answer
      [ -f "$RUN/int_first" ] || now > "$RUN/int_first"
      now > "$RUN/int_last"; echo $(( $(cat "$RUN/int_ok" 2>/dev/null || echo 0) + 1 )) > "$RUN/int_ok"
      echo "signal sent to 4242";;
    *) echo "JOB_FAIL stand-in";;
  esac
}
