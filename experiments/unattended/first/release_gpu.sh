#!/usr/bin/env bash
# Stop the project's model server and its watchdog on the experiment box, and report the GPU's
# memory before and after. Only the processes in the server session's own process tree are
# signalled. Refuses while any solver process, matrix runner, job wrapper (box_run.sh) or launcher
# of this account is running.
# usage: CTF_PROJECT_DIR=<dir> release_gpu.sh <serve-job-id> <watchdog tmux session> [--dry]
set -u
P=${CTF_PROJECT_DIR:?set CTF_PROJECT_DIR}
SJ=${1:?serve job id}
GUARD=${2:?watchdog session name}
DRY=${3:-}
RUN=$P/am-runs/$SJ
me=$(id -u)
n=$(ps -u "$me" -o args= | grep -c '[l]lm_ctf_solve')
# A matrix runner between two units has no solver process, so the runner itself is counted too:
# a second job that uses the same server must not lose it when the first coordinator finishes.
r=$(ps -u "$me" -o args= | grep -c '[e]xperiments.run_matrix')
# A job that is starting has neither yet: its wrapper and the launcher of the second job count too.
w=$(ps -u "$me" -o args= | grep -c -E '[b]ox_run\.sh|[l]aunch_second\.sh')
if { [ "$n" != 0 ] || [ "$r" != 0 ] || [ "$w" != 0 ]; } && [ "$DRY" != "--dry" ]; then echo "RELEASE_REFUSED $n solver processes, $r matrix runners and $w job wrappers or launchers are running"; exit 9; fi
pane=$(tmux list-panes -t "=am-$SJ" -F '#{pane_pid}' 2>/dev/null | head -1)
if [ -z "$pane" ]; then echo "RELEASE_NOTHING no server session am-$SJ"; exit 0; fi
tree=$( { pstree -pT "$pane" 2>/dev/null || pstree -p "$pane" 2>/dev/null; } | grep -o '([0-9]*)' | tr -d '()' | sort -u | tr '\n' ' ')
if [ -z "$tree" ]; then echo "RELEASE_REFUSED cannot read the process tree of pane $pane"; exit 8; fi
echo "server pane pid $pane; processes in its tree: $(echo $tree | wc -w); solver processes running: $n"
GPU=""
. "$RUN/serve.env"
[ -n "$GPU" ] || { echo "RELEASE_REFUSED no GPU index in serve.env"; exit 8; }
echo "gpu $GPU memory before: $(nvidia-smi --query-gpu=memory.used --format=csv,noheader -i "$GPU")"
if [ "$DRY" = "--dry" ]; then
  echo "DRY: would stop tmux sessions '$GUARD' ($(tmux has-session -t "=$GUARD" 2>/dev/null && echo present || echo absent)) and 'am-$SJ', then end the processes of that tree that remain"
  exit 0
fi
tmux kill-session -t "=$GUARD" 2>/dev/null && echo "watchdog session stopped"
touch "$RUN/STOP"
tmux kill-session -t "=am-$SJ" 2>/dev/null && echo "server session stopped"
sleep 40
left=""
for p in $tree; do
  if [ -d "/proc/$p" ] && [ "$(stat -c %u "/proc/$p" 2>/dev/null)" = "$me" ]; then left="$left $p"; fi
done
if [ -n "$left" ]; then
  echo "alive after 40 s:$left; sending TERM"
  kill -TERM $left 2>/dev/null
  sleep 25
  left2=""
  for p in $left; do
    if [ -d "/proc/$p" ] && [ "$(stat -c %u "/proc/$p" 2>/dev/null)" = "$me" ]; then left2="$left2 $p"; fi
  done
  if [ -n "$left2" ]; then echo "alive after TERM:$left2; sending KILL"; kill -KILL $left2 2>/dev/null; sleep 5; fi
fi
echo "gpu $GPU memory after: $(nvidia-smi --query-gpu=memory.used --format=csv,noheader -i "$GPU")"
echo "RELEASE_DONE $(date -u +%FT%TZ)"
