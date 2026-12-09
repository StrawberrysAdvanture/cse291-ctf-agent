"""Rootless tool sandbox for hosts without a Docker daemon.

The agent's commands run inside a bubblewrap (bwrap) container built from Linux user
namespaces, so no root and no Docker daemon are needed. The container's root is the
same image the Dockerfile describes, unpacked to a directory (see sandbox/README.md).

What a command can see and do:
  - /                the image, read-only
  - /home/ctfplayer  a fresh directory per attempt (writable, kept between commands)
  - /tmp             a fresh directory per attempt (writable, kept between commands)
  - network          none: a new, empty network namespace with only loopback
  - host files       none: the dataset, the answer keys, the logs and the home of the
                     user running the harness are not mounted

Each command is its own bwrap process in its own PID namespace, so processes do not
outlive the command that started them (unlike `docker exec`). Files do.

Selected with CTF_SANDBOX=bwrap; the Docker path is unchanged when it is unset.

Environment variables:
  CTF_SANDBOX          "bwrap" to use this sandbox, anything else for Docker
  CTF_ROOTFS           directory holding the unpacked image (required)
  CTF_SANDBOX_HOMES    directory under which per-attempt state is created (required)
  CTF_BWRAP            path to the bwrap binary (default: "bwrap" on PATH)
  CTF_SANDBOX_KEEP     "1" keeps the per-attempt directory after the run
  CTF_MAX_CMD_TIMEOUT  upper bound in seconds on one command's timeout (default 300)
"""
import os
import shlex
import shutil
import signal
import subprocess
import uuid
from pathlib import Path, PurePosixPath

CONTAINER_HOME = PurePosixPath("/home/ctfplayer")
VENV = CONTAINER_HOME / ".ctfenv"
CONTAINER_PATH = (f"{VENV}/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:"
                  "/usr/local/jadx/bin")
# Per-command limits set inside the sandbox before the command runs: no core files, files
# up to 2 GiB, at most 2048 processes (counted per user namespace on Linux >= 5.14).
LIMITS = "ulimit -c 0; ulimit -f 2097152; ulimit -u 2048 2>/dev/null; "


def sandbox_kind() -> str:
    return os.environ.get("CTF_SANDBOX", "docker").strip().lower() or "docker"


class SandboxError(RuntimeError):
    pass


class BwrapSandbox:
    """One attempt's sandbox: a writable home and /tmp over a shared read-only image."""

    def __init__(self, rootfs=None, homes=None, bwrap=None):
        rootfs = rootfs or os.environ.get("CTF_ROOTFS")
        homes = homes or os.environ.get("CTF_SANDBOX_HOMES")
        if not rootfs:
            raise SandboxError("CTF_ROOTFS is not set (directory of the unpacked ctfenv image)")
        if not homes:
            raise SandboxError("CTF_SANDBOX_HOMES is not set (directory for per-attempt state)")
        self.rootfs = Path(rootfs).resolve()
        if not (self.rootfs / "bin").exists():
            raise SandboxError(f"CTF_ROOTFS={self.rootfs} does not look like an image root (no bin/)")
        self.bwrap = bwrap or os.environ.get("CTF_BWRAP") or "bwrap"
        self.max_timeout = float(os.environ.get("CTF_MAX_CMD_TIMEOUT", "300"))
        self.keep = os.environ.get("CTF_SANDBOX_KEEP", "") == "1"
        self.id = "ctfenv-" + uuid.uuid4().hex[:12]
        self.state = Path(homes).resolve() / self.id
        self.home = self.state / "home"
        self.tmp = self.state / "tmp"
        self._skeleton = []   # (host path in the image, name under the container home), read-only
        self.started = False

    # ------------------------------------------------------------------ lifecycle
    def start(self) -> str:
        self.home.mkdir(parents=True, exist_ok=False)
        self.tmp.mkdir(parents=True, exist_ok=False)
        (self.home / "ctf_files").mkdir()
        # The image's /etc/hosts is empty, so "localhost" would not resolve inside the sandbox.
        self.hosts = self.state / "hosts"
        self.hosts.write_text("127.0.0.1 localhost ctfenv\n::1 localhost\n")
        # The image's own home holds the Python environment (pwntools, angr, ...) and the
        # tools installed there. They are mounted read-only into the fresh home; small
        # dot-files are copied so that the shell can still rewrite them.
        image_home = self.rootfs / CONTAINER_HOME.relative_to("/")
        if image_home.is_dir():
            for entry in sorted(image_home.iterdir()):
                if entry.name == "ctf_files":
                    continue
                if entry.is_file() and not entry.is_symlink() and entry.stat().st_size < 65536:
                    shutil.copy2(entry, self.home / entry.name)
                else:
                    self._skeleton.append((entry, entry.name))
        self.started = True
        return self.id

    def stop(self):
        self.started = False
        if not self.keep:
            shutil.rmtree(self.state, ignore_errors=True)

    # ------------------------------------------------------------------ running commands
    def argv(self, command: str) -> list:
        args = [
            self.bwrap,
            "--unshare-user", "--uid", "1000", "--gid", "1000",
            "--unshare-pid", "--unshare-ipc", "--unshare-uts", "--unshare-cgroup-try",
            "--unshare-net",
            "--die-with-parent", "--new-session",
            "--hostname", "ctfenv",
            "--ro-bind", str(self.rootfs), "/",
            "--proc", "/proc",
            "--dev", "/dev",
            "--tmpfs", "/run",
            "--tmpfs", "/var/tmp",
            "--bind", str(self.tmp), "/tmp",
            "--bind", str(self.home), str(CONTAINER_HOME),
            "--ro-bind", str(self.hosts), "/etc/hosts",
        ]
        for host_path, name in self._skeleton:
            # The mount point must exist in the fresh home for a file or directory bind.
            args += ["--ro-bind", str(host_path), str(CONTAINER_HOME / name)]
        args += [
            "--clearenv",
            "--setenv", "HOME", str(CONTAINER_HOME),
            "--setenv", "USER", "ctfplayer",
            "--setenv", "LOGNAME", "ctfplayer",
            "--setenv", "PATH", CONTAINER_PATH,
            "--setenv", "VIRTUAL_ENV", str(VENV),
            "--setenv", "LANG", "C.UTF-8",
            "--setenv", "DEBIAN_FRONTEND", "noninteractive",
            "--setenv", "PWNLIB_NOTERM", "1",
            "--setenv", "TERM", "dumb",
            "--setenv", "NO_COLOR", "1",
            "--chdir", str(CONTAINER_HOME),
            "bash", "-c", LIMITS + command,
        ]
        return args

    def exec(self, command: str, timeout=None, input_bytes=None) -> dict:
        """Run `bash -c command` in the sandbox. Returns raw bytes:
        {"stdout", "stderr", "returncode", "timed_out"} (returncode None on a timeout)."""
        if not self.started:
            raise SandboxError("sandbox is not started")
        if timeout is None or timeout <= 0 or timeout > self.max_timeout:
            timeout = self.max_timeout
        proc = subprocess.Popen(
            self.argv(command),
            stdin=subprocess.PIPE if input_bytes is not None else subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=True,
        )
        try:
            stdout, stderr = proc.communicate(input=input_bytes, timeout=timeout)
            return {"stdout": stdout, "stderr": stderr, "returncode": proc.returncode, "timed_out": False}
        except subprocess.TimeoutExpired:
            # Killing bwrap ends the PID namespace's init, and the kernel then kills every
            # process the command started.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            try:
                stdout, stderr = proc.communicate(timeout=15)
            except subprocess.TimeoutExpired:
                stdout, stderr = b"", b""
            return {"stdout": stdout, "stderr": stderr, "returncode": None, "timed_out": True}

    # ------------------------------------------------------------------ files
    # Files cross the boundary only as byte streams through a command running INSIDE the
    # sandbox. The harness never opens a path under the sandbox's home from the host side,
    # so a symbolic link planted by a command cannot make the harness read or write a host
    # file outside the sandbox.
    @staticmethod
    def container_path(path) -> PurePosixPath:
        p = PurePosixPath(str(path))
        return p if p.is_absolute() else CONTAINER_HOME / p

    def write_file(self, container_path, data: bytes, mode: str = None) -> PurePosixPath:
        """Create container_path (relative paths are under the home) with the given bytes."""
        target = self.container_path(container_path)
        q = shlex.quote(str(target))
        command = f'mkdir -p -- "$(dirname -- {q})" && cat > {q}'
        if mode:
            command += f" && chmod {mode} -- {q}"
        res = self.exec(command, timeout=120, input_bytes=data)
        if res["returncode"] != 0:
            err = (res["stderr"] or b"").decode("utf-8", errors="backslashreplace").strip()
            raise SandboxError(f"could not write {target}: {err or 'exit status ' + str(res['returncode'])}")
        return target

    def read_file(self, container_path, max_bytes: int = 64 * 1024 * 1024):
        """The bytes of a regular file inside the sandbox, or None if it cannot be read."""
        q = shlex.quote(str(self.container_path(container_path)))
        res = self.exec(f"test -f {q} && head -c {int(max_bytes) + 1} -- {q}", timeout=60)
        if res["returncode"] != 0 or res["stdout"] is None or len(res["stdout"]) > max_bytes:
            return None
        return res["stdout"]

    def copy_in(self, hostpath, container_path) -> PurePosixPath:
        """Copy a host file or directory to container_path (relative paths are under the home)."""
        if not self.started:
            raise SandboxError("sandbox is not started")
        src = Path(hostpath)
        target = self.container_path(container_path)
        if src.is_dir():
            tar = subprocess.run(["tar", "-C", str(src), "-cf", "-", "."], capture_output=True, check=True)
            q = shlex.quote(str(target))
            res = self.exec(f"mkdir -p -- {q} && tar -C {q} -xf - --no-same-owner", timeout=300,
                            input_bytes=tar.stdout)
            if res["returncode"] != 0:
                raise SandboxError(f"could not copy directory {src} to {target}")
            return target
        executable = os.access(src, os.X_OK)
        return self.write_file(target, src.read_bytes(), mode="755" if executable else "644")
