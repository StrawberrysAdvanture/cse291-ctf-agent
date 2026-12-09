#!/bin/bash
# build_rootfs.sh -- rootless build of the ctfenv-offline image without Docker and without root.
#
# Method: Charliecloud ch-image (fully unprivileged; --force=seccomp fakes chown/setuid-style
# syscalls inside a single-uid user namespace). Builds `ctfenv` from Dockerfile, then
# `ctfenv-offline` from sandbox/Dockerfile.offline, and links the unpacked image tree to
# $P/sandbox/rootfs. Also installs bubblewrap (conda-forge) at $P/tools/bin/bwrap.
#
# Usage:  build_rootfs.sh [INPUT_DIR]
#   INPUT_DIR holds the three inputs: Dockerfile, entrypoint.sh, sandbox/Dockerfile.offline
#   (default $P/sandbox/inputs). Every stage is skipped when its output already exists, so a
#   failed run can be re-run after a fix. Run it inside tmux; it takes ~30-40 min.
# Environment knobs: CTF291_ROOT (project dir), CTF291_CPUS (taskset list, 16 CPUs),
#   CTF291_FRESH=1 (rebuild both images even if present).
set -euo pipefail

P=${CTF291_ROOT:-${CTF_PROJECT_DIR}}
IN=$(readlink -f "${1:-$P/sandbox/inputs}")
CPUS=${CTF291_CPUS:-40-55}

# Pin to 16 CPU threads and low priority on the shared host (re-exec once).
if [ -z "${CTF291_PINNED:-}" ]; then
  export CTF291_PINNED=1
  exec taskset -c "$CPUS" nice -n 10 bash "$0" "$@"
fi

# ---- exact tool versions -------------------------------------------------------------------
CONDA=${CTF291_CONDA:-<data dir>/miniconda3/bin/conda}
CONDA_SPECS="python=3.12.16 lark=1.3.1 requests=2.34.2 bubblewrap=0.13.1"
CH_VER=0.38
CH_URL=https://github.com/hpc/charliecloud/releases/download/v$CH_VER/charliecloud-$CH_VER.tar.gz
CH_SHA256=1a3766d57ff4db9c65fd5c561bbaac52476c9a19fa10c1554190912a03429b7a
# --------------------------------------------------------------------------------------------

# Keep every cache, temp dir and tool state inside the project (never $HOME).
export TMPDIR=$P/cache/tmp XDG_CACHE_HOME=$P/cache/xdg PIP_CACHE_DIR=$P/cache/pip \
       CONDA_PKGS_DIRS=$P/cache/conda-pkgs HOME=$P/cache/home \
       CH_IMAGE_STORAGE=$P/sandbox/chstore
mkdir -p "$TMPDIR" "$XDG_CACHE_HOME" "$PIP_CACHE_DIR" "$CONDA_PKGS_DIRS" "$HOME" \
         "$P/tools/bin" "$P/src" "$P/logs"
ENV_DIR=$P/tools/chenv
CH_DIR=$P/tools/charliecloud
TIMES=$P/logs/build_times.txt

stamp() { echo "[$(date -u +%FT%TZ)] $*"; echo "$(date -u +%FT%TZ) $(date +%s) $*" >> "$TIMES"; }

for f in Dockerfile entrypoint.sh sandbox/Dockerfile.offline; do
  [ -f "$IN/$f" ] || { echo "missing input: $IN/$f" >&2; exit 2; }
done
stamp "start inputs=$IN cpus=$CPUS nproc=$(nproc)"

# 1. Python (for ch-image) + bubblewrap, in a conda prefix env.
if [ ! -x "$ENV_DIR/bin/python3" ] || [ ! -x "$ENV_DIR/bin/bwrap" ]; then
  stamp "conda env: $CONDA_SPECS"
  "$CONDA" create -y -p "$ENV_DIR" -c conda-forge --override-channels $CONDA_SPECS
fi
ln -sfn "$ENV_DIR/bin/bwrap" "$P/tools/bin/bwrap"
"$P/tools/bin/bwrap" --version

# 2. Charliecloud from the release tarball.
if [ ! -x "$CH_DIR/bin/ch-image" ]; then
  stamp "charliecloud $CH_VER"
  cd "$P/src"
  [ -f "charliecloud-$CH_VER.tar.gz" ] || curl -fsSL -o "charliecloud-$CH_VER.tar.gz" "$CH_URL"
  got=$(sha256sum "charliecloud-$CH_VER.tar.gz" | cut -d' ' -f1); echo "sha256 $got"
  if [ -n "$CH_SHA256" ] && [ "$got" != "$CH_SHA256" ]; then echo "sha256 mismatch" >&2; exit 3; fi
  rm -rf "charliecloud-$CH_VER"; tar xzf "charliecloud-$CH_VER.tar.gz"
  cd "charliecloud-$CH_VER"
  PATH=$ENV_DIR/bin:$PATH ./configure --prefix="$CH_DIR" --with-python="$ENV_DIR/bin/python3"
  make -j16
  make install
fi
export PATH=$CH_DIR/bin:$ENV_DIR/bin:$PATH
ch-image --version
echo "ch-run seccomp feature: $(ch-run --feature seccomp >/dev/null 2>&1 && echo yes || echo no)"

# 3. Build context. The Dockerfiles are used as given except for two inserted RUN lines:
#  a) archive.ubuntu.com ran at ~0.6-3 MB/s from this host, so apt is pointed at a fast mirror
#     for the build (one RUN after FROM in Dockerfile) and the original sources.list is restored
#     by one RUN appended to Dockerfile.offline. CTF291_APT_MIRROR= (empty) disables this.
#  b) Under ch-image the c3-ctf/ctftools install.sh step fails inside (its `sudo apt-get` calls
#     die with "Could not switch group", lsb_release is missing) and leaves a malformed
#     /etc/apt/sources.list.d/docker.list plus kali/metasploit lists and an apt pin that break
#     every later apt-get. One RUN after `FROM ctfenv` in Dockerfile.offline removes them.
MIRROR=${CTF291_APT_MIRROR-http://mirrors.ocf.berkeley.edu/ubuntu}
CLEAN='RUN rm -f /etc/apt/sources.list.d/docker.list /etc/apt/sources.list.d/kali.list /etc/apt/sources.list.d/metasploit-framework.list /etc/apt/preferences'
W=$P/sandbox/work
rm -rf "$W"; mkdir -p "$W/sandbox"
cp "$IN/entrypoint.sh" "$W/entrypoint.sh"
if [ -n "$MIRROR" ]; then
  awk -v m="$MIRROR" '{print} /^FROM /{print "RUN cp /etc/apt/sources.list /etc/apt/sources.list.orig && sed -i -E \"s#http://(archive|security)\\.ubuntu\\.com/ubuntu/?#" m "/#g\" /etc/apt/sources.list"}' \
    "$IN/Dockerfile" > "$W/Dockerfile"
  { awk -v c="$CLEAN" '{print} /^FROM /{print c}' "$IN/sandbox/Dockerfile.offline"
    echo 'RUN mv /etc/apt/sources.list.orig /etc/apt/sources.list'; } > "$W/sandbox/Dockerfile.offline"
else
  cp "$IN/Dockerfile" "$W/Dockerfile"
  awk -v c="$CLEAN" '{print} /^FROM /{print c}' "$IN/sandbox/Dockerfile.offline" > "$W/sandbox/Dockerfile.offline"
fi
diff "$IN/Dockerfile" "$W/Dockerfile" || true
diff "$IN/sandbox/Dockerfile.offline" "$W/sandbox/Dockerfile.offline" || true

# 4. ctfenv from Dockerfile (context = work dir, for COPY entrypoint.sh).
have_img() { [ -f "$P/sandbox/.done-$1" ]; }  # marker written only after a successful build
if [ -n "${CTF291_FRESH:-}" ] || ! have_img ctfenv; then rm -f "$P/sandbox/.done-ctfenv-offline"
  stamp "build ctfenv"
  ch-image build --force=seccomp -t ctfenv -f "$W/Dockerfile" "$W"
  touch "$P/sandbox/.done-ctfenv"; stamp "built ctfenv"
fi

# 5. ctfenv-offline from sandbox/Dockerfile.offline (FROM ctfenv).
if [ -n "${CTF291_FRESH:-}" ] || ! have_img ctfenv-offline; then
  stamp "build ctfenv-offline"
  ch-image build --force=seccomp -t ctfenv-offline -f "$W/sandbox/Dockerfile.offline" "$W"
  touch "$P/sandbox/.done-ctfenv-offline"; stamp "built ctfenv-offline"
fi

# 6. Deliverable link + manifests.
IMG=$CH_IMAGE_STORAGE/img/ctfenv-offline
[ -d "$IMG/usr" ] || { echo "image dir not found: $IMG" >&2; ls "$CH_IMAGE_STORAGE/img" >&2; exit 4; }
ln -sfn "$IMG" "$P/sandbox/rootfs"
# Shared host: the tree is owned by the builder's uid, so setuid bits (sudo, dbus helper) would be
# setuid-to-builder on the host, and world-writable dirs (/tmp, /var/tmp, /run/lock,
# /var/cache/sympow/...) would let other host users plant files. Neither works inside bwrap
# (no_new_privs; those dirs are tmpfs/bind-mounted or read-only), so strip both.
find "$IMG" -xdev -type f -perm /6000 -print -exec chmod u-s,g-s {} +
find "$IMG" -xdev -type d -perm -0002 -print -exec chmod o-w {} +
# /etc/hosts in the image is empty (as in Docker images); for the recommended
# `--ro-bind $P/sandbox/hosts /etc/hosts` so that `localhost` resolves inside the sandbox.
printf '127.0.0.1\tlocalhost ctfenv\n::1\tlocalhost ip6-localhost ip6-loopback\n' > "$P/sandbox/hosts"
dpkg-query --admindir="$IMG/var/lib/dpkg" -W -f '${Package}:${Architecture}\t${Version}\n' \
  > "$P/sandbox/manifest-dpkg.txt"
"$P/tools/bin/bwrap" --unshare-all --uid 1000 --gid 1000 --ro-bind "$IMG" / --proc /proc --dev /dev \
  --tmpfs /tmp --clearenv --setenv PATH /usr/bin:/bin --setenv HOME /tmp \
  /home/ctfplayer/.ctfenv/bin/python3 -m pip freeze --all > "$P/sandbox/manifest-pip.txt" || true
stamp "done size=$(du -sh "$IMG" | cut -f1) storage=$(du -sh "$CH_IMAGE_STORAGE" | cut -f1)"
