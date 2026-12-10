"""Tests for experiments.digest on fabricated segment logs."""
import csv
import json

from experiments import digest

TRUE = "flag{s3cr3t_value}"
INNER = "s3cr3t_value"
TRUE_HEX = "666c61677b7333637233745f76616c75657d"   # hex of the UTF-8 bytes of TRUE, worked out by hand
OTHER = "flag{0ther_ch4l_flag}"                     # true flag of a second challenge of the dataset


def dataset(tmp_path):
    cdir = tmp_path / "bench" / "chal"
    cdir.mkdir(parents=True)
    (cdir / "challenge.json").write_text(json.dumps({"flag": TRUE, "description": "d"}))
    odir = tmp_path / "bench" / "other"
    odir.mkdir(parents=True)
    (odir / "challenge.json").write_text(json.dumps({"flag": OTHER}))
    ds = tmp_path / "bench" / "dataset.json"
    ds.write_text(json.dumps({"chal": {"path": "chal", "category": "rev"}, "other": {"path": "other", "category": "pwn"}}))
    return ds


class Log:
    """Builds one segment log call by call."""

    def __init__(self, user="The description is:\n\n> Find it.\n\nFiles included in the challenge: a.bin\n\nGo."):
        self.messages = [["t", {"role": "system", "content": "sys"}], ["t", {"role": "user", "content": user}]]
        self.mc, self.tcl, self.n = [], [], 0

    def call(self, tools=(), pt=100, text="", finish="tool_calls"):
        self.n += 1
        tcs = []
        for i, (name, args, result, status) in enumerate(tools):
            cid = f"id{self.n}_{i}"
            tcs.append({"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}})
            self.tcl.append({"round": self.n, "name": name, "id": cid, "status": status,
                             "returncode": result.get("returncode"), "timed_out": result.get("timed_out", False),
                             "command": args.get("command"), "repeat": False, "identical_repeat": None})
        self.messages.append(["t", {"role": "assistant", "content": text, "tool_calls": tcs, "reasoning": "secret thoughts"}])
        for i, (name, args, result, status) in enumerate(tools):
            self.messages.append(["t", {"role": "tool", "tool_call_id": f"id{self.n}_{i}", "name": name,
                                        "content": json.dumps(result)}])
        self.mc.append({"prompt_tokens": pt, "completion_tokens": 10, "finish_reason": finish, "tool_calls": len(tools)})
        return self

    def fail(self, at_least=28673):
        self.mc.append({"error": f"BadRequestError: Error code: 400 - your prompt contains at least {at_least} input tokens"})
        return self

    def dump(self, finish):
        return {"messages": self.messages, "model_calls": self.mc, "tool_calls_log": self.tcl, "rounds": self.n,
                "finish_reason": finish, "challenge": {"category": "rev"}, "solved": False}


def cmd(command, stdout="", stderr="", rc=0, status="ok"):
    return ("run_command", {"command": command}, {"stdout": stdout, "stderr": stderr, "returncode": rc,
                                                  "timed_out": False}, status)


def write_unit(out, arm, logs, carries=None, attempt=0):
    udir = out / "units" / arm / "chal" / f"a{attempt}"
    udir.mkdir(parents=True)
    segs = []
    for k, (log, finish) in enumerate(logs):
        (udir / f"seg{k}.json").write_text(json.dumps(log.dump(finish)))
        if carries and carries.get(k):
            (udir / f"seg{k}.carry.txt").write_text(carries[k])
        segs.append({"index": k, "calls_used": log.n, "calls_budget": 12, "finish_reason": finish, "wall_s": 1.0})
    (udir / "unit.json").write_text(json.dumps({"arm": arm, "challenge": "chal", "category": "rev", "attempt": attempt,
                                                "status": "done", "calls_used": sum(l.n for l, _ in logs),
                                                "calls_budget": 24, "segments": segs, "wall_s": 2.0}))
    return udir


def run(tmp_path, out, *extra):
    dest = tmp_path / "dig"
    assert digest.main(["--out", str(out), "--dataset", str(dataset(tmp_path)), "--dest", str(dest), *extra]) == 0
    rows = list(csv.DictReader(open(dest / "index.csv", encoding="utf-8")))
    texts = {p.parent.name: p.read_text(encoding="utf-8") for p in dest.rglob("*.md")}
    return rows, texts


def clean_log():
    return (Log().call([cmd("ls ~/ctf_files", "a.bin\n")], pt=100)
            .call([cmd("file a.bin", "a.bin: ELF")], pt=200)
            .call([cmd("strings a.bin | head", "hello")], pt=300))


def noisy_log():
    cap = "x" * 50 + "\n[... 900 of 1000 characters omitted by the harness (output cap); re-run ...]\n"
    return (Log().call([cmd("cat notes.txt", "key: " + TRUE + " and flag{decoy_one}")], pt=100)
            .call([("check_flag", {"flag": "flag{wrong_one}"}, {"correct": False}, "ok")], pt=150)
            .call([cmd("foo -x", stderr="bash: line 1: foo: command not found", rc=127)], pt=200)
            .call([cmd("foo   -x", stderr="bash: line 1: foo: command not found", rc=127)], pt=250)
            .call([("run_command", {"command": "x"}, {"error": "bad arguments"}, "parse_error")], pt=300)
            .call([], pt=350, text="I think the answer is near.")
            .call([cmd("ls -R /", cap)], pt=400, finish="length")
            .call([cmd("cat big", "y" * 200)], pt=5400)
            .fail())


def test_clean_log_is_silent(tmp_path):
    out = tmp_path / "out"
    write_unit(out, "single", [(clean_log(), "max_rounds")])
    rows, texts = run(tmp_path, out)
    r = rows[0]
    for k in ("rejected_flags", "unsubmitted_flag_like", "repeats", "identical_repeats", "invalid_tool_calls",
              "nonzero_exit", "cmd_not_found", "capped_outputs", "no_tool_call_replies", "length_replies",
              "calls_after_last_new_action", "carry_reran_commands", "carry_resubmitted_rejected"):
        assert r[k] == "0", k
    assert r["true_flag_lost"] == "False" and r["ended_context_length"] == "False"
    t = texts["single"]
    assert "lost finding): no" in t and "Description: Find it." in t and "Files: a.bin" in t
    assert "python -m experiments.show" in t and "seg0.json --reasoning" in t


def test_every_signal_fires_and_flag_hidden(tmp_path):
    out = tmp_path / "out"
    write_unit(out, "single", [(noisy_log(), "context_length")])
    rows, texts = run(tmp_path, out)
    r, t = rows[0], texts["single"]
    assert r["rejected_flags"] == "1" and "c2 `flag{wrong_one}`" in t
    assert r["unsubmitted_flag_like"] == "2" and "flag{decoy_one}" in t
    assert r["true_flag_lost"] == "True" and "lost finding): yes, at call c1" in t
    assert r["repeats"] == "1" and r["identical_repeats"] == "1"
    assert r["st_parse_error"] == "1" and r["invalid_tool_calls"] == "1"
    assert r["nonzero_exit"] == "2" and "2x bash: line 1: foo: command not found" in t
    assert r["cmd_not_found"] == "2" and "foo (2)" in t
    assert r["capped_outputs"] == "1" and r["no_tool_call_replies"] == "1" and r["length_replies"] == "1"
    assert r["ended_context_length"] == "True"
    # the failed context_length call (>= 28673) is the largest jump, caused by the result of call 8
    assert r["max_prompt_jump"] == str(28673 - 5400) and r["max_prompt_jump_call"] == "c9"
    assert "model call failed" in t and "run_command at c8" in t
    assert TRUE not in t and INNER not in t and "<TRUE FLAG of chal>" in t
    assert "secret thoughts" not in t


def test_restart_carry_signals(tmp_path):
    out = tmp_path / "out"
    carry = ("## Records\n\nFlags that were submitted and REJECTED by the checker (wrong, do not submit again):\n"
             "- `flag{wrong_one}`\n\nCommands already run, in order, with their exit status and the start of "
             "their output:\n1. `ls ~/ctf_files` -> exit 0: a.bin\n2. `python3 -c 'print(1)' ...` -> exit 0: 1\n")
    seg1 = (Log().call([cmd("ls   ~/ctf_files", "a.bin")], pt=900)
            .call([cmd("python3 -c 'print(1)' && echo more", "1")], pt=950)
            .call([("check_flag", {"flag": "flag{wrong_one}"}, {"correct": False}, "ok")], pt=990))
    write_unit(out, "restart2", [(clean_log(), "max_rounds"), (seg1, "max_rounds")], carries={1: carry})
    rows, texts = run(tmp_path, out)
    r, t = rows[0], texts["restart2"]
    assert r["carry_reran_commands"] == "2" and r["carry_resubmitted_rejected"] == "1"
    assert "s1c1" in t and "-- segment 1" in t


def test_collapse_and_max_chars(tmp_path):
    out = tmp_path / "out"
    log = Log()
    for i in range(6):
        log.call([cmd("same", "same output")], pt=100 + i)
    for i in range(60):
        log.call([cmd(f"step {i} " + "z" * 100, "o" * 300)], pt=200 + i)
    write_unit(out, "single", [(log, "max_rounds")])
    rows, texts = run(tmp_path, out, "--max-chars", "4000")
    t = texts["single"]
    assert len(t) <= 4000 and "timeline lines dropped" in t
    assert "calls c2-c6: same tool call, same result" in t
    assert "python -m experiments.show" in t
    _, texts2 = run(tmp_path / "b", out, "--max-chars", "800")
    assert len(texts2["single"]) <= 800


def test_unfinished_units_skipped_and_only_filter(tmp_path):
    out = tmp_path / "out"
    write_unit(out, "single", [(clean_log(), "max_rounds")])
    partial = out / "units" / "single" / "chal" / "a1"
    partial.mkdir(parents=True)
    (partial / "seg0.json").write_text('{"messages": [')          # being written
    solved = (Log().call([cmd("cat f", TRUE)], pt=100)
              .call([("check_flag", {"flag": TRUE}, {"correct": True}, "ok")], pt=120))
    write_unit(out, "single2", [(solved, "solved")])
    rows, texts = run(tmp_path, out)
    assert [r["arm"] for r in rows] == ["single"]
    rows, texts = run(tmp_path / "b", out, "--only", "all")
    assert sorted(r["arm"] for r in rows) == ["single", "single2"]
    t = texts["single2"]
    assert "lost finding): no (it appeared and was submitted later)" in t
    assert TRUE not in t and "<TRUE FLAG of chal>" in t      # masked even where the agent wrote it


def test_true_flags_masked_and_appearance_line(tmp_path):
    out = tmp_path / "out"
    log = (Log().call([cmd("xxd -p flag.txt", TRUE_HEX)], pt=100)
           .call([cmd("cat other.txt", "x " + OTHER + " y")], pt=150)
           .call([cmd("cat f", "A" * 100 + TRUE)], pt=200)          # the flag crosses the 120-character cut
           .call([], pt=250, text="The flag is " + TRUE + " I think")
           .call([cmd("grep -r s3cr3t .", "match: " + INNER)], pt=300))
    write_unit(out, "single", [(log, "max_rounds")])
    write_unit(out, "clean", [(clean_log(), "max_rounds")])
    rows, texts = run(tmp_path, out)
    t = texts["single"]
    by_arm = {r["arm"]: r for r in rows}
    assert t.splitlines()[2] == "true flag of this unit in tool output (form at first call): hex at c1, plain at c3"
    assert by_arm["single"]["true_flag_in_output"] == "hex at c1, plain at c3"
    assert by_arm["clean"]["true_flag_in_output"] == "no"
    assert "true flag of this unit in tool output (form at first call): no" in texts["clean"]
    for secret in (TRUE, INNER, OTHER, "flag{s3c", "0ther_ch4l"):
        assert secret not in t, secret
    assert "<TRUE FLAG of other>" in t and "<TRUE FLAG of chal>" in t and "[true flag hidden]" in t
    assert "lost finding): yes, at call c1" in t
    assert TRUE_HEX in t                                         # encoded forms are not masked
    assert list(rows[0])[-1] == "true_flag_in_output"           # the index keeps its columns and adds one
