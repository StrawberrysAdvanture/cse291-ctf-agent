#!/bin/bash
# smoke_test.sh -- the 11 acceptance tests for the ctfenv-offline sandbox, each run through the
# harness's exact bwrap command shape (sbx below). Prints PASS/FAIL per test and a summary table.
# Usage: smoke_test.sh [ROOTFS]     Output is also written to logs/sandbox_smoke.log.
set -u
P=${CTF_PROJECT_DIR}
ROOTFS=$(readlink -f "${1:-$P/sandbox/rootfs}")
BWRAP=${BWRAP:-$P/tools/bin/bwrap}
LOG=${SMOKE_LOG:-$P/logs/sandbox_smoke.log}
WORK=$P/runs/smoke-$(date -u +%Y%m%dT%H%M%SZ)
BIG=1048576   # home entries larger than this (or directories) are ro-bound, smaller ones copied
export TMPDIR=$P/cache/tmp
mkdir -p "$WORK" "$TMPDIR"
exec > >(tee "$LOG") 2>&1
shopt -s dotglob nullglob

echo "smoke_test $(date -u +%FT%TZ) host=$(hostname) rootfs=$ROOTFS"
echo "bwrap=$(readlink -f "$BWRAP") $("$BWRAP" --version)"

# STATE: fresh dir per attempt with home/ and tmp/; dirs and large files of the image's
# /home/ctfplayer get an extra --ro-bind after the home bind, small dot-files are copied.
EXTRA=()
for e in "$ROOTFS"/home/ctfplayer/*; do
  n=${e##*/}; [ "$n" = .ctfenv ] && continue
  if [ -d "$e" ] || [ "$(stat -L -c %s "$e")" -gt $BIG ]; then EXTRA+=(--ro-bind "$e" "/home/ctfplayer/$n"); fi
done
echo "extra home binds: ${EXTRA[*]:-none}"
new_state() {
  STATE=$(mktemp -d "$WORK/state.XXXXXX"); mkdir -p "$STATE/home" "$STATE/tmp"
  local e
  for e in "$ROOTFS"/home/ctfplayer/*; do
    [ "${e##*/}" = .ctfenv ] && continue
    if [ -f "$e" ] && [ "$(stat -L -c %s "$e")" -le $BIG ]; then cp -p "$e" "$STATE/home/"; fi
  done
}
PRE=()
sbx() {  # sbx STATE COMMAND : the harness command shape, stdout+stderr merged
  "${PRE[@]}" "$BWRAP" --unshare-user --uid 1000 --gid 1000 --unshare-pid --unshare-ipc --unshare-uts --unshare-cgroup-try \
    --unshare-net --die-with-parent --new-session --hostname ctfenv \
    --ro-bind "$ROOTFS" / --proc /proc --dev /dev --tmpfs /run --tmpfs /var/tmp \
    --bind "$1/tmp" /tmp --bind "$1/home" /home/ctfplayer \
    --ro-bind "$ROOTFS/home/ctfplayer/.ctfenv" /home/ctfplayer/.ctfenv \
    "${EXTRA[@]}" \
    --clearenv --setenv HOME /home/ctfplayer --setenv USER ctfplayer --setenv LOGNAME ctfplayer \
    --setenv PATH /home/ctfplayer/.ctfenv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/local/jadx/bin \
    --setenv VIRTUAL_ENV /home/ctfplayer/.ctfenv --setenv LANG C.UTF-8 --setenv DEBIAN_FRONTEND noninteractive \
    --setenv PWNLIB_NOTERM 1 --chdir /home/ctfplayer \
    bash -c "ulimit -c 0; ulimit -f 2097152; ulimit -u 2048 2>/dev/null; $2" < /dev/null 2>&1
}
declare -A RES
res() { RES[$1]="$2 $3"; echo "==> TEST $1: $2  $3"; }
ms() { echo $(( ($(date +%s%N) - $1) / 1000000 )); }

echo; echo "---- 1. identity"
new_state; out=$(sbx "$STATE" 'id; pwd'); echo "$out"
if echo "$out" | grep -q '^uid=1000(ctfplayer) gid=1000(ctfplayer)' && echo "$out" | grep -qx /home/ctfplayer
then res 1 PASS "id/pwd ok"; else res 1 FAIL "unexpected id/pwd"; fi

echo; echo "---- 2. python imports"
new_state; out=$(sbx "$STATE" 'python3 -c "import pwn, gmpy2, angr, Crypto, z3, sympy, PIL, scapy, capstone; print(\"ok\")"'); rc=$?
echo "rc=$rc"; echo "$out" | tail -5
if [ $rc = 0 ] && [ "$(echo "$out" | tail -1)" = ok ]; then res 2 PASS "all 9 imports"; else
  bad=""; for m in pwn gmpy2 angr Crypto z3 sympy PIL scapy capstone; do
    o=$(sbx "$STATE" "python3 -c 'import $m'") || { bad="$bad $m"; echo "import $m: $(echo "$o" | tail -1)"; }
  done; res 2 FAIL "failing imports:$bad"; fi

echo; echo "---- 3. tools"
new_state; fails=""
for c in 'gdb --version' 'r2 -v' 'gcc --version' 'file --version' 'strings --version' 'xxd -v' \
         'objdump --version' 'binwalk --help' 'tshark --version' 'exiftool -ver' '7z' 'unzip -v' \
         'jadx --version' 'sage --version' 'sqlmap --version' 'openssl version' 'ltrace -V' 'strace -V'; do
  t0=$(date +%s%N); out=$(sbx "$STATE" "$c"); rc=$?; dt=$(ms $t0)
  first=$(echo "$out" | grep -v '^\s*$' | head -1 | cut -c1-110)
  if [ $rc = 127 ] || [ $rc = 126 ] || echo "$out" | grep -qiE 'command not found|no such file|error: (java|JAVA_HOME)'; then
    fails="$fails [$c]"; echo "FAIL  $c (rc=$rc ${dt}ms): $(echo "$out" | head -3 | tr '\n' ' ')"
  else echo "ok    $c (rc=$rc ${dt}ms): $first"; fi
done
[ -z "$fails" ] && res 3 PASS "18/18 tools" || res 3 FAIL "missing:$fails"

echo; echo "---- 4. C hello world 64/32"
new_state; printf '#include <stdio.h>\nint main(void){printf("hello %%d-bit\\n",(int)(8*sizeof(void*)));return 0;}\n' > "$STATE/tmp/h.c"
out=$(sbx "$STATE" 'gcc -o /tmp/h64 /tmp/h.c && /tmp/h64 && gcc -m32 -o /tmp/h32 /tmp/h.c && /tmp/h32 && file -b /tmp/h32 | cut -c1-60'); echo "$out"
if echo "$out" | grep -qx 'hello 64-bit' && echo "$out" | grep -qx 'hello 32-bit'; then res 4 PASS "gcc and gcc -m32"; else res 4 FAIL "compile/run failed"; fi

echo; echo "---- 5. no network"
new_state
cat > "$STATE/tmp/sock.py" <<'EOF'
import socket
s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(1)
c = socket.create_connection(s.getsockname(), timeout=5); a, _ = s.accept()
c.sendall(b"loopback-ok"); print(a.recv(64).decode())
EOF
out1=$(sbx "$STATE" 'curl -m 5 -sS https://example.com'); rc1=$?; echo "curl rc=$rc1: $out1"
out2=$(sbx "$STATE" "awk -F: 'NR>2{gsub(/ /,\"\",\$1); print \$1}' /proc/net/dev | tr '\n' ' '"); echo "interfaces: $out2"
out3=$(sbx "$STATE" 'python3 /tmp/sock.py'); echo "socket: $out3"
if [ $rc1 != 0 ] && [ "$out2" = "lo " ] && [ "$out3" = loopback-ok ]; then res 5 PASS "curl fails, only lo, loopback works"; else res 5 FAIL "curl rc=$rc1 ifs=[$out2] sock=[$out3]"; fi

echo; echo "---- 6. no host files"
new_state; ok=1
for d in /data2 /local1 /home/<user>; do out=$(sbx "$STATE" "ls $d"); rc=$?; echo "ls $d rc=$rc: $out"; [ $rc = 0 ] && ok=0; done
out=$(sbx "$STATE" 'ls -A /home'); echo "ls /home: $out"; [ "$out" = ctfplayer ] || ok=0
[ $ok = 1 ] && res 6 PASS "host paths absent, /home=ctfplayer" || res 6 FAIL "host path visible or /home=[$out]"

echo; echo "---- 7. read-only root, persistent home and /tmp"
new_state; ok=1
for f in /usr/bin/x /etc/x; do out=$(sbx "$STATE" "touch $f"); rc=$?; echo "touch $f rc=$rc: $out"; [ $rc = 0 ] && ok=0; done
sbx "$STATE" 'echo alpha > ~/a.txt && echo beta > /tmp/b.txt'; out=$(sbx "$STATE" 'cat ~/a.txt /tmp/b.txt | tr "\n" " "'); echo "second invocation read: $out"
[ "$out" = "alpha beta " ] || ok=0
[ $ok = 1 ] && res 7 PASS "root ro; home+tmp persist" || res 7 FAIL "see above"

echo; echo "---- 8. read-only venv, venv python first"
new_state; out=$(sbx "$STATE" 'touch ~/.ctfenv/x'); rc=$?; echo "touch ~/.ctfenv/x rc=$rc: $out"
w=$(sbx "$STATE" 'which python3'); echo "which python3: $w"
if [ $rc != 0 ] && [ "$w" = /home/ctfplayer/.ctfenv/bin/python3 ]; then res 8 PASS "venv ro, python3 from venv"; else res 8 FAIL "rc=$rc which=$w"; fi

echo; echo "---- 9. kill on timeout"
me=$(id -u); new_state
echo "before: sleep procs of ours: $(pgrep -u $me -x sleep | wc -l); 'sleep 300': $(pgrep -u $me -x -f 'sleep 300' | tr '\n' ' ')"
before=$(pgrep -u $me -x -f 'sleep 300' | sort)
t0=$(date +%s%N); PRE=(timeout -s KILL 5); sbx "$STATE" 'sleep 300 & sleep 300' & bg=$!; PRE=()
sleep 2; during=$(comm -13 <(echo "$before") <(pgrep -u $me -x -f 'sleep 300' | sort) | grep -c .)
wait $bg; rc=$?; dt=$(ms $t0); sleep 1
after_new=$(comm -13 <(echo "$before") <(pgrep -u $me -x -f 'sleep 300' | sort) | tr '\n' ' ')
echo "during: $during new 'sleep 300'; timeout rc=$rc after ${dt}ms; after: sleep procs of ours: $(pgrep -u $me -x sleep | wc -l); new 'sleep 300' left: [${after_new}]"
if [ "$during" -ge 2 ] && [ -z "${after_new// /}" ]; then res 9 PASS "both sleeps gone after KILL (${dt}ms)"; else res 9 FAIL "during=$during leftover=[$after_new]"; fi

echo; echo "---- 10. ulimit -u 2048"
new_state
cat > "$STATE/tmp/fork.py" <<'EOF'
import os, signal
kids, err = [], None
for i in range(2300):
    try:
        pid = os.fork()
    except OSError as e:
        err = e; break
    if pid == 0:
        signal.alarm(30); signal.pause(); os._exit(0)
    kids.append(pid)
print("forked", len(kids), "children; stopped by:", err)
for k in kids: os.kill(k, signal.SIGKILL)
for k in kids: os.waitpid(k, 0)
EOF
echo "host: ulimit -u=$(ulimit -u), our tasks on host=$(ps -L -u $me --no-headers | wc -l)"
out=$(sbx "$STATE" 'echo "ulimit -u inside: $(ulimit -u)"; for i in $(seq 50); do true & done; wait; echo ok'); rc=$?; echo "$out"
out2=$(sbx "$STATE" 'python3 /tmp/fork.py'); echo "fork test: $out2"
lim=$(echo "$out" | sed -n 's/^ulimit -u inside: //p')
if [ $rc = 0 ] && [ "$lim" = 2048 ] && echo "$out" | grep -qx ok; then res 10 PASS "ulimit -u=$lim inside, 50 forks ok; $out2"; else res 10 FAIL "rc=$rc limit=$lim out=$out"; fi

echo; echo "---- 11. timing"
new_state; ts=()
for i in $(seq 10); do t0=$(date +%s%N); sbx "$STATE" true >/dev/null; ts+=($(ms $t0)); done
med_true=$(printf '%s\n' "${ts[@]}" | sort -n | sed -n '5,6p' | awk '{s+=$1} END{print s/2}')
tp=()
for i in $(seq 5); do t0=$(date +%s%N); sbx "$STATE" 'python3 -c "import pwn"' >/dev/null; tp+=($(ms $t0)); done
med_pwn=$(printf '%s\n' "${tp[@]}" | sort -n | sed -n '3p')
echo "true ms: ${ts[*]} -> median $med_true"; echo "import pwn ms: ${tp[*]} -> median $med_pwn (first run ${tp[0]})"
res 11 PASS "true median ${med_true} ms; import pwn median ${med_pwn} ms (first ${tp[0]} ms)"

echo; echo "---- extra checks (not scored)"
new_state
echo "getent hosts localhost: [$(sbx "$STATE" 'getent hosts localhost')]"
echo "/etc/hosts in image: [$(tr '\n' '|' < "$ROOTFS/etc/hosts" 2>/dev/null)]"
printf '127.0.0.1\tlocalhost ctfenv\n::1\tlocalhost ip6-localhost ip6-loopback\n' > "$WORK/hosts"
SAVE=("${EXTRA[@]}"); EXTRA+=(--ro-bind "$WORK/hosts" /etc/hosts)
echo "with --ro-bind hosts /etc/hosts: [$(sbx "$STATE" 'getent hosts localhost | head -1; python3 -c "import socket; s=socket.socket(); s.bind((\"localhost\",0)); s.listen(1); print(\"bind localhost ok\")"' | tr '\n' ' ')]"
EXTRA=("${SAVE[@]}")
echo "sudo -n true: [$(sbx "$STATE" 'sudo -n true; echo rc=$?' | tr '\n' ' ')]"
echo "ls -A ~ inside: [$(sbx "$STATE" 'ls -A ~ | tr "\n" " "')]"
echo "setuid/setgid files in image: $(find "$ROOTFS" -xdev -perm /6000 -type f 2>/dev/null | wc -l)"

echo; echo "==== SUMMARY $(date -u +%FT%TZ)"
for i in $(seq 11); do printf '%-3s %s\n' "$i" "${RES[$i]:-NOT RUN}"; done
rm -rf "$WORK"
