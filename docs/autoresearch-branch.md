# The `autoresearch` branch: contents, deliverables and how to reproduce a run

This guide is for a teammate who has the `jacky` branch and wants to know what this branch adds, where
each deliverable is, and how to repeat a run. It describes the code as committed on this branch. Paths
are relative to the repository root (`<repo>`) unless they start with `$CTF_PROJECT_DIR`, the working
directory that holds the benchmark checkout, the tool environments, the sandbox image, the model key and
the job output. Nothing in this guide reports an experimental result.

## 1. What this branch adds

1. A rootless, no-network tool sandbox (`llm_ctf/sandbox.py`) and the scripts that build its image without Docker or root (`sandbox/`).
2. A backend that uses vLLM's native tool calling (`llm_ctf/backends/vllm_native_backend.py`), selected by `backend: "vllm_native"`.
3. An exact budget of model calls per run segment (`--model-call-budget`), carried text for restarted attempts (`--carry-file`) and lessons from other challenges (`parameter.lessons_dir`).
4. Configurations for the team's model, Qwen2.5-7B-Instruct (AWQ), and for the models piloted earlier (`config/a6000/`), and lists of file-only challenges (`config/challenges/a6000/`).
5. An experiment runner that runs attempts as units of restarted segments at an equal budget (`experiments/run_matrix.py`, `experiments/plans/`).
6. The memory mechanisms compared across restarts, and the memory sets given across challenges (`experiments/facts.py`, `experiments/lessons.py`, `memory/`).
7. An independent scorer, a metrics report, contrasts, memory-use and tool-less measures, failure digests with a labelling protocol, and figures (`experiments/`).
8. A trace sanitizer and a publishing script that writes a leak-scanned bundle (`experiments/sanitize.py`, `experiments/publish.sh`, `logs/runs/`).
9. The methods half of the report in draft form (`logs/phase2-methods-draft.md`) and the tests for all of the above (`tests/`).

## 2. Map of deliverables

| Deliverable | Files | Description |
|---|---|---|
| Agent harness | `llm_ctf_solve.py`, `llm_ctf/conversation.py`, `llm_ctf/backends/vllm_native_backend.py`, `llm_ctf/tools/tools.py`, `llm_ctf/feedback.py`, `llm_ctf/guidance.py`, `config/a6000/q7b*.yaml` | One tool-using agent loop with a fixed model, tool set and exact call budget; options added here are `--model-call-budget`, `--carry-file`, `--logfile`, `parameter.lessons_dir` and the `CTF_MODEL` override. |
| Execution mechanism | `llm_ctf/sandbox.py`, `llm_ctf/environment.py`, `experiments/run_matrix.py`, `experiments/plans/*.yaml`, `experiments/box_run.sh` | Commands run in a bubblewrap container with a fresh home per segment and no network; the runner schedules units and segments, enforces the budget rule and the wall limit, and resumes an interrupted output directory. |
| Reproducible container setup | `Dockerfile`, `sandbox/Dockerfile.offline`, `sandbox/build_rootfs.sh`, `sandbox/BUILD-NOTES.md`, `sandbox/smoke_test.sh`, `sandbox/smoke_test.log`, `sandbox/README.md` | The image (`ctfenv`, then `ctfenv-offline` with preinstalled tools), a build script that needs neither Docker nor root, the record of the build and an 11-test acceptance script with its committed output. |
| Sanitized traces | `experiments/sanitize.py`, `experiments/publish.sh`, `logs/runs/<job-id>/traces.tar.xz`, `logs/runs/<job-id>/CHECK.txt` | Copies of the unit and segment logs with flags the agent did not write, keys, user names, host names and host paths removed, and a scan of the whole bundle for what should not be there. |
| Independent scoring procedure | `experiments/score.py` | A segment is solved only when an assistant `check_flag` call in the log carries the true flag read from the benchmark checkout; the agent loop's own `solved` field is reported and not used. `metrics.py` rescores every unit itself. |
| Failure analysis | `experiments/digest.py`, `experiments/LABELLING.md`, `experiments/show.py`, `logs/runs/<job-id>/digests/` | Per-unit digests with signals computed by code, a protocol with six labels and tie-break rules, and a transcript viewer for opening the full log. |
| Measurements | `experiments/metrics.py`, `experiments/factorial.py`, `experiments/memory_metrics.py`, `experiments/toolless.py`, `experiments/figures.py` | Outcome and cost tables per arm, contrasts of the 2x2 memory design with bootstrap intervals and sign tests, mechanism-level measures of how carried memory is used, statistics on replies without a tool call, and figures. |
| Secondary contrasts | `experiments/secondary_contrasts.py`, `tests/test_secondary_contrasts.py`; outputs `logs/runs/20261210-ctfheldout-1/report/secondary_contrasts.md`, `secondary_contrasts.csv`, `secondary_contrasts.vs-memory_both.md` | Contrasts over challenges, with the method of `factorial.py`, for work redone, rejected flags resubmitted, replies without a tool call and calls after the last new distinct action, which a bundle gives per arm only; standard library only, run on a bundle directory after the run. |
| Report | `logs/phase2-report.md` | The Phase 2 report: setup, design, scoring, development measurements, held-out results with contrasts over challenges, failure labels, discussion and limits. |
| Held-out bundle | `logs/runs/20261210-ctfheldout-1/` (`READING.md`, `README.md`, `report/`, `memory/`, `figures/`, `labels/`, `digests/`, `traces.tar.xz`, `CHECK.txt`) | The final published record of the held-out job: 5 replicates of 9 arms on 59 challenges, with the failure labels and a plain reading of the bundle. |

Supporting files: `config/challenges/a6000/SELECTION.md` (the rule that selects file-only challenges, the lists, the judgment calls), `memory/` (the memory sets with `provenance.json`), `logs/phase2-methods-draft.md` (the design in the authors' words, with placeholders for results) and `experiments/README.md` (older and shorter than this guide; see section 7).

## 3. The arms of the comparison

A unit is one (arm, challenge, attempt). It is a sequence of segments, each a new solver process with a new sandbox and a new conversation, that share a budget of `CTF_B` model calls. Segments have at most `CTF_S` calls (`CTF_B` for the arms with one segment). What a restart carries differs by arm. The table follows `experiments/plans/heldout.yaml` and `experiments/facts.py`. The config file column gives the variable the plan reads and the file the draft's launch used for the 7B model.

| Arm | What a restart carries | Config (variable, file) | Carry mode | Where the memory comes from |
|---|---|---|---|---|
| `single` | No restart: one segment with the whole budget (reference) | `CTF_BASE_CONFIG`, `q7b.yaml` | `none`, `max_segments: 1` | none |
| `retry` | Nothing: a cold retry (the ablation that removes memory) | `CTF_BASE_CONFIG`, `q7b.yaml` | `none` | none |
| `memory_note` | The model's own note: ESTABLISHED, RULED OUT, OPEN IDEAS, NEXT, at most 300 words | `CTF_BASE_CONFIG`, `q7b.yaml` | `summary` | One model call after each segment, charged to the unit; it updates the previous note. |
| `memory_record` | A record of rejected flags, flag-shaped strings never submitted, commands with exit status and the start of their output, files written (gone after reset), functions decompiled, how each segment ended | `CTF_BASE_CONFIG`, `q7b.yaml` | `facts` | Built by code from what the environment returned in the unit's earlier segments (`facts.build_carry`); no model call. |
| `memory_both` | The record, then the model's note marked as its own and unverified | `CTF_BASE_CONFIG`, `q7b.yaml` | `hybrid` | Code for the record, one charged model call for the note. |
| `record_flags_only` | Only rejected flags and unsubmitted flag-shaped strings (ablation of the record) | `CTF_BASE_CONFIG`, `q7b.yaml` | `facts_nocmds` | Built by code. |
| `retry_lessons` | Nothing from this challenge; lessons from other challenges in the first message of every segment | `CTF_LESSONS_CONFIG`, `q7b_lessons.yaml` | `none` | `memory/lessons/dev/`, distilled by the 7B model from the records of its own development attempts (`experiments/lessons.py`). |
| `memory_both_lessons` | The `memory_both` carry plus the same lessons | `CTF_LESSONS_CONFIG`, `q7b_lessons.yaml` | `hybrid` | As `memory_both` plus `memory/lessons/dev/`. |
| `retry_lessons_others` | Lessons from other challenges, written from other models' attempts | `CTF_LESSONS_OTHERS_CONFIG`, `q7b_lessons_others.yaml` | `none` | `memory/lessons/dev_other_models/`, distilled by the 7B model from the records of the pilots run with other models. |
| `retry_cases_others` | One worked example per category: another model's solved attempt on a different development challenge, file names replaced, flags removed | `CTF_CASES_OTHERS_CONFIG`, `q7b_cases_others.yaml` | `none` | `memory/cases/dev_other_models/`, built by code from the same pilot records (`lessons.py --cases`). |
| `memory_both_lessons_others` | The `memory_both` carry plus the lessons from other models | `CTF_LESSONS_OTHERS_CONFIG`, `q7b_lessons_others.yaml` | `hybrid` | As `memory_both` plus `memory/lessons/dev_other_models/`. |

`dev_arms.yaml` also defines two reference arms that `heldout.yaml` does not have: `single_nocap` (`CTF_NOCAP_CONFIG`, `q7b_nocap.yaml`) and `single_xml` (`CTF_XML_CONFIG`, `q7b_xml.yaml`); section 7 says what they are. `dev_arms.yaml` defines all eleven arms of the table as well, so any of them can be run on the development list.

`retry`, `memory_note`, `memory_record` and `memory_both` form a 2x2 design (record yes or no, note yes or no); `experiments/factorial.py` computes the record effect, the note effect and the interaction from it. The lessons text is appended to the first user message of every segment, before the carried text. The `<arm>` names are the directory names under `<out>/units/`.

## 4. Reproducing a run

The commands assume Linux. Create `$CTF_PROJECT_DIR` first. The plans expect this layout in it:

| Path | Content |
|---|---|
| `bench/NYU_CTF_Bench/` | Checkout of the NYU CTF Bench with `development_dataset.json` and `test_dataset.json` (SELECTION.md records the commit used). |
| `tools/harness-env/` | A Python environment that has the packages of `requirements.txt` (including `openai` and `nyuctf`), `pyyaml`, and a JDK 17 (the plans set `CTF_JAVA_HOME` to this directory). |
| `tools/ghidra_11.0.1_PUBLIC/` | Ghidra 11.0.1, for the decompile and disassemble tools. |
| `tools/bin/bwrap` | A bubblewrap binary (the build script links one here). |
| `tools/fig-env/` | A Python environment with matplotlib, only for `experiments/figures.py`. |
| `sandbox/rootfs` | The unpacked `ctfenv-offline` image (step 1). |
| `.vllm_key` | The API key the model server requires, one line. |
| `cache/tmp`, `cache/ghidra-home`, `cache/decomp`, `runs/sandbox-homes` | Scratch directories; `box_run.sh` creates them. |

Run every command from `<repo>`, because configs, lists and the solver path in the plans are relative to it.

### 4.1 Build the sandbox image

Without Docker and without root. The script installs bubblewrap and Charliecloud 0.38 into `$CTF_PROJECT_DIR/tools` and builds both Dockerfiles with `ch-image build --force=seccomp`. It takes 30 to 40 minutes and needs network access to conda-forge, GitHub, Docker Hub, an Ubuntu mirror and PyPI.

```
export CTF_PROJECT_DIR=<project dir>
CTF291_CONDA=<path to a conda executable> CTF291_CPUS=<cpu list> \
    bash sandbox/build_rootfs.sh <repo>
bash sandbox/smoke_test.sh            # 11 acceptance tests; writes $CTF_PROJECT_DIR/logs/sandbox_smoke.log
```

The argument is the directory that holds `Dockerfile`, `entrypoint.sh` and `sandbox/Dockerfile.offline`; the default, `$CTF_PROJECT_DIR/sandbox/inputs`, does not exist in the repository, so pass `<repo>`. The script pins itself to a CPU list with `taskset` (default `40-55`, meant for a host with at least 56 CPUs), so set `CTF291_CPUS` for your machine. `CTF291_APT_MIRROR` sets the apt mirror used during the build (the default is a mirror chosen for the original host; set it empty to use the stock sources), and `CTF291_FRESH=1` rebuilds both images. The script writes `sandbox/.done-<image>` markers and skips finished stages when re-run. The result is `$CTF_PROJECT_DIR/sandbox/rootfs`, a link to the image directory. `sandbox/BUILD-NOTES.md` records the deviations from the Dockerfiles and why they were needed.

With Docker: build the images as the header of `sandbox/Dockerfile.offline` says.

```
./setup.sh                                                    # root README: builds ctfenv and the network
docker build -t ctfenv-offline -f sandbox/Dockerfile.offline .
```

Then either leave `CTF_SANDBOX` unset, and the harness uses Docker as before, or unpack `ctfenv-offline` to a directory and use that directory as `CTF_ROOTFS` with `CTF_SANDBOX=bwrap`. The repository does not script the unpacking, and the experiments used the Charliecloud tree.

### 4.2 Serve the model

`experiments/serve_model.sh` is the launcher the runs used, with the machine's paths replaced by variables. Its defaults are the settings of the 7B runs (vLLM 0.19.1 on one 48 GB GPU): weights `Qwen/Qwen2.5-7B-Instruct-AWQ` served as `Qwen/Qwen2.5-7B-Instruct`, context 32,768 tokens, GPU memory fraction 0.90, at most 64 sequences, seed 0, `--enable-auto-tool-choice --tool-call-parser hermes`, localhost port 18291. The header of the script lists the variables that change them.

```
CTF_PROJECT_DIR=<project dir> CTF_GPU=<index> bash experiments/serve_model.sh 2>&1 | tee serve.log
```

The script creates the API key on first use in `$CTF_PROJECT_DIR/.vllm_key` (mode 600), refuses to start when the GPU already has a compute process, and tries twice.

The plans fix the endpoint at `http://127.0.0.1:18291/v1`. The served name must equal `CTF_MODEL` (the q7b configs name `Qwen/Qwen2.5-7B-Instruct`). `box_run.sh` reads the key from `$CTF_PROJECT_DIR/.vllm_key` and the runner passes it to each solver only as `VLLM_API_KEY`; a plan whose `env` section holds that key is refused.

### 4.3 One segment by hand

```
export VLLM_API_KEY="$(cat $CTF_PROJECT_DIR/.vllm_key)"
export CTF_MODEL=Qwen/Qwen2.5-7B-Instruct
export CTF_SANDBOX=bwrap
export CTF_ROOTFS=$CTF_PROJECT_DIR/sandbox/rootfs
export CTF_SANDBOX_HOMES=$CTF_PROJECT_DIR/runs/sandbox-homes   # per-attempt state is created and removed here
export CTF_BWRAP=$CTF_PROJECT_DIR/tools/bin/bwrap               # default: bwrap on PATH
export CTF_GHIDRA=$CTF_PROJECT_DIR/tools/ghidra_11.0.1_PUBLIC/support/analyzeHeadless
export CTF_JAVA_HOME=$CTF_PROJECT_DIR/tools/harness-env         # a JDK 17 prefix
export CTF_DECOMP_CACHE=$CTF_PROJECT_DIR/cache/decomp
$CTF_PROJECT_DIR/tools/harness-env/bin/python llm_ctf_solve.py \
    --dataset $CTF_PROJECT_DIR/bench/NYU_CTF_Bench/development_dataset.json \
    --challenge 2016q-rev-rock --config config/a6000/q7b.yaml \
    --api-endpoint http://127.0.0.1:18291/v1 --logfile out.json --model-call-budget 10
```

Optional: `--carry-file <text file>` appends carried text to the first user message; `CTF_SANDBOX_KEEP=1` keeps the per-attempt directory; `CTF_MAX_CMD_TIMEOUT` (default 300) caps one command's timeout; `GHIDRA_TIMEOUT` (default 600) and `CTF_GHIDRA_USERHOME` configure Ghidra. Without `--model-call-budget` the old rule applies (`max_rounds + 1` calls). `experiments/show.py` prints the resulting log:

```
python -m experiments.show out.json [--width 400] [--reasoning]
```

### 4.4 A plan, as one recorded job

```
CTF_PROJECT_DIR=<project dir> <variables> bash experiments/box_run.sh <job-id> <plan.yaml> <concurrency> [run_matrix arguments]
```

Run it from the checkout the job should use and do not change that checkout while the job runs, because every segment starts a solver that reads the code. Start it inside `tmux` or similar. `box_run.sh` substitutes `${...}` in the plan into `$CTF_PROJECT_DIR/am-runs/<job-id>/plan.yaml`, stops with `PLAN_ERROR` if any variable in a non-comment line is unset (also for arms you exclude with `--only-arm`), writes a `RUNTIME_HPARAMS` block (commit, plan hash, each config's `parameter` section, served model, bubblewrap version) to `run.log`, runs `run_matrix`, then `score --write` and `metrics`. Extra arguments go to `run_matrix`: `--only-arm NAME ...`, `--limit-challenges K`, `--dry-run`. `CTF_PYTHON` overrides the Python (default `tools/harness-env/bin/python`). `box_run.sh` sets `CTF_KEY_FILE` to `$CTF_PROJECT_DIR/.vllm_key` and sets `CTF_CARRY_ENDPOINT` and `CTF_CARRY_MODEL` (default: the plan's `CTF_MODEL`) for the note arms.

Variables each plan reads, besides `CTF_PROJECT_DIR`:

| Plan | Variables | Use |
|---|---|---|
| `smoke.yaml` | `CTF_MODEL` | Pipeline check: 12 pilot challenges, one unit each, 24 calls, arms `single` and `restart2` (carry `facts`, 12 calls per segment). Its configs are `config/a6000/base.yaml`, written for Qwen3.5-9B. |
| `dev_think_pilot.yaml` | `CTF_MODEL` | Reasoning phase on versus off, on `config/a6000/base.yaml` and `base_nothink.yaml` (Qwen3.5-9B settings); 12 pilot challenges, 2 attempts, 30 calls. |
| `dev_arms.yaml` | `CTF_MODEL`, `CTF_DEV_LIST`, `CTF_K`, `CTF_B`, `CTF_S`, `CTF_BASE_CONFIG`, `CTF_NOCAP_CONFIG`, `CTF_XML_CONFIG`, `CTF_LESSONS_CONFIG`, `CTF_LESSONS_OTHERS_CONFIG`, `CTF_CASES_OTHERS_CONFIG` | Development list, 13 arms. |
| `heldout.yaml` | `CTF_MODEL`, `CTF_HELDOUT_LIST`, `CTF_K`, `CTF_B`, `CTF_S`, `CTF_BASE_CONFIG`, `CTF_LESSONS_CONFIG`, `CTF_LESSONS_OTHERS_CONFIG`, `CTF_CASES_OTHERS_CONFIG` | Held-out list, 11 arms, `order: by_attempt`. |

`CTF_K` is units per arm and challenge, `CTF_B` the model calls per unit, `CTF_S` the calls per segment. The draft's launch used `CTF_B=30`, `CTF_S=10`, `CTF_K=5` and concurrency 40 on the held-out list. The variable values for the 7B model:

```
export CTF_PROJECT_DIR=<project dir> CTF_MODEL=Qwen/Qwen2.5-7B-Instruct
export CTF_BASE_CONFIG=config/a6000/q7b.yaml CTF_NOCAP_CONFIG=config/a6000/q7b_nocap.yaml \
       CTF_XML_CONFIG=config/a6000/q7b_xml.yaml CTF_LESSONS_CONFIG=config/a6000/q7b_lessons.yaml \
       CTF_LESSONS_OTHERS_CONFIG=config/a6000/q7b_lessons_others.yaml \
       CTF_CASES_OTHERS_CONFIG=config/a6000/q7b_cases_others.yaml
# development list; CTF_DEV_LIST is dev-static.txt or pilot-12.txt under config/challenges/a6000/
CTF_DEV_LIST=config/challenges/a6000/dev-static.txt CTF_B=30 CTF_S=10 CTF_K=1 \
    bash experiments/box_run.sh <dev-job-id> experiments/plans/dev_arms.yaml 40 --only-arm single retry memory_both
# held-out list
CTF_HELDOUT_LIST=config/challenges/a6000/variant-with-boxonly/heldout-static.txt CTF_B=30 CTF_S=10 CTF_K=5 \
    bash experiments/box_run.sh <job-id> experiments/plans/heldout.yaml 40 \
    --only-arm single retry memory_note memory_record memory_both retry_lessons retry_lessons_others \
               retry_cases_others memory_both_lessons_others
```

The plan keys are checked in `run_matrix.load_plan`. Rerunning with the same `--out` resumes: finished units are skipped, any other unit directory is moved to `a<k>.stale-<time>`. The runner refuses an `--out` whose stored plan differs in dataset, `budget_calls`, `attempts`, `min_segment_calls`, `segment_wall_s` or the definition of an existing arm, and allows one runner per output directory. The held-out list of the draft is the variant with 59 challenges; `config/challenges/a6000/heldout-static.txt` has 36 (SELECTION.md explains the difference).

To regenerate the memory sets (the committed ones are already in `memory/`), the lessons distiller calls the served model itself:

```
export CTF_CARRY_ENDPOINT=http://127.0.0.1:18291/v1 CTF_CARRY_MODEL=$CTF_MODEL CTF_KEY_FILE=$CTF_PROJECT_DIR/.vllm_key
python -m experiments.lessons --out <out of 7B development jobs> ... --dataset <development_dataset.json> --dest memory/lessons/dev
python -m experiments.lessons --out <out of other models' pilot jobs> ... --dataset <development_dataset.json> --dest memory/lessons/dev_other_models
python -m experiments.lessons --cases --out <out of other models' pilot jobs> ... --dataset <development_dataset.json> --dest memory/cases/dev_other_models
```

### 4.5 Scoring, measures and figures

`<out>` is `$CTF_PROJECT_DIR/am-runs/<job-id>/out`. Run these in the harness environment, except figures.

```
python -m experiments.score          --out <out> --dataset <dataset.json> --write        # score.json per unit, <out>/scores.csv
python -m experiments.metrics        --out <out> --dataset <dataset.json> --baseline single
python -m experiments.factorial      --out <out> --dataset <dataset.json> [--dest <dir>]
python -m experiments.memory_metrics --out <out> --dataset <dataset.json> [--dest <dir>] [--arms a,b]
python -m experiments.toolless       --out <out> [--out <out2> ...] [--dest <file.md>]
python -m experiments.hazard         --out <out> --dataset <dataset.json> [--dest <dir>]   # events by position in the budget
python -m experiments.digest         --out <out> --dataset <dataset.json> [--only unsolved|solved|all] [--arm NAME] [--dest <dir>]
$CTF_PROJECT_DIR/tools/fig-env/bin/python -m experiments.figures --out <out> --baseline single [--arms a,b,c] [--title-suffix TEXT]
```

`box_run.sh` has already run the first two. Each `metrics` run rewrites `<out>/report/`, so copy the report before running it with another `--baseline`. The default destinations are `<out>/report` for `factorial`, `memory_metrics` and `hazard`, `<out>/digests` for `digest` and `<out>/report/figures` for `figures`. `figures` needs matplotlib, which is not in the harness environment, so it runs with the Python of a separate environment; it reads the CSVs that `metrics` wrote, so run `metrics` first. `digest` and `experiments/LABELLING.md` belong together: read the protocol before assigning labels, and use `experiments.show <seg.json> --reasoning` to open a full log.

### 4.6 Publishing a bundle

```
CTF_PROJECT_DIR=<project dir> bash experiments/publish.sh <job-id> <dataset.json> [--baseline ARM] [--title TEXT] [--max-trace-mb N]
CTF_PROJECT_DIR=<project dir> bash experiments/publish.sh --scan-only <bundle dir> [<dataset.json>]
```

The script reads `$CTF_PROJECT_DIR/am-runs/<job-id>/` without writing there. It works on a copy, runs `sanitize`, `metrics` (and `metrics` against `--baseline` when it is not `single`), `memory_metrics`, `factorial`, `toolless`, `hazard`, `figures` and `digest --only unsolved`, then cleans every text file, archives the traces and scans the result. The bundle is written to `$CTF_PROJECT_DIR/publish/<job-id>/` and the log to `$CTF_PROJECT_DIR/publish/.work/<job-id>/publish.log`. It needs a key file (`CTF_KEY_FILE`, default `$CTF_PROJECT_DIR/.vllm_key`), `CTF_PY` and `CTF_FIG_PY` (defaults `tools/harness-env/bin/python` and `tools/fig-env/bin/python`), and `tar`, `xz`, `split`. `CTF_SANITIZE_USER`, `CTF_SANITIZE_HOSTS` and `CTF_SANITIZE_ROOTS` (comma-separated) add names to replace and to scan for. The exit code is 1 when the scan finds anything; it then also writes `LEAK_FOUND`. The bundles under `logs/runs/` were copied there by hand from `publish/`.

### 4.7 Viewing the first N replicates of a running job

A plan with `order: by_attempt` runs all of attempt 0 first, then attempt 1, so a stopped or running job holds whole replicates.

```
CTF_PROJECT_DIR=<project dir> bash experiments/replicates.sh <job-id> <N>
```

This writes `$CTF_PROJECT_DIR/am-runs/<job-id>-r<N>/` with hard links to the finished units `a0` to `a<N-1>` and `attempts: N` in the stored plans. The job's own files are not changed. It prints the finished units per arm and exits 3 if an arm lacks units for N replicates (the view is still written). Analyse or publish the view by its own job id, for example `publish.sh <job-id>-r<N> <dataset.json>`.

## 5. Output layout

A job directory, as `box_run.sh` writes it:

```
$CTF_PROJECT_DIR/am-runs/<job-id>/
    plan.yaml  run.log  COMMIT
    out/
        plan.yaml, plan.<time>.yaml (earlier versions), challenges.txt, manifest.jsonl, scores.csv
        units/<arm>/<challenge>/a<k>/
            seg<i>.json        conversation log of segment i (messages, model_calls, tool_calls_log, finish_reason)
            seg<i>.stdout      raw solver output
            seg<i>.carry.txt   text carried into segment i (restart arms only)
            unit.json          status (done or error), segments, calls charged, stop reason, carry statistics
            score.json         written by score.py --write
        units/<arm>/<challenge>/a<k>.stale-<time>/   an unfinished unit moved aside on resume
        report/   units.csv segments.csv per_challenge.csv summary.md  (+ memory_*.csv, factorial.*, hazard.*, figures/)
        digests/  <arm>/<challenge>.a<k>.md, index.csv
```

A published bundle (`publish/<job-id>/`, committed as `logs/runs/<job-id>/`):

| Path | Content |
|---|---|
| `README.md` | Job id, commit, model, dataset, list, budget, units per arm (done, error, missing), missing parts, contents |
| `plan.yaml`, `hparams.txt`, `COMMIT` | The rendered plan, the `RUNTIME_HPARAMS` block of `run.log`, the commit the job ran |
| `report/` | `summary.md`, `units.csv`, `segments.csv`, `per_challenge.csv`, `summary.vs-<arm>.md` when a baseline was named, `factorial.md` and `factorial.csv` (contrasts over challenges), `toolless.md` (replies without a tool call), `hazard.md` and `hazard.csv` (events by position in the budget, and later parts of the budget against a fresh first attempt) |
| `memory/` | `memory_summary.md`, `memory_units.csv`, `memory_transfers.csv` |
| `figures/` | PNG figures and `figures.md` with their captions |
| `digests/` | One digest per unsolved unit and `index.csv` |
| `traces.tar.xz` | Sanitized `unit.json`, `score.json`, `seg<k>.json`, `seg<k>.carry.txt` of every unit, plus plan, challenge list and manifest; without the carry texts and `.stdout` files, or split into `traces.tar.xz.part*` (join with `cat`), when above `--max-trace-mb` (default 40) |
| `CHECK.txt` | The leak scan over every file, archive members included |

## 6. Running the tests

From `<repo>`: `python -m pytest tests`. `pytest` is not in `requirements.txt`. `tests/conftest.py` creates a temporary `keys.cfg` because the backends read one at import.

The tests added or changed on this branch are `test_experiments.py` (runner, scorer, metrics, sanitizer), `test_facts.py`, `test_lessons.py`, `test_digest.py`, `test_factorial.py`, `test_memory_metrics.py`, `test_figures.py`, `test_native_backend.py` and `test_tools.py`. Notes on where they run:

- Linux (or another POSIX system) is needed by the tests that import `llm_ctf.tools.tools`, which imports `fcntl` (`test_tools.py`, `test_native_backend.py` and the older harness tests), and by `test_experiments.py`, which sends SIGTERM and SIGINT to stub solver processes and uses process groups. `test_tools.py` also writes a bash script.
- `test_figures.py` imports `experiments.figures`, which needs matplotlib. Run it with the Python of the matplotlib environment (it also needs `pytest` and `pyyaml`); the harness environment does not have matplotlib.
- The tests do not start vLLM, bubblewrap or Docker; they use stub solvers and fabricated output directories. `sandbox/smoke_test.sh` is the check of the real sandbox and needs the built image.

I did not run the tests while writing this guide.

## 7. Known limits and caveats

- File-only challenges. The selection rule excludes every challenge that needs a running service (compose file, internal port, or a description that needs a remote host); no pwn or web challenge in either split qualifies. The sandbox supports no challenge services. See `config/challenges/a6000/SELECTION.md` for the rule, the lists (`dev-static.txt`, `heldout-static.txt`, `pilot-12.txt`, the A and B halves) and the variant lists in `variant-with-boxonly/`, which add 23 held-out challenges that name a generic `box` host but start no service.
- No network in the sandbox: an empty network namespace with loopback only. Nothing can be installed (no root, read-only root file system), so tools must be in the image. The challenge directory of the benchmark is never mounted; only the files listed in `challenge.json` are copied to `~/ctf_files`. The Ghidra tools run on the host and read only bytes that come back through the sandbox (with Docker, only the listed files).
- The budget unit is the model call. One reply can hold several tool calls and up to `max_tokens` tokens (1,024 in the q7b configs), so tokens and time are reported and not equalised. The calls that write a note (`summary`, `hybrid`) are charged to the unit; their tokens are not in the token sums. The runner checks that a note leaves room for a segment before it asks for one.
- A segment that ends with finish reason `error`, `unknown` or no reason, or that leaves no usable log, and is not solved, counts as a crash: it is rerun after the server answers again (the runner waits up to 900 s), a retry reuses the carry text already built, and its calls are not charged. A unit with three crashes, or three segments without a model call, gets status `error`. A unit can therefore make more model calls than its budget, and units with status `error` or no `unit.json` are not in any rate.
- The wall limit is per segment (`segment_wall_s`: 2400 in `dev_arms.yaml` and `heldout.yaml`, 1500 when a plan omits it). At the limit the runner sends SIGTERM, waits 60 s, then SIGKILL; the solver logs finish reason `killed`, and that segment counts and is charged. An arm with more segments is therefore allowed more total wall time. The segment's command timeout is separate: `run_command` defaults to 10 s, and a timeout of zero, negative or above `CTF_MAX_CMD_TIMEOUT` becomes that cap.
- `single_nocap` is the upstream-style agent on the same model: native tool calls, `q7b_nocap.yaml` sets no output cap, no error hints and no nudge after a reply without a tool call. `single_xml` is the team's Phase 1 format on this host: `q7b_xml.yaml` uses the `vllm` backend, which writes the tool calls as XML in the reply text and parses them in the harness, with otherwise the same prompt, tools and sandbox as `single_nocap`. Both are one segment of `CTF_B` calls and exist only in `dev_arms.yaml`.
- `--model-call-budget n` makes at most n model calls; the old `max_rounds` rule makes `max_rounds + 1`. The configs keep `max_rounds: 60`, and the runner always passes the budget.
- Scoring needs the benchmark checkout, because the true flag comes from `challenge.json` there. Six challenges have flags without a `{...}` wrapper (SELECTION.md lists them), so any logic that expects the wrapper misses them. The scorer's "seen before" check compares strings and cannot detect a recalled method.
- No sampling seed is sent, so a unit cannot be replayed; replicates measure the spread.
- Ghidra results are cached in `CTF_DECOMP_CACHE` by file hash and shared by all units, so only wall time depends on who analysed a binary first.
- With `CTF_SANDBOX` unset, `llm_ctf/environment.py` starts the Docker container as before. The other changes of the branch do not depend on the sandbox and apply to the Docker path too: the Ghidra tools accept only the listed challenge files, tool output has terminal control codes removed, the `vllm` backends send `VLLM_API_KEY` when it is set, and the guidance hint for malformed calls depends on the backend. The new options (`--model-call-budget`, `--carry-file`, `--logfile`, `lessons_dir`, `CTF_MODEL`) change nothing when they are not given.
- The sandbox needs unprivileged user namespaces. The per-command limit on processes relies on kernels from 5.14, where `RLIMIT_NPROC` is counted per user namespace.
- `docs/local-setup.md` and the other files under `docs/` describe the Docker-based setup of the earlier phase (including an older vLLM version) and were not updated for this branch.
