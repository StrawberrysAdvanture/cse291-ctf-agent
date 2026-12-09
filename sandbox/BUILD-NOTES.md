# ctfenv-offline: rootless build notes

Built 2026-12-09 (22:12-22:48 UTC) on <gpu host> (Ubuntu 22.04.4, kernel 5.15.0-97). The account has
no Docker access, no root and no newuidmap. The build script is `sandbox/build_rootfs.sh`. All paths
below are relative to `<project dir>/`.

## Result

| item | value |
|---|---|
| method | Charliecloud `ch-image build --force=seccomp` (rung A of the plan); B and C were not needed |
| image tree | `sandbox/rootfs` -> `sandbox/chstore/img/ctfenv-offline` (plain directory, owned by our uid) |
| bubblewrap | `tools/bin/bwrap` -> `tools/chenv/bin/bwrap`, conda-forge bubblewrap 0.13.1, not setuid |
| image size | 6.2 GB (`du -sh` of the image tree) |
| storage used | 16 GB in `sandbox/chstore` (ubuntu, ctfenv and ctfenv-offline trees plus the git build cache) |
| build time | tools 31 s; ctfenv 21 min (about 10 min of that was pip downloading from PyPI at 0.1-0.3 MB/s); ctfenv-offline 1 min 47 s. Wall clock including the failed attempts: 36 min. |
| smoke test | `sandbox/smoke_test.sh` produced `logs/sandbox_smoke.log`; 11 of 11 tests pass |
| manifests | `sandbox/manifest-dpkg.txt` (1235 packages), `sandbox/manifest-pip.txt` (venv pip freeze) |
| build log | `logs/ctf291_build.log`, stage times in `logs/build_times.txt` |

## Tool versions (pinned in build_rootfs.sh)

- Charliecloud 0.38 release tarball, sha256 `1a3766d57ff4db9c65fd5c561bbaac52476c9a19fa10c1554190912a03429b7a`,
  installed in `tools/charliecloud`. ch-run is built with seccomp support, ch-image uses its bundled Lark,
  and the build cache is on (host git 2.34.1).
- conda prefix env `tools/chenv`, conda-forge only: python 3.12.16, lark 1.3.1, requests 2.34.2, bubblewrap 0.13.1.
- Base image `ubuntu:22.04` from Docker Hub, amd64 manifest
  `sha256:b682e31336cc8e0a73ed91ab32b7a95e32591c5ff09994490a20accf9b3600f9`, single layer `sha256:ba082564e6...`.
  The script pulls the `ubuntu:22.04` tag and does not pin it.
- The Dockerfiles do not pin apt or PyPI versions. The installed versions are in the two manifests. Highlights: venv
  Python 3.10.12, pwntools 4.15.1, angr 9.2.213, gmpy2 2.3.2, z3-solver 4.13.0.0, radare2 5.8.8, jadx 1.4.7,
  SageMath 9.5, tshark 3.6.2.

## What the script does

1. Re-executes itself under `taskset -c 40-55 nice -n 10` (16 CPU threads). TMPDIR, XDG_CACHE_HOME, the pip
   cache, the conda package cache, HOME and CH_IMAGE_STORAGE all point inside the project directory.
2. Creates the conda env and links `tools/bin/bwrap`.
3. Downloads Charliecloud, checks the sha256, then configures, builds and installs it.
4. Writes the build context `sandbox/work/`: the two Dockerfiles with the inserted lines described below, plus entrypoint.sh.
5. Runs `ch-image build --force=seccomp -t ctfenv -f work/Dockerfile work`, then the same for `ctfenv-offline`
   from `work/sandbox/Dockerfile.offline`. It writes the marker `sandbox/.done-<image>` only after a build
   succeeds. A re-run skips the finished stages.
6. Links `sandbox/rootfs`, hardens the tree (see deviation 5), writes `sandbox/hosts`, and writes the manifests.

Inputs in `sandbox/inputs/`: `Dockerfile`, `entrypoint.sh` and `sandbox/Dockerfile.offline`, copied from
the repository. `Dockerfile.offline` is the repository's current version, whose package RUN starts with
`rm -f /etc/apt/sources.list.d/docker.list &&`. The earlier version is kept as
`sandbox/inputs/sandbox/Dockerfile.offline.original`.

## Deviations from the Dockerfiles

1. **apt mirror during the build.** archive.ubuntu.com delivered 0.6-3 MB/s from this host. The first
   attempt needed about 17 min for the 1.28 GB download, and it was stopped. mirrors.ocf.berkeley.edu
   delivered about 22 MB/s. The script inserts one RUN after `FROM ubuntu:22.04`. That RUN saves
   `/etc/apt/sources.list` as `sources.list.orig` and points archive.ubuntu.com and security.ubuntu.com
   at the mirror. One RUN appended at the end of Dockerfile.offline restores the original file, so the
   final image has the stock sources.list. Setting `CTF291_APT_MIRROR=` (empty) builds without this change.
2. **The ctftools step (`curl .../c3-ctf/ctftools/.../install.sh | sh`) ran but installed almost nothing.**
   - Its own `sudo apt-get` calls fail with "Method gave invalid 400 URI Failure message: Could not
     switch group". ch-image adds `-o APT::Sandbox::User=root` only to apt-get commands written in the
     Dockerfile, not to commands inside a piped script. As a result, `apt-get upgrade`, gpg and
     lsb-release are not installed.
   - Because lsb_release is missing, the script writes a malformed `/etc/apt/sources.list.d/docker.list`.
     It also adds kali.list, metasploit-framework.list and an `/etc/apt/preferences` pin. From then on,
     every apt-get in the image fails.
   - The base-package install (metasploit-framework, aircrack-ng, exiftool, binwalk, wfuzz, openvpn,
     docker-ce, torbrowser-launcher) fails, and so does the Kali install (steghide, john, seclists,
     wordlists, hashcat).
   - The script's `sudo python3 -m pip install shodan` succeeds and installs into the system Python
     (`/usr/local/bin/shodan`, tldextract).
   - git is missing, so sherlock is skipped. The script still leaves a broken wrapper at
     `/usr/local/bin/sherlock`.
   - Cutter: the GitHub API returned no AppImage URL, so nothing was installed.

   Under Docker, where sudo and apt work, this step probably installs some of the packages listed above.
   This image does not have them, apart from exiftool, binwalk and steghide, which come from Dockerfile.offline.
3. **One RUN inserted after `FROM ctfenv` in Dockerfile.offline**:
   `rm -f /etc/apt/sources.list.d/{docker,kali,metasploit-framework}.list /etc/apt/preferences`.
   The repository's own fix removes only docker.list. With kali.list and metasploit-framework.list still in
   place, `apt-get update` would contact archive-4.kali.org and apt.metasploit.com. Whether those keys are
   trusted was not tested, so the safer cleanup is kept. After it runs, the repository's `rm -f docker.list`
   does nothing.
4. **`USER` is ignored by ch-image** ("warning: not supported, ignored: USER instruction"). Every RUN after
   `USER ctfplayer` ran as the namespace's root with HOME=/root, not as uid 1000. The effects:
   - The pip cache (166 MB) is in `/root/.cache`, not `/home/ctfplayer/.cache`.
   - The ctftools step ran as root (see deviation 2).
   - Ownership is unaffected in practice. `--force=seccomp` fakes chown, so every file is owned by the
     builder's host uid, which the harness maps to 1000. Inside the sandbox the whole tree shows as owned
     by ctfplayer, and every file is readable: 0 unreadable files; the only `! -readable` hits are 423
     dangling symlinks that ship with Ubuntu packages.
   - The last RUN of Dockerfile.offline used the venv pip. The PATH from the base image's ENV is
     inherited, and the log shows "Requirement already satisfied ... in ./.ctfenv/lib/python3.10/site-packages".
     It installed numpy 2.2.6, pillow 12.3.0, r2pipe 2.1.0 and scapy 2.8.0 into the venv.
5. **Post-build hardening of ctfenv-offline only.** The tree belongs to our uid on a shared host.
   - The setuid bits on `/usr/bin/sudo` and `dbus-daemon-launch-helper` would make them setuid to our
     account. The script strips them.
   - Five world-writable directories (`/tmp`, `/var/tmp`, `/run/lock`, `/var/cache/sympow/datafiles`,
     `.../le64`) would let other host users plant files in the image. The script removes o+w from them.
   - Neither change has an effect inside bwrap: no_new_privs blocks setuid, and those directories are
     tmpfs, bind-mounted or read-only there.
   - The `ctfenv` image is untouched and still has both the setuid bits and the world-writable directories.
6. sudo does not work in the sandbox ("no new privileges" flag; `/etc/sudo.conf` owned by uid 1000), as expected.
7. No package was dropped. Every package named in either Dockerfile is installed.

## Problems hit during the build

- Attempt 1 was stopped by hand after 4 min of slow apt download, to switch to the mirror (deviation 1).
- Attempt 2: the script used `ch-image list` to test whether an image already existed. That list also
  shows the partial `ctfenv` left by the stopped run, so the script skipped to `ctfenv-offline`, whose
  `FROM ctfenv` failed and was rolled back. The fix is the `.done-<image>` markers.
- Attempt 3 built ctfenv in 21 min, then failed at Dockerfile.offline's `apt-get update` with "Malformed
  entry 1 in list file /etc/apt/sources.list.d/docker.list" (deviation 2). Fixed by deviation 3.
- Attempt 4, run with the repository's updated Dockerfile.offline, failed with "can't mkdir:
  usr/share/icons/hicolor/24x24/mimetypes: File exists". The cause was the partial ctfenv-offline worktree
  left by the stopped attempt. `ch-image delete ctfenv-offline` cleared it, and attempt 5 succeeded.

## Harness command shape: findings (details in logs/sandbox_smoke.log)

- **`localhost` does not resolve.** The image's `/etc/hosts` is empty, as in every Docker image; Docker
  supplies the file at run time. So `getent hosts localhost` returns nothing, and pwntools `remote('localhost', p)`
  would fail. Add `--ro-bind <project dir>/sandbox/hosts /etc/hosts`. The file
  contains `127.0.0.1 localhost ctfenv` and `::1 localhost ip6-localhost ip6-loopback`. With this bind,
  binding to `localhost` was tested and works.
- **The per-entry `--ro-bind` rule catches `ctf_files`.** `~/ctf_files` is an empty directory in the
  image (`RUN mkdir ctf_files`), so the rule bind-mounts it read-only over `$STATE/home/ctf_files`. Tested:
  a file staged in `$STATE/home/ctf_files` is invisible inside, and `touch ~/ctf_files/x` fails with EROFS.
  Exclude `ctf_files` from the rule. Of the image's home entries, only `.ctfenv` needs a ro-bind; the rest
  are small dot-files.
- **`ulimit -u 2048` works on kernel 5.15.** RLIMIT_NPROC is counted per user namespace, so the limit
  applies only to the sandbox's own processes. Our 400+ host tasks do not count against it. Inside, 50
  forks succeed. A fork loop fails with EAGAIN after 2046 children, about 2048 sandbox processes in total.
- **Timing:** bwrap startup with `true` takes about 10 ms; `import pwn` takes about 170 ms.
