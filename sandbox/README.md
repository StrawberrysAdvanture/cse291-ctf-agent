# Rootless sandbox

The experiments on the `autoresearch` branch ran on a shared lab GPU server where Docker is
installed but ordinary accounts may not use it. The agent's commands therefore run in a
container made with Linux user namespaces (bubblewrap), which needs neither root nor a
daemon. With Docker available the original path still works: leave `CTF_SANDBOX` unset.

## What the agent can reach

| | Docker setup (original) | Rootless sandbox |
|---|---|---|
| Image | `ctfenv` (`Dockerfile`) | `ctfenv-offline` = `ctfenv` + `sandbox/Dockerfile.offline`, unpacked to a directory |
| Root filesystem | writable | read-only |
| Home `/home/ctfplayer` and `/tmp` | container lifetime | fresh per attempt segment, kept between commands |
| Network | Docker network `ctfnet` | none: empty network namespace, loopback only |
| Installing software | `sudo apt-get`, `pip` | not possible; common tools are preinstalled in the image |
| Processes | persist between commands | each command has its own PID namespace; nothing outlives it |
| Challenge services | started with `docker compose` | not supported: file-only challenges only |
| Answer keys | on the host only | on the host only; no host path is mounted |

The challenge directory of the benchmark often holds `solve.py`, `flag.txt` or a README with
the flag next to the handout files. Only the files listed in `challenge.json` are copied
into the sandbox. The Ghidra tools, which run on the host, analyse only bytes read back
through the sandbox (or, with Docker, only the listed files); before this branch they
searched the whole challenge directory by file name.

Files cross the boundary only as byte streams through a command that runs inside the
sandbox (`BwrapSandbox.write_file`, `read_file`, `copy_in`). The harness never opens a path
under the sandbox's home from the host, so a symbolic link created by a command cannot make
the harness read or write a host file.

## Building the image without Docker

`build_rootfs.sh` in this directory is the script that built the image used for the
experiments; `BUILD-NOTES.md` records the tool versions, the build time, the image size and
every step that deviated from the two Dockerfiles. In short: Charliecloud's
`ch-image build --force=seccomp` builds `Dockerfile` and then `sandbox/Dockerfile.offline`
as an unprivileged user, and the resulting image directory is used as `CTF_ROOTFS`.
`smoke_test.sh` checks the result: tools present, no network, no host files, read-only
root, writable home, processes killed on timeout.

## Running the harness in the sandbox

```
export CTF_SANDBOX=bwrap
export CTF_ROOTFS=/path/to/rootfs              # unpacked ctfenv-offline image
export CTF_SANDBOX_HOMES=/path/to/scratch      # per-attempt state is created and removed here
export CTF_BWRAP=/path/to/bwrap                # default: bwrap on PATH
export CTF_GHIDRA=/path/to/ghidra_11.0.1_PUBLIC/support/analyzeHeadless
export CTF_JAVA_HOME=/path/to/jdk17            # Ghidra 11 needs JDK 17
export CTF_DECOMP_CACHE=/path/to/decomp-cache  # Ghidra results, shared by all attempts
python llm_ctf_solve.py --dataset <dataset.json> --challenge <name> --config config/a6000/base.yaml \
    --api-endpoint http://127.0.0.1:18291/v1 --logfile out.json --model-call-budget 20
```

`experiments/run_matrix.py` sets these from the `env:` section of a plan file.
