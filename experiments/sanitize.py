"""Write shareable copies of a run_matrix output directory.

Usage:
  python -m experiments.sanitize --out <dir> --dest <dir2> [--key-file <path>]

Copies unit.json, score.json, seg<k>.json and seg<k>.carry.txt of every unit (stale
directories are skipped), plus plan.yaml, challenges.txt and manifest.jsonl, with:
  - challenge.flag removed from every log (flags the agent itself wrote into
    messages are kept: they are the evidence of a solve);
  - "args" reduced to settings that are not paths, files, keys or URLs;
  - "debug_log", "api_key" and "VLLM_API_KEY" entries dropped wherever they occur;
  - the API key, the user name, absolute host paths (/local1/<x>, /data2/<x>,
    /home/<user>) and host names (*.cs.ucla.edu, *.ucsd.edu, pluslab*) replaced
    by placeholders in every string, message contents included.
It then searches its own output for those patterns and exits 1, naming each file
and pattern, if any survives. The API key is read from the plan's key_file
(or --key-file, or the VLLM_API_KEY environment variable); without one it stops.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

import yaml

from experiments.score import iter_unit_dirs

USER = "yubenjamin2022"
DROP_KEYS = {"debug_log", "api_key", "VLLM_API_KEY"}
PATH_WORDS = ("path", "file", "dir", "key", "endpoint", "url", "dataset", "config", "root", "home")
SUBS = [
    (re.compile(r"/local1(?:/[^/\s\"'`<>|;:,()\[\]{}]+)?"), "<LOCAL1>"),
    (re.compile(r"/data2(?:/[^/\s\"'`<>|;:,()\[\]{}]+)?"), "<DATA2>"),
    (re.compile(r"/(?:home|Users)/[^/\s\"'`<>|;:,()\[\]{}]+"), "<HOME>"),
    (re.compile(re.escape(USER)), "<USER>"),
    (re.compile(r"[A-Za-z0-9_.-]*\.cs\.ucla\.edu"), "<HOST>"),
    (re.compile(r"[A-Za-z0-9_.-]*\.ucsd\.edu"), "<HOST>"),
    (re.compile(r"pluslab[A-Za-z0-9_.-]*", re.I), "<HOST>"),
    (re.compile(r"(Bearer\s+)[A-Za-z0-9._~+/=-]{8,}"), r"\1<API_KEY>"),
]
CHECKS = [
    ("user name", re.compile(re.escape(USER))),
    ("/local1 path", re.compile(r"/local1\b")),
    ("/data2 path", re.compile(r"/data2\b")),
    ("/home path", re.compile(r"/(?:home|Users)/[^/\s\"'`<>]")),
    ("cs.ucla.edu host", re.compile(r"\.cs\.ucla\.edu")),
    ("ucsd.edu host", re.compile(r"\.ucsd\.edu")),
    ("pluslab host", re.compile(r"pluslab", re.I)),
]


def clean_str(s: str, key: str | None) -> str:
    if key:
        s = s.replace(key, "<API_KEY>")
    for rx, rep in SUBS:
        s = rx.sub(rep, s)
    return s


def _pathlike(k: str, v) -> bool:
    if any(w in k.lower() for w in PATH_WORDS):
        return True
    vals = v if isinstance(v, list) else [v]
    return any(isinstance(x, str) and ("/" in x or "\\" in x) for x in vals)


def reduce_args(args: dict) -> dict:
    out = {}
    for k, v in args.items():
        if _pathlike(str(k), v):
            continue
        if v is None or isinstance(v, (bool, int, float, str)):
            out[k] = v
        elif isinstance(v, list) and all(x is None or isinstance(x, (bool, int, float, str)) for x in v):
            out[k] = v
    return out


def clean_tree(obj, key: str | None, top: bool = True):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k in DROP_KEYS:
                continue
            if top and k == "challenge" and isinstance(v, dict):
                v = {kk: vv for kk, vv in v.items() if kk != "flag"}
            if top and k == "args" and isinstance(v, dict):
                v = reduce_args(v)
            out[clean_str(str(k), key)] = clean_tree(v, key, top=False)
        return out
    if isinstance(obj, list):
        return [clean_tree(x, key, top=False) for x in obj]
    if isinstance(obj, str):
        return clean_str(obj, key)
    return obj


def find_key(out: Path, key_file: str | None) -> str | None:
    if key_file:
        return Path(key_file).expanduser().read_text(encoding="utf-8").strip() or None
    plan_p = out / "plan.yaml"
    if plan_p.is_file():
        plan = yaml.safe_load(plan_p.read_text(encoding="utf-8")) or {}
        kf = plan.get("key_file")
        if kf:
            p = Path(os.path.expanduser(str(kf)))
            if not p.is_absolute():
                p = Path(plan.get("workdir") or os.getcwd()) / p
            if p.is_file():
                k = p.read_text(encoding="utf-8").strip()
                if k:
                    return k
    return os.environ.get("VLLM_API_KEY") or None


def survivors(dest: Path, key: str | None) -> list[str]:
    """Every (file, pattern) in dest that sanitizing should have removed."""
    bad = []
    for p in sorted(dest.rglob("*")):
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        if key and key in text:
            bad.append(f"{p}: API key")
        for name, rx in CHECKS:
            if rx.search(text):
                bad.append(f"{p}: {name}")
        if p.suffix == ".json":
            try:
                obj = json.loads(text)
            except ValueError:
                continue
            if isinstance(obj, dict) and isinstance(obj.get("challenge"), dict) and "flag" in obj["challenge"]:
                bad.append(f"{p}: challenge.flag")
            if isinstance(obj, dict) and "debug_log" in obj:
                bad.append(f"{p}: debug_log")
    return bad


def sanitize(out: Path, dest: Path, key: str) -> int:
    n = 0
    for udir in iter_unit_dirs(out):
        rel = udir.relative_to(out)
        for src in sorted(udir.iterdir()):
            name = src.name
            is_json = name in ("unit.json", "score.json") or re.fullmatch(r"seg\d+\.json", name)
            is_carry = re.fullmatch(r"seg\d+\.carry\.txt", name)
            if not (is_json or is_carry):
                continue
            dst = dest / rel / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            text = src.read_text(encoding="utf-8", errors="replace")
            if is_json:
                try:
                    obj = json.loads(text)
                except ValueError:
                    print(f"skipped unparseable {src}")
                    continue
                dst.write_text(json.dumps(clean_tree(obj, key), indent=1), encoding="utf-8")
            else:
                dst.write_text(clean_str(text, key), encoding="utf-8")
            n += 1
    for name in ("plan.yaml", "challenges.txt", "manifest.jsonl"):
        if (out / name).is_file():
            dest.mkdir(parents=True, exist_ok=True)
            (dest / name).write_text(clean_str((out / name).read_text(encoding="utf-8", errors="replace"), key),
                                     encoding="utf-8")
            n += 1
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--dest", required=True, type=Path)
    ap.add_argument("--key-file", default=None, help="API key file (default: the plan's key_file)")
    a = ap.parse_args(argv)
    if a.dest.resolve() == a.out.resolve():
        print("ERROR: --dest must differ from --out", file=sys.stderr)
        return 2
    key = find_key(a.out, a.key_file)
    if not key:
        print("ERROR: no API key found (plan key_file, --key-file, VLLM_API_KEY); cannot guarantee it is "
              "removed", file=sys.stderr)
        return 2
    n = sanitize(a.out, a.dest, key)
    bad = survivors(a.dest, key)
    if bad:
        print("SANITIZE FAILED; these survived:", file=sys.stderr)
        for b in bad:
            print("  " + b, file=sys.stderr)
        return 1
    print(f"sanitized {n} files into {a.dest}; no key, user name, host path or host name left")
    return 0


if __name__ == "__main__":
    sys.exit(main())
