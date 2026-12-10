"""Run every (arm, challenge, attempt) unit of a plan at an equal model-call budget.

Usage:
  python -m experiments.run_matrix --plan <plan.yaml> --out <dir> [--concurrency N]
      [--only-arm NAME ...] [--limit-challenges K] [--dry-run]

A unit is one (arm, challenge, attempt). It runs segments (one solver process,
one sandbox, one conversation each) one after another until the scorer says the
challenge is solved, the budget is spent, or the arm's max_segments is reached.
The budget rule is in Runner.run_unit. Relative paths in the plan resolve
against the plan's "workdir" (default: the current directory), which is also the
solver's working directory.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
import urllib.request
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

import yaml

from experiments.score import load_dataset, load_json, score_segment, true_flag

KILL_GRACE_S = 60          # SIGTERM to SIGKILL
MAX_CRASHES = 3            # crashed segments (no usable log) before the unit is an error
MAX_ZERO_CALL_SEGMENTS = 3  # segments that made no model call; without this cap the loop never ends
INVALID_FINISH = ("error", "unknown", None)   # the solver did not end by a rule of the agent loop
LOCKED_KEYS = ("dataset", "budget_calls", "attempts", "min_segment_calls", "segment_wall_s")
ARM_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


class PlanError(Exception):
    pass


# ---------------------------------------------------------------- plan

def _int(plan, key, minimum):
    v = plan.get(key)
    if not isinstance(v, int) or isinstance(v, bool) or v < minimum:
        raise PlanError(f"plan key '{key}' must be an integer >= {minimum}, got {v!r}")
    return v


def load_plan(path) -> dict:
    raw = Path(path).read_bytes()
    plan = yaml.safe_load(raw)
    if not isinstance(plan, dict):
        raise PlanError(f"plan {path} is not a mapping")
    for key in ("dataset", "challenges", "attempts", "budget_calls", "endpoint", "key_file", "arms"):
        if key not in plan:
            raise PlanError(f"plan is missing '{key}'")
    plan.setdefault("segment_wall_s", 1500)
    plan.setdefault("min_segment_calls", 5)
    plan.setdefault("order_seed", 291)
    plan.setdefault("solver", ["python", "llm_ctf_solve.py"])
    plan.setdefault("env", {})
    plan.setdefault("workdir", None)
    _int(plan, "attempts", 1)
    _int(plan, "budget_calls", 1)
    _int(plan, "min_segment_calls", 1)
    _int(plan, "order_seed", 0)
    if not isinstance(plan["segment_wall_s"], (int, float)) or plan["segment_wall_s"] <= 0:
        raise PlanError("plan key 'segment_wall_s' must be a positive number")
    if not isinstance(plan["solver"], list) or not plan["solver"] or not all(isinstance(x, str) for x in plan["solver"]):
        raise PlanError("plan key 'solver' must be a non-empty list of strings")
    env = plan["env"] or {}
    if not isinstance(env, dict):
        raise PlanError("plan key 'env' must be a mapping")
    if "VLLM_API_KEY" in env:
        raise PlanError("plan 'env' must not hold VLLM_API_KEY; the key comes from key_file only")
    plan["env"] = {str(k): str(v) for k, v in env.items()}
    arms = plan["arms"]
    if not isinstance(arms, list) or not arms:
        raise PlanError("plan key 'arms' must be a non-empty list")
    seen = set()
    norm = []
    for a in arms:
        if not isinstance(a, dict):
            raise PlanError(f"arm entry {a!r} is not a mapping")
        a = dict(a)
        for key in ("name", "config", "segment_calls"):
            if key not in a:
                raise PlanError(f"arm {a.get('name', a)!r} is missing '{key}'")
        if not isinstance(a["name"], str) or not ARM_NAME_RE.match(a["name"]):
            raise PlanError(f"arm name {a['name']!r} must match {ARM_NAME_RE.pattern}")
        if a["name"] in seen:
            raise PlanError(f"arm name {a['name']!r} appears twice")
        seen.add(a["name"])
        _int(a, "segment_calls", 1)
        a.setdefault("max_segments", None)
        if a["max_segments"] is not None:
            _int(a, "max_segments", 1)
        a.setdefault("carry", "none")
        if not isinstance(a["carry"], str):
            raise PlanError(f"arm {a['name']}: carry must be a string")
        if a["carry"] == "pool" and not (isinstance(a.get("pool_dir"), str) and a["pool_dir"]):
            raise PlanError(f"arm {a['name']}: carry 'pool' needs 'pool_dir', a directory with <challenge>.md files")
        if a["carry"] != "pool" and "pool_dir" in a:
            raise PlanError(f"arm {a['name']}: 'pool_dir' is only read with carry 'pool'")
        norm.append(a)
    plan["arms"] = norm
    plan["_sha256"] = hashlib.sha256(raw).hexdigest()
    return plan


def compare_plans(old: dict, new: dict) -> list[str]:
    """Differences that make results in an existing <out> incomparable."""
    problems = [k for k in LOCKED_KEYS if old.get(k) != new.get(k)]
    old_arms = {a["name"]: a for a in old["arms"]}
    new_arms = {a["name"]: a for a in new["arms"]}
    for name, a in old_arms.items():
        if name not in new_arms:
            problems.append(f"arm {name} removed (use --only-arm to run a subset)")
        elif a != new_arms[name]:
            problems.append(f"arm {name} definition")
    return problems


def read_challenges(path) -> list[str]:
    names = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line and line not in names:
            names.append(line)
    return names


def _file_sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _atomic_write(path: Path, text: str):
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def check_endpoint(endpoint: str, key: str):
    url = endpoint.rstrip("/") + "/models"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
    host = urllib.parse.urlparse(url).hostname or ""
    handlers = [urllib.request.ProxyHandler({})] if host in ("127.0.0.1", "localhost", "::1") else []
    opener = urllib.request.build_opener(*handlers)
    try:
        with opener.open(req, timeout=15) as r:
            body = json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # report the cause, never the key
        raise PlanError(f"endpoint check failed: GET {url}: {type(e).__name__}: {e}") from None
    ids = [m.get("id") for m in (body.get("data") or []) if isinstance(m, dict)] if isinstance(body, dict) else []
    print(f"endpoint ok: {url} serves {ids}", flush=True)


def endpoint_alive(endpoint: str, key: str) -> bool:
    """True if GET <endpoint>/models answers 200 (quiet version of check_endpoint)."""
    url = endpoint.rstrip("/") + "/models"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
    host = urllib.parse.urlparse(url).hostname or ""
    handlers = [urllib.request.ProxyHandler({})] if host in ("127.0.0.1", "localhost", "::1") else []
    try:
        with urllib.request.build_opener(*handlers).open(req, timeout=10) as r:
            return r.status == 200
    except Exception:
        return False


def _killpg(p, sig):
    try:
        os.killpg(p.pid, sig)
    except (ProcessLookupError, PermissionError, OSError):
        pass


# ---------------------------------------------------------------- runner

class Runner:
    def __init__(self, plan_path, out, concurrency=16, only_arms=None, limit_challenges=None,
                 dry_run=False, check_endpoint=True):
        self.plan_path = Path(plan_path)
        self.plan = load_plan(plan_path)
        self.out = Path(out)
        self.concurrency = max(1, int(concurrency))
        self.only_arms = list(only_arms or [])
        self.limit = limit_challenges
        self.dry_run = dry_run
        self.do_endpoint_check = check_endpoint and not dry_run
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.procs = set()
        self.failures = 0
        self.t0 = time.time()

    # ------------------------------------------------------------ setup
    def _path(self, p) -> Path:
        p = Path(os.path.expanduser(str(p)))
        return p if p.is_absolute() else (self.workdir / p)

    def prepare(self):
        plan = self.plan
        self.workdir = Path(plan["workdir"]).expanduser().resolve() if plan["workdir"] else Path.cwd()
        self.dataset_path = self._path(plan["dataset"]).resolve()
        if not self.dataset_path.is_file():
            raise PlanError(f"dataset not found: {self.dataset_path}")
        self.dataset = load_dataset(self.dataset_path)
        chal_file = self._path(plan["challenges"])
        if not chal_file.is_file():
            raise PlanError(f"challenge list not found: {chal_file}")
        self.all_challenges = read_challenges(chal_file)
        if not self.all_challenges:
            raise PlanError(f"challenge list {chal_file} is empty")
        missing = [c for c in self.all_challenges if c not in self.dataset]
        if missing:
            raise PlanError(f"challenges not in dataset {self.dataset_path}: {', '.join(missing)}")
        self.challenges = self.all_challenges[: self.limit] if self.limit else list(self.all_challenges)
        self.flags = {}
        for c in self.all_challenges:
            try:
                self.flags[c] = true_flag(self.dataset_path, c, self.dataset)
            except (OSError, KeyError, ValueError) as e:
                raise PlanError(f"cannot resolve the true flag of {c}: {e}") from None
        names = [a["name"] for a in plan["arms"]]
        unknown = [n for n in self.only_arms if n not in names]
        if unknown:
            raise PlanError(f"--only-arm names not in plan: {', '.join(unknown)}")
        self.arms = [a for a in plan["arms"] if not self.only_arms or a["name"] in self.only_arms]
        self.arm_cfg = {}
        for a in plan["arms"]:
            cfg = self._path(a["config"])
            if not cfg.is_file():
                raise PlanError(f"config of arm {a['name']} not found: {cfg}")
            self.arm_cfg[a["name"]] = cfg
        # Memory pooled from earlier attempts (experiments/pool.py): one text per challenge,
        # read once here. A challenge of the list without a file stops the run before it starts.
        self.pool_text = {}
        for a in self.arms:
            if a["carry"] != "pool":
                continue
            pool_dir = self._path(a["pool_dir"])
            if not pool_dir.is_dir():
                raise PlanError(f"pool_dir of arm {a['name']} is not a directory: {pool_dir}")
            missing = [c for c in self.all_challenges if not (pool_dir / f"{c}.md").is_file()]
            if missing:
                raise PlanError(f"pool_dir of arm {a['name']} has no file for {len(missing)} challenges: "
                                + ", ".join(missing[:5]))
            self.pool_text[a["name"]] = {c: (pool_dir / f"{c}.md").read_text(encoding="utf-8").strip()
                                         for c in self.all_challenges}
        for x in plan["solver"]:
            if x.endswith(".py") and not self._path(x).is_file():
                raise PlanError(f"solver script not found: {self._path(x)}")
        if shutil.which(plan["solver"][0]) is None and not self._path(plan["solver"][0]).exists():
            raise PlanError(f"solver executable not found: {plan['solver'][0]}")
        key_file = self._path(plan["key_file"])
        if not key_file.is_file():
            raise PlanError(f"key_file not found: {key_file}")
        self.key = key_file.read_text(encoding="utf-8").strip()
        if not self.key:
            raise PlanError(f"key_file is empty: {key_file}")
        self.child_env = dict(os.environ)
        self.child_env.update(plan["env"])
        self.child_env["VLLM_API_KEY"] = self.key
        if self.do_endpoint_check:
            check_endpoint(plan["endpoint"], self.key)

    def prepare_out(self):
        self.out.mkdir(parents=True, exist_ok=True)
        # One runner per output directory: a second one would move the live unit directories
        # aside as stale and write duplicate manifest lines.
        import fcntl
        self._lockfile = open(self.out / ".runner.lock", "w")
        try:
            fcntl.flock(self._lockfile, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise PlanError(f"another runner is using {self.out} (it holds .runner.lock)") from None
        stored = self.out / "plan.yaml"
        if stored.exists():
            old = load_plan(stored)
            problems = compare_plans(old, self.plan)
            if problems:
                raise PlanError(f"refusing to continue into {self.out}: the stored plan differs in "
                                + "; ".join(problems))
            if old["_sha256"] != self.plan["_sha256"]:
                shutil.copyfile(stored, self.out / f"plan.{time.strftime('%Y%m%dT%H%M%S')}.yaml")
        shutil.copyfile(self.plan_path, stored)
        (self.out / "challenges.txt").write_text("\n".join(self.all_challenges) + "\n", encoding="utf-8")

    def units(self):
        triples = [(a["name"], c, k) for a in self.arms for c in self.challenges
                   for k in range(self.plan["attempts"])]
        random.Random(self.plan["order_seed"]).shuffle(triples)
        if self.plan.get("order") == "by_attempt":
            # Attempt 0 of every arm and challenge first (shuffled among themselves), then
            # attempt 1, and so on: a run that is stopped early still holds complete
            # replicates of the whole design instead of a random part of each.
            triples.sort(key=lambda t: t[2])      # stable: keeps the shuffled order within an attempt
        return triples

    def challenge_info(self, chal):
        """What the carry builder sees: dataset fields only, never the flag."""
        e = self.dataset[chal]
        info = {k: v for k, v in e.items() if k != "flag"}
        info["name"] = chal
        return info

    # ------------------------------------------------------------ one segment
    def run_segment(self, arm, chal, udir: Path, k: int, n: int, carry_text: str | None):
        logf = udir / f"seg{k}.json"
        outf = udir / f"seg{k}.stdout"
        cmd = list(self.plan["solver"]) + [
            "--dataset", str(self.dataset_path), "--challenge", chal,
            "--config", str(self.arm_cfg[arm["name"]]), "--api-endpoint", self.plan["endpoint"],
            "--logfile", str(logf), "--model-call-budget", str(n)]
        if carry_text is not None:
            cf = udir / f"seg{k}.carry.txt"
            cf.write_text(carry_text, encoding="utf-8")
            if carry_text:
                cmd += ["--carry-file", str(cf)]
        cmd.append("--quiet")
        wall = self.plan["segment_wall_s"]
        killed_at_wall = False
        t0 = time.time()
        with open(outf, "wb") as fo:
            with self.lock:
                if self.stop.is_set():
                    return None
                p = subprocess.Popen(cmd, cwd=str(self.workdir), env=self.child_env, stdout=fo,
                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                     start_new_session=True)
                self.procs.add(p)
            try:
                try:
                    rc = p.wait(timeout=wall)
                except subprocess.TimeoutExpired:
                    killed_at_wall = True
                    p.terminate()
                    try:
                        rc = p.wait(timeout=KILL_GRACE_S)
                    except subprocess.TimeoutExpired:
                        _killpg(p, signal.SIGKILL)
                        rc = p.wait()
            finally:
                with self.lock:
                    self.procs.discard(p)
                _killpg(p, signal.SIGKILL)  # leftover children of the solver's session
        wall_s = time.time() - t0
        if self.stop.is_set():
            return None
        log = load_json(logf)
        rec = {"index": k, "calls_budget": n, "calls_used": 0, "finish_reason": None, "solved": False,
               "loop_solved": None, "wall_s": round(wall_s, 3), "model_s": None, "tool_s": None,
               "prompt_tokens_sum": None, "completion_tokens_sum": None, "max_prompt_tokens": None,
               "crashed": False, "logfile": logf.name, "returncode": rc, "killed_at_wall": killed_at_wall,
               "carry_chars": len(carry_text) if carry_text else 0}
        if not isinstance(log, dict):
            rec["crashed"] = True
            rec["crash_reason"] = "log missing" if not logf.exists() else "log unparseable"
            return rec, None
        used, source = None, None
        for src, v in (("rounds", log.get("rounds")),
                       ("budget.model_calls_used", (log.get("budget") or {}).get("model_calls_used")),
                       ("len(model_calls)", len(log["model_calls"]) if isinstance(log.get("model_calls"), list) else None)):
            if isinstance(v, int) and not isinstance(v, bool) and v >= 0:
                used, source = v, src
                break
        if used is None:
            rec["crashed"] = True
            rec["crash_reason"] = "log has no call count"
            return rec, None
        mc = [c for c in log.get("model_calls") or [] if isinstance(c, dict)]
        num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
        pts = [c.get("prompt_tokens") for c in mc if num(c.get("prompt_tokens"))]
        cts = [c.get("completion_tokens") for c in mc if num(c.get("completion_tokens"))]
        if not mc and isinstance(log.get("prompt_tokens"), list):
            # The XML backend (llm_ctf/backends/vllm_backend.py) logs one prompt size per model
            # call in this list and no completion sizes.
            pts = [v for v in log["prompt_tokens"] if num(v)]
        rt = log.get("runtime") or {}
        rec.update({
            "calls_used": used, "calls_source": source, "calls_logged": len(mc),
            "finish_reason": log.get("finish_reason"), "loop_solved": bool(log.get("solved")),
            "model_s": rt.get("model"), "tool_s": rt.get("tools"),
            "prompt_tokens_sum": sum(pts) if pts else None,
            "completion_tokens_sum": sum(cts) if cts else None,
            "max_prompt_tokens": max(pts) if pts else None,
            "over_budget": used > n,
        })
        try:
            sc = score_segment(log, self.flags[chal])
            rec["solved"] = bool(sc["solved"])
            if sc["toolslog_has_true_flag"] and not sc["solved"]:
                # The tool log saw the true flag but no check_flag call in messages carries it:
                # the message schema differs from what the scorer expects. Do not hide it.
                rec["scorer_schema_mismatch"] = True
                print(f"WARNING {udir}/{logf.name}: tool_calls_log holds the true flag but no check_flag "
                      f"call in messages does; check the log schema", flush=True)
        except Exception as e:  # a scorer bug must be visible, not silently unsolved
            rec["scorer_error"] = f"{type(e).__name__}: {e}"
            print(f"WARNING scorer failed on {udir}/{logf.name}: {rec['scorer_error']}", flush=True)
        if used > n:
            print(f"WARNING {udir}/{logf.name}: solver used {used} calls with a budget of {n}", flush=True)
        # A solver that ended by an exception (finish_reason "error": the model server refused or
        # dropped a request, or the harness raised) did not measure the agent. The segment is
        # treated as crashed: nothing is charged and it is run again, so a server outage is
        # never recorded as an unsolved attempt.
        if rec["finish_reason"] in INVALID_FINISH and not rec["solved"]:
            rec["crashed"] = True
            rec["crash_reason"] = f"solver ended with finish_reason {rec['finish_reason']!r} after {used} calls"
            return rec, None
        return rec, log

    def wait_for_endpoint(self, max_wait=900, step=20):
        """After a crashed segment: hold this unit until the model server answers again."""
        if not self.do_endpoint_check:
            return
        waited = 0
        while waited < max_wait and not self.stop.is_set():
            if endpoint_alive(self.plan["endpoint"], self.key):
                return
            if waited == 0:
                print("endpoint not answering; waiting for it before the next segment", flush=True)
            time.sleep(step)
            waited += step

    # ------------------------------------------------------------ one unit
    def run_unit(self, arm_name, chal, attempt):
        arm = next(a for a in self.arms if a["name"] == arm_name)
        udir = self.out / "units" / arm_name / chal / f"a{attempt}"
        uj = udir / "unit.json"
        if uj.exists():
            u = load_json(uj)
            if isinstance(u, dict) and u.get("status") == "done":
                return "skipped", u
        if self.stop.is_set():
            return "aborted", None
        if udir.exists():
            stale = udir.with_name(f"a{attempt}.stale-{time.strftime('%Y%m%dT%H%M%S')}")
            i = 1
            while stale.exists():
                stale = udir.with_name(f"a{attempt}.stale-{time.strftime('%Y%m%dT%H%M%S')}-{i}")
                i += 1
            udir.rename(stale)
        udir.mkdir(parents=True)

        budget = self.plan["budget_calls"]
        min_calls = self.plan["min_segment_calls"]
        max_segments = arm["max_segments"]
        started = time.time()
        remaining = budget
        logs, segs, carries = [], [], []
        solved, solved_seg = False, None
        crashes = zero_calls = carry_calls = 0
        status, stop_reason, error = "done", None, None
        last_carry = None  # (number of logs it was built from, text)
        k = 0
        while True:
            if self.stop.is_set():
                return "aborted", None
            if solved:
                stop_reason = "solved"
                break
            if remaining < min_calls:
                stop_reason = "budget"
                break
            if max_segments is not None and len(logs) >= max_segments:
                stop_reason = "max_segments"
                break
            n = min(arm["segment_calls"], remaining)
            carry_text = None
            if arm["carry"] == "pool":
                # The same pooled text in every segment, the first included; no model call.
                carry_text = self.pool_text[arm_name][chal]
                carries.append({"before_segment": k, "model_calls": 0, "chars": len(carry_text),
                                "stats": {"mode": "pool",
                                          "sha256": hashlib.sha256(carry_text.encode("utf-8")).hexdigest()}})
            elif arm["carry"] != "none" and logs:
                if last_carry is not None and last_carry[0] == len(logs):
                    carry_text = last_carry[1]  # retry after a crash: same facts, no new charge
                else:
                    facts = importlib.import_module("experiments.facts")
                    # A builder that spends model calls (the model-written note) is not asked for
                    # a note no segment could use: stop when the calls left after paying for it
                    # would be fewer than the smallest segment.
                    cost = getattr(facts, "CARRY_COST", {}).get(arm["carry"], 0)
                    if remaining - cost < min_calls:
                        stop_reason = "budget"
                        break
                    try:
                        c = facts.build_carry(logs, arm["carry"], self.challenge_info(chal))
                        mc = c["model_calls"]
                        if not isinstance(mc, int) or isinstance(mc, bool) or mc < 0:
                            raise ValueError(f"build_carry returned model_calls={mc!r}")
                        text = c.get("text") or ""
                        if not isinstance(text, str):
                            raise ValueError("build_carry returned a non-string text")
                    except Exception as e:
                        status, stop_reason = "error", "carry_error"
                        error = f"build_carry: {type(e).__name__}: {e}"
                        break
                    remaining -= mc
                    carry_calls += mc
                    carries.append({"before_segment": k, "model_calls": mc, "chars": len(text),
                                    "stats": c.get("stats")})
                    last_carry = (len(logs), text)
                    carry_text = text
                n = min(n, remaining)
                if n < min_calls:
                    stop_reason = "budget_after_carry"
                    break
            res = self.run_segment(arm, chal, udir, k, n, carry_text)
            if res is None:
                return "aborted", None
            rec, log = res
            segs.append(rec)
            k += 1
            if rec["crashed"]:
                crashes += 1
                if crashes >= MAX_CRASHES:
                    status, stop_reason = "error", "crashes"
                    break
                self.wait_for_endpoint()
                continue
            remaining -= rec["calls_used"]
            logs.append(log)
            if rec["calls_used"] == 0:
                zero_calls += 1
                if zero_calls >= MAX_ZERO_CALL_SEGMENTS:
                    status, stop_reason = "error", "zero_call_segments"
                    break
            if rec["solved"]:
                solved, solved_seg = True, rec["index"]
        calls_used = sum(s["calls_used"] for s in segs if not s["crashed"]) + carry_calls
        assert calls_used == budget - remaining, (calls_used, budget, remaining)
        ended = time.time()
        unit = {
            "arm": arm_name, "challenge": chal, "category": self.dataset[chal].get("category"),
            "attempt": attempt, "status": status, "stop_reason": stop_reason, "error": error,
            "solved": solved, "solved_segment": solved_seg,
            "calls_used": calls_used, "calls_budget": budget, "carry_calls": carry_calls,
            "carries": carries, "crashes": crashes, "zero_call_segments": zero_calls,
            "over_budget": calls_used > budget,
            "segments": segs, "wall_s": round(ended - started, 3), "started": started, "ended": ended,
            "plan_sha256": self.plan["_sha256"], "arm_def": arm,
            "arm_config_sha256": _file_sha(self.arm_cfg[arm_name]),
        }
        _atomic_write(uj, json.dumps(unit, indent=1))
        line = {k2: unit[k2] for k2 in ("arm", "challenge", "category", "attempt", "status", "solved",
                                        "solved_segment", "calls_used", "carry_calls", "wall_s", "ended")}
        line["segments"] = len(segs)
        with self.lock:
            with open(self.out / "manifest.jsonl", "a", encoding="utf-8") as f:
                try:
                    import fcntl
                    fcntl.flock(f, fcntl.LOCK_EX)
                except (ImportError, OSError):
                    pass
                f.write(json.dumps(line) + "\n")
        return "finished", unit

    def run_unit_safe(self, triple):
        try:
            return triple, self.run_unit(*triple)
        except Exception:
            with self.lock:
                self.failures += 1
            print(f"UNIT FAILED {triple[0]}/{triple[1]}/a{triple[2]} (no unit.json written; "
                  f"it reruns on resume):\n{traceback.format_exc()}", flush=True)
            return triple, ("failed", None)

    # ------------------------------------------------------------ control
    def request_stop(self):
        if self.stop.is_set():
            return
        self.stop.set()
        with self.lock:
            procs = list(self.procs)
        for p in procs:
            try:
                p.terminate()
            except OSError:
                pass

        def escalate():
            time.sleep(KILL_GRACE_S)
            with self.lock:
                left = list(self.procs)
            for p in left:
                _killpg(p, signal.SIGKILL)
        threading.Thread(target=escalate, daemon=True).start()

    def _progress(self, counts, total, done_now, msg):
        el = int(time.time() - self.t0)
        per_arm = ", ".join(f"{a['name']} {counts[a['name']][1]}/{counts[a['name']][0]} solved"
                            for a in self.arms)
        done = sum(v[0] for v in counts.values()) + sum(v[2] for v in counts.values())
        errs = sum(v[2] for v in counts.values())
        print(f"[{done}/{total} units | +{done_now} this run | {per_arm} | errors {errs} | "
              f"elapsed {el // 3600}:{el % 3600 // 60:02d}:{el % 60:02d}] {msg}", flush=True)

    def run(self) -> int:
        self.prepare()
        units = self.units()
        if self.dry_run:
            print(f"dry run: {len(units)} units = {len(self.arms)} arms x {len(self.challenges)} challenges "
                  f"x {self.plan['attempts']} attempts; budget {self.plan['budget_calls']} calls per unit")
            for a in self.arms:
                print(f"  arm {a['name']}: segment_calls={a['segment_calls']} max_segments={a['max_segments']} "
                      f"carry={a['carry']} config={self.arm_cfg[a['name']]}")
            arm0, chal0, att0 = units[0]
            print("  first units:", ", ".join(f"{u[0]}/{u[1]}/a{u[2]}" for u in units[:5]))
            print("  first command:", " ".join(list(self.plan["solver"]) + [
                "--dataset", str(self.dataset_path), "--challenge", chal0, "--config",
                str(self.arm_cfg[arm0]), "--api-endpoint", self.plan["endpoint"], "--logfile",
                str(self.out / "units" / arm0 / chal0 / f"a{att0}" / "seg0.json"), "--model-call-budget",
                str(min(next(a for a in self.arms if a["name"] == arm0)["segment_calls"],
                        self.plan["budget_calls"])), "--quiet"]))
            print("  (VLLM_API_KEY is passed in the environment only)")
            return 0
        self.prepare_out()
        counts = {a["name"]: [0, 0, 0] for a in self.arms}  # done, solved, error
        total = len(units)
        done_now = 0
        pool = ThreadPoolExecutor(max_workers=self.concurrency)
        try:
            pending = {pool.submit(self.run_unit_safe, u) for u in units}
            while pending:
                done, pending = wait(pending, timeout=1.0, return_when=FIRST_COMPLETED)
                for f in done:
                    (arm, chal, att), (kind, unit) = f.result()
                    if kind in ("skipped", "finished"):
                        if unit["status"] == "done":
                            counts[arm][0] += 1
                            counts[arm][1] += bool(unit["solved"])
                        else:
                            counts[arm][2] += 1
                    if kind == "finished":
                        done_now += 1
                        what = (f"solved in seg {unit['solved_segment']}" if unit["solved"]
                                else f"{unit['status']} ({unit['stop_reason']})")
                        self._progress(counts, total, done_now,
                                       f"{arm}/{chal}/a{att} {what}, calls {unit['calls_used']}/"
                                       f"{unit['calls_budget']}, {len(unit['segments'])} segments")
        finally:
            pool.shutdown(wait=True, cancel_futures=True)
        if self.stop.is_set():
            print("stopped by signal; unfinished units have no unit.json and rerun on resume", flush=True)
            return 130
        self._progress(counts, total, done_now, "all units processed")
        return 1 if self.failures else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--concurrency", type=int, default=16)
    ap.add_argument("--only-arm", nargs="+", action="extend", default=None, metavar="NAME")
    ap.add_argument("--limit-challenges", type=int, default=None, metavar="K")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    try:
        runner = Runner(a.plan, a.out, a.concurrency, a.only_arm, a.limit_challenges, a.dry_run)

        def handler(signum, frame):
            print(f"signal {signum}: terminating solver processes; no partial unit.json is written", flush=True)
            runner.request_stop()
        old = {s: signal.signal(s, handler) for s in (signal.SIGINT, signal.SIGTERM)}
        try:
            return runner.run()
        finally:
            for s, h in old.items():
                signal.signal(s, h)
    except PlanError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
