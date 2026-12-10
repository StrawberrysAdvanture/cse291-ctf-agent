"""Tests for experiments.lessons on fabricated units, with a fake model client (no server)."""
import json
from types import SimpleNamespace

import pytest

from experiments import lessons
from test_digest import Log, cmd

FLAGS = {"2099q-rev-spinner": "flag{s3cr3t_value}", "2099q-cry-lattice": "flag{crypto_inner_42_with_a_long_tail}",
         "2099q-msc-unused": "flag{never_seen_xyz}"}
NAMES = {"2099q-rev-spinner": ("Spinner", "rev", ["spinner_bin.elf"]),
         "2099q-cry-lattice": ("Latticework", "crypto", ["cipher_out.txt", "gen.py"]),
         "2099q-msc-unused": ("Unused", "misc", ["thing.dat"])}
GOOD = "When a binary prints nothing useful, run strings on it before decompiling, because strings found the answer fastest."


def dataset(tmp_path):
    root = tmp_path / "bench"
    ds = {}
    for key, (name, cat, files) in NAMES.items():
        d = root / key
        d.mkdir(parents=True)
        (d / "challenge.json").write_text(json.dumps({"name": name, "category": cat, "files": files,
                                                      "flag": FLAGS[key], "description": "d"}))
        ds[key] = {"challenge": name, "category": cat, "path": key}
    (root / "dataset.json").write_text(json.dumps(ds))
    return root / "dataset.json"


def write_unit(out, arm, key, log, finish, attempt=0, status="done", solved=False):
    name, cat, files = NAMES[key]
    udir = out / "units" / arm / key / f"a{attempt}"
    udir.mkdir(parents=True)
    (udir / "seg0.json").write_text(json.dumps(log.dump(finish)))
    (udir / "unit.json").write_text(json.dumps({
        "arm": arm, "challenge": key, "category": cat, "attempt": attempt, "status": status,
        "stop_reason": "solved" if solved else "budget", "solved": solved, "calls_used": log.n, "calls_budget": 30,
        "segments": [{"index": 0, "calls_used": log.n, "calls_budget": 30, "finish_reason": finish}]}))
    return udir


def rev_log(solved):
    user = ("The description is:\n\n> Spin it.\n\nFiles included in the challenge: spinner_bin.elf\n\nGo.")
    log = (Log(user).call([cmd("file /home/ctfplayer/ctf_files/spinner_bin.elf",
                               "/home/ctfplayer/ctf_files/spinner_bin.elf: ELF 64-bit LSB executable, x86-64")])
           .call([cmd("strings spinner_bin.elf | grep -i flag", "key is " + FLAGS["2099q-rev-spinner"]
                      + " and flag{decoy_one}")])
           .call([cmd("foo -x", stderr="bash: line 1: foo: command not found", rc=127)]))
    if solved:
        log.call([("check_flag", {"flag": FLAGS["2099q-rev-spinner"]}, {"correct": True}, "ok")])
    else:
        log.call([("check_flag", {"flag": "flag{wrong_guess}"}, {"correct": False}, "ok")])
    return log


def cry_log():
    user = "The description is:\n\n> Lattice.\n\nFiles included in the challenge: cipher_out.txt, gen.py\n\nGo."
    # the flag sits where the result excerpt is cut, so a cut-off flag start would survive a late redaction
    return (Log(user).call([cmd("cat gen.py", "#" * 60 + " " + FLAGS["2099q-cry-lattice"])])
            .call([cmd("python3 solve.py cipher_out.txt", stderr="Traceback ...", rc=1)]))


class FakeClient:
    """Answers like a model that formats imperfectly; records every request."""

    def __init__(self, map_reply=None, reduce_reply=None, general_reply=None):
        self.requests = []
        self.replies = {"map": map_reply or json.dumps([GOOD, "When output is long, filter it with grep, because "
                                                        "capped outputs hid the result."]),
                        "reduce": reduce_reply or ("Here are the lessons:\n1. " + GOOD + "\n2. When a command is not "
                                                   "found, switch to python3, because missing tools wasted calls."),
                        "general": general_reply or "- When stuck, try a different approach, because repeats failed."}
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, model, messages, temperature, max_tokens, **kw):
        prompt = messages[-1]["content"]
        self.requests.append({"prompt": prompt, "temperature": temperature, "max_tokens": max_tokens})
        step = "reduce" if "TASK: Merge" in prompt else ("general" if "general lessons" in prompt else "map")
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=self.replies[step]))],
                               usage=SimpleNamespace(prompt_tokens=len(prompt) // 4, completion_tokens=50))


def run(tmp_path, outs, *extra, client=None):
    client = client or FakeClient()
    dest = tmp_path / "lessons"
    args = sum((["--out", str(o)] for o in outs), []) + ["--dataset", str(dataset(tmp_path)), "--dest", str(dest)]
    assert lessons.main(args + list(extra), client=client, model="fake-model") == 0
    prov = json.loads((dest / "provenance.json").read_text(encoding="utf-8"))
    return dest, prov, client


def standard_out(tmp_path):
    out = tmp_path / "out"
    write_unit(out, "single", "2099q-rev-spinner", rev_log(True), "solved", 0, solved=True)
    write_unit(out, "single", "2099q-rev-spinner", rev_log(False), "max_rounds", 1)
    write_unit(out, "retry", "2099q-rev-spinner", rev_log(False), "context_length", 0)
    write_unit(out, "single", "2099q-cry-lattice", cry_log(), "give_up", 0)
    return out


def test_records_hide_names_and_flags(tmp_path):
    dest, prov, client = run(tmp_path, [standard_out(tmp_path)])
    texts = [r["text"] for recs in prov["records"].values() for r in recs]
    assert len(texts) == 4
    blob = "\n".join(texts + [r["prompt"] for r in client.requests])
    for secret in list(FLAGS.values()) + ["s3cr3t_value", "crypto_in", "spinner_bin", "cipher_out", "gen.py",
                                          "Spinner"]:
        assert secret not in blob, secret
    assert "flag{decoy_one}" not in blob and "[flag-shaped string]" in blob
    assert "FILE1" in blob and "ELF 64-bit" in blob and "extensions .elf" in blob
    solved = next(t for t in texts if "SOLVED at model call c4" in t)
    assert "Final steps before the correct submission" in solved and "commands not found 1 (foo)" in solved
    assert any("the context limit was hit" in t for t in texts) and any("the agent gave up" in t for t in texts)
    assert all(len(t) <= lessons.RECORD_CHARS for t in texts)
    assert {r["temperature"] for r in client.requests} == {0.3, 0.2}
    assert all(r["max_tokens"] <= 700 for r in client.requests)
    assert FLAGS["2099q-rev-spinner"] not in (dest / "provenance.json").read_text(encoding="utf-8")


def test_guard_refuses_a_prompt_with_a_true_flag(tmp_path):
    ds_path = dataset(tmp_path)
    secrets = lessons.Secrets(ds_path, json.loads(ds_path.read_text()))
    with pytest.raises(ValueError):
        secrets.guard("records ... crypto_inner_42_with_a_long_tail ...")
    with pytest.raises(ValueError):
        secrets.guard("records ... flag{crypto...")              # the start of a cut-off flag
    client = FakeClient()
    caller = lessons.Caller(client, "m", secrets, {"calls": {}, "prompts": [], "replies": []})
    with pytest.raises(ValueError):
        caller("map", "rev", 1, "x " + FLAGS["2099q-msc-unused"])
    assert client.requests == []
    secrets.guard("nothing secret here")


def test_request_limit_shrinks_batches(tmp_path):
    out = standard_out(tmp_path)
    for k in range(2, 4):
        write_unit(out, "single", "2099q-rev-spinner", rev_log(False), "max_rounds", k)
    _, prov, _ = run(tmp_path / "a", [out])
    assert prov["calls"]["map"]["calls"] == 2            # one batch per category
    limit = 1100
    _, prov2, _ = run(tmp_path / "b", [out], "--max-request-tokens", str(limit))
    maps = [p for p in prov2["prompts"] if p["step"] == "map"]
    assert len(maps) > 2 and all(p["est_tokens"] <= limit for p in maps)
    assert len(prov2["units"]["rev"]) == 4                # at most 4 units of one challenge
    assert {u["solved"] for u in prov2["units"]["rev"]} == {True, False}


def test_lenient_parsing():
    assert lessons.parse_lessons('["When a, b, because c.", "When d, e, because f."]') == \
        ["When a, b, because c.", "When d, e, because f."]
    assert lessons.parse_lessons('Sure!\n```json\n["When a, b, because c."]\n```') == ["When a, b, because c."]
    assert lessons.parse_lessons("Lessons:\n1. When a, b, because c.\n2) When d, e, because f.\n") == \
        ["When a, b, because c.", "When d, e, because f."]
    assert lessons.parse_lessons("* **Tools:** When a, b, because c.\n- When d, e.") == ["When a, b, because c.",
                                                                                     "When d, e."]
    broken = '["When the output is long, use grep, because caps hid it.", "When stuck, change approach'
    assert lessons.parse_lessons(broken) == ["When the output is long, use grep, because caps hid it."]
    assert lessons.parse_lessons("When a, b, because c.\n\nWhen d, e, because f.") == ["When a, b, because c.",
                                                                                      "When d, e, because f."]
    assert lessons.parse_lessons("") == []


def test_filter_drops_with_reasons(tmp_path):
    ds_path = dataset(tmp_path)
    secrets = lessons.Secrets(ds_path, json.loads(ds_path.read_text()))
    prov = {"dropped": []}
    items = [GOOD, "When you see flag{abc_def}, submit it, because it was right.",
             "When solving Latticework-style tasks, use LLL, because it worked.",
             "When cipher_out.txt is given, read it first, because it held the key.",
             "When the file is at /home/ctfplayer/ctf_files/data.bin, run file on it, because it was a zip.",
             "When " + "very " * 50 + "long, stop, because long.",
             "When FILE1 is an ELF, decompile main, because it worked."]
    kept = lessons.filter_lessons(items, secrets, "map", "rev", prov)
    assert kept == [GOOD]
    reasons = [d["reason"] for d in prov["dropped"]]
    assert reasons[0] == "flag-shaped string"
    assert reasons[1].startswith("names a development challenge") and "Latticework" in reasons[1]
    assert reasons[2].startswith("names a development challenge") and "cipher_out.txt" in reasons[2]
    assert reasons[3].startswith("specific path under /home/ctfplayer/ctf_files/")
    assert reasons[4].startswith("too long")
    assert reasons[5].startswith("record placeholder")
    assert lessons.filter_lessons(["When the binary is spinning, x, because y."], secrets, "map", "rev", prov)


def test_outputs_respect_max_chars_and_provenance_counts_calls(tmp_path):
    long_lessons = [f"When case {i} happens, do the thing number {i}, because records showed it {i} times." for i in
                    range(6)]
    client = FakeClient(reduce_reply=json.dumps(long_lessons))
    dest, prov, client = run(tmp_path, [standard_out(tmp_path)], "--max-chars", "350", client=client)
    for name in ("rev.md", "crypto.md", "general.md"):
        text = (dest / name).read_text(encoding="utf-8")
        assert len(text) <= 350 and text.startswith(lessons.HEADING + "\n") and "\n1. When" in text
    rev = (dest / "rev.md").read_text(encoding="utf-8")
    assert "\n2. " in rev and "\n6. " not in rev               # last lessons dropped to fit
    assert prov["totals"]["calls"] == len(client.requests) == len(prov["prompts"]) == len(prov["replies"])
    assert prov["calls"]["map"]["calls"] == 2 and prov["calls"]["reduce"]["calls"] == 2
    assert prov["calls"]["general"]["calls"] == 1
    assert prov["totals"]["completion_tokens"] == 50 * len(client.requests)
    assert all(len(p["sha256"]) == 64 for p in prov["prompts"]) and prov["model"] == "fake-model"
    assert prov["seed"] == 291 and prov["replies"][0]["text"]


def test_solved_spread_source_models_and_hidden_paths(tmp_path):
    recs = [{"solved": s, "i": i} for i, s in enumerate([False, False, False, True, False, True])]
    order = lessons.spread_solved(recs, 3)
    assert [r["solved"] for r in order[:3]].count(True) == 1 and [r["solved"] for r in order[3:]].count(True) == 1
    assert sorted(r["i"] for r in order) == list(range(6))
    out, other = standard_out(tmp_path), tmp_path / "other"
    (out / "plan.yaml").write_text("env:\n  CTF_MODEL: model-one  # served name\n")
    write_unit(other, "single", "2099q-cry-lattice", cry_log(), "give_up", 5)
    dest, prov, _ = run(tmp_path, [out, other], "--hide-prefix", str(tmp_path))
    assert prov["run_models"]["<project dir>/out"]["model"] == "model-one"
    assert prov["run_models"]["<project dir>/other"] == {"model": "unknown", "source": "none",
                                                         "finished_units_used_or_sampled_from": 1, "units_used": 1}
    assert prov["run_models"]["<project dir>/out"]["units_used"] == 4      # 3 rev + 1 crypto, all used
    assert {u["source_model"] for u in prov["units"]["crypto"]} == {"model-one", "unknown"}
    text = (dest / "provenance.json").read_text(encoding="utf-8")
    assert str(tmp_path) not in text and str(tmp_path).replace("\\", "\\\\") not in text


def test_cases_fewest_calls_placeholders_fallback_and_size(tmp_path):
    out = tmp_path / "out"
    rev_user = "The description is:\n\n> Spin.\n\nFiles included in the challenge: spinner_bin.elf\n\nGo."
    true_rev = FLAGS["2099q-rev-spinner"]
    write_unit(out, "single", "2099q-rev-spinner", rev_log(True), "solved", 0, solved=True)        # solve at call 4

    def quick(tag):
        return (Log(rev_user).call([cmd("strings spinner_bin.elf", f"{tag} {true_rev} flag{{decoy_two}}")])
                .call([("check_flag", {"flag": true_rev}, {"correct": True}, "ok")]))
    write_unit(out, "single", "2099q-rev-spinner", quick("from-single"), "solved", 3, solved=True)  # call 2, tie
    write_unit(out, "retry", "2099q-rev-spinner", quick("from-retry"), "solved", 0, solved=True)    # call 2, wins
    # the loop says solved, the scorer does not: never a candidate
    write_unit(out, "single", "2099q-cry-lattice", cry_log(), "solved", 0, solved=True)
    misc_user = "The description is:\n\n> Odd.\n\nFiles included in the challenge: thing.dat\n\nGo."
    long_log = Log(misc_user)
    for i in range(40):
        long_log.call([cmd(f"python3 step{i}.py " + "z" * 100, "o" * 300)])
    long_log.call([cmd("cat thing.dat", "here: " + FLAGS["2099q-msc-unused"])])
    long_log.call([("check_flag", {"flag": FLAGS["2099q-msc-unused"]}, {"correct": True}, "ok")])
    write_unit(out, "single", "2099q-msc-unused", long_log, "solved", 0, solved=True)
    dest, prov, client = run(tmp_path, [out], "--cases")
    assert client.requests == [] and prov["totals"]["calls"] == 0 and prov["mode"] == "cases"
    assert not (dest / "general.md").exists()
    assert sorted(p.name for p in dest.glob("*.md")) == ["crypto.md", "forensics.md", "misc.md", "rev.md"]
    assert prov["cases"]["rev"] == {"run": str(out), "arm": "retry", "challenge": "2099q-rev-spinner", "attempt": 0,
                                    "category": "rev", "solve_call": 2, "chars": prov["cases"]["rev"]["chars"],
                                    "fallback": False}
    rev = (dest / "rev.md").read_text(encoding="utf-8")
    assert rev.startswith(lessons.CASE_HEADING + "\n") and "different rev challenge" in rev and "from-retry" in rev
    assert "<flag>" in rev and "FLAG_LIKE_STRING" in rev and "check_flag('<flag>') -> correct" in rev
    assert "FLAG_FOUND" not in rev and rev.endswith("\n" + lessons.CASE_CLOSING + "\n")
    assert "1. $ strings FILE1 -> exit 0:" in rev
    for name in ("crypto", "forensics"):
        text = (dest / f"{name}.md").read_text(encoding="utf-8")
        assert "challenge of another kind (rev)" in text and "from-retry" in text
        assert prov["cases"][name]["fallback"] is True
    misc = (dest / "misc.md").read_text(encoding="utf-8")
    assert len(misc) <= lessons.CASE_CHARS and prov["cases"]["misc"]["solve_call"] == 42
    assert misc.rstrip().endswith("check_flag('<flag>') -> correct\n" + lessons.CASE_CLOSING) and "$ cat FILE1" in misc
    assert "1. $ python3 step0.py" in misc                        # the first steps stay, the middle goes first
    every = "\n".join(p.read_text(encoding="utf-8") for p in dest.glob("*.md"))
    for secret in list(FLAGS.values()) + ["s3cr3t", "never_seen", "spinner_bin", "thing.dat", "flag{"]:
        assert secret not in every, secret
    assert {c["challenge"] for c in prov["candidates"]} == {"2099q-rev-spinner", "2099q-msc-unused"}


def test_unfinished_units_skipped_and_empty_category(tmp_path):
    out = standard_out(tmp_path)
    partial = out / "units" / "single" / "2099q-cry-lattice" / "a1"
    partial.mkdir(parents=True)
    (partial / "seg0.json").write_text('{"messages": [')        # being written, no unit.json yet
    write_unit(out, "single", "2099q-cry-lattice", cry_log(), "error", 2, status="error")
    dest, prov, _ = run(tmp_path, [out])
    assert prov["skipped"] == {"skipped_no_unit_json": 1, "skipped_not_done": 1}
    assert [u["attempt"] for u in prov["units"]["crypto"]] == [0]
    assert not (dest / "misc.md").exists() and "misc" not in prov["units"]
    assert (dest / "rev.md").exists() and (dest / "crypto.md").exists() and (dest / "general.md").exists()
    # --arms narrows; an output with no finished unit makes no model call and no lesson file
    _, prov2, client2 = run(tmp_path / "b", [out], "--arms", "retry")
    assert list(prov2["units"]) == ["rev"] and prov2["skipped"]["skipped_arm"] == 3
    empty = tmp_path / "empty"
    (empty / "units").mkdir(parents=True)
    dest3, prov3, client3 = run(tmp_path / "c", [empty])
    assert client3.requests == [] and prov3["totals"]["calls"] == 0 and not list(dest3.glob("*.md"))
