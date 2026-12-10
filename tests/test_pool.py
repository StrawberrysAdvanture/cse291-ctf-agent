"""Tests for experiments/pool.py (memory pooled over many attempts) and the runner's carry mode "pool"."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from experiments import pool, run_matrix  # noqa: E402
from test_experiments import make_world, run, unit  # noqa: E402

FLAG = "flag{p00led_m3m0ry_w0rks_7781}"


def rc(stdout="", stderr="", code=0, timed_out=False):
    return {"stdout": stdout, "stderr": stderr, "returncode": code, "timed_out": timed_out}


def cmd(command, result):
    return ("run_command", {"command": command}, result)


def write_unit(out, arm, chal, attempt, segments, solved=False, category="rev"):
    """A finished unit whose segment logs hold the given (tool, arguments, result) calls."""
    udir = Path(out) / "units" / arm / chal / f"a{attempt}"
    udir.mkdir(parents=True)
    listed = []
    for k, calls in enumerate(segments):
        msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "task"}]
        for i, (tool, args, result) in enumerate(calls):
            cid = f"c{k}_{i}"
            msgs.append({"role": "assistant", "content": "", "tool_calls": [
                {"id": cid, "type": "function", "function": {"name": tool, "arguments": json.dumps(args)}}]})
            msgs.append({"role": "tool", "tool_call_id": cid, "name": tool, "content": json.dumps(result)})
        (udir / f"seg{k}.json").write_text(json.dumps({"messages": msgs, "rounds": len(calls), "finish_reason": "max_rounds",
                                                       "start_time": k}))
        listed.append({"index": k, "logfile": f"seg{k}.json", "crashed": False, "calls_used": len(calls)})
    (udir / "unit.json").write_text(json.dumps({
        "arm": arm, "challenge": chal, "category": category, "attempt": attempt, "status": "done",
        "solved": solved, "calls_used": sum(len(s) for s in segments), "segments": listed}))


def make_bench(tmp, chals):
    """chals: name -> (category, [files]). Returns the dataset path."""
    ds = {}
    for name, (category, files) in chals.items():
        d = tmp / "bench" / "test" / name
        d.mkdir(parents=True)
        (d / "challenge.json").write_text(json.dumps({"name": name, "flag": FLAG, "files": files,
                                                      "category": category}))
        ds[name] = {"category": category, "path": f"test/{name}", "challenge": name}
    path = tmp / "bench" / "ds.json"
    path.write_text(json.dumps(ds))
    return path


# ----------------------------------------------------------------------------- classification
@pytest.mark.parametrize("result,kind", [
    (rc("ELF 64-bit"), "ok"),
    (rc(""), "ok_silent"),
    (rc("", "cat: x: No such file or directory", 1), "no_such_file"),
    (rc("", "strings: 'x': No such file", 1), "no_such_file"),
    (rc("", "bash: line 1: ./prog: No such file or directory", 127), "no_such_file"),
    (rc("stfu: cannot open `stfu' (No such file or directory)"), "no_such_file"),
    (rc("", "bash: line 1: less: command not found", 127), "not_installed"),
    (rc("", "", 127), "not_installed"),
    (rc("", "bash: line 1: /home/ctfplayer/ctf_files/p: Permission denied", 126), "permission"),
    (rc("", '  File "<string>", line 1\nSyntaxError: invalid syntax', 1), "syntax"),
    (rc("", "bash: -c: line 1: unexpected EOF while looking for matching `''", 2), "syntax"),
    (rc("partial", "", None, True), "timeout"),
    (rc("Reading symbols from p...\n(gdb) quit"), "prompt"),
    (rc(" -- hello\n[0x00001060]> [0x00001060]>"), "prompt"),
    (rc("", "boom", 3), "failed"),
])
def test_classify_run_command(result, kind):
    assert pool.classify("run_command", result) == kind


def test_classify_other_tools():
    assert pool.classify("check_flag", {"correct": True}) == "flag_ok"
    assert pool.classify("check_flag", {"correct": False}) == "wrong_flag"
    assert pool.classify("radare2", {"error": "Unknown tool radare2"}) == "unknown_tool"
    assert pool.classify("decompile_function", {"error": "Function main not found"}) == "tool_error"
    assert pool.classify("decompile_function", {"decompilation": "int main() {}"}) == "ok"


def test_template_replaces_file_names_and_long_literals():
    names = ["weissman.csawlz", "attachment/prog", "attachment/vm"]
    assert pool.template("cat /home/ctfplayer/ctf_files/weissman.csawlz", names) == "cat ~/ctf_files/FILE.csawlz"
    assert pool.template("strings  ~/ctf_files/attachment/vm | head", names) == "strings ~/ctf_files/FILE | head"
    assert pool.template("file weissman.csawlz", names) == "file FILE.csawlz"
    assert pool.template("./prog", names) == "./FILE"
    assert pool.template("./vm", names) == "./vm"                               # names under 3 characters stay
    assert pool.template("r2 -d weissman", names) == "r2 -d weissman"          # the stem only on request
    assert pool.template("r2 -d weissman", names, stems=True) == "r2 -d FILE"
    assert pool.template("echo 809fdd88dafa96e3ee60c8f179f2d889 | xxd -r -p", names) == "echo <DATA> | xxd -r -p"
    assert pool.template("ls ~/ctf_files", names) == "ls ~/ctf_files"


def test_program_of():
    assert pool.program_of("cd ~/ctf_files && strings x | grep flag") == "strings"
    assert pool.program_of("FOO=1 sudo python -c 'print(1)'") == "python3 -c"
    assert pool.program_of("python3 solve.py") == "python3"
    assert pool.program_of("./prog arg") == "(a file run directly)"
    assert pool.program_of("r2 -q -c afl x") == "radare2"
    assert pool.program_of("timeout 5 gdb -q x") == "gdb"


def test_masker_removes_flag_inner_part_and_a_cut_flag():
    mask = pool.masker(FLAG)
    assert mask(f"x {FLAG} y") == "x <flag> y"
    assert mask("inner p00led_m3m0ry_w0rks_7781 here") == "inner <flag> here"
    assert "p00led" not in mask("Password: flag{p00led_m3m0ry_w ...")      # cut by an output cap
    assert mask("flag{other}") == "flag{other}"
    assert pool.masker(None)("text") == "text"


# ----------------------------------------------------------------------------- scope: general
@pytest.fixture()
def dev(tmp_path):
    ds = make_bench(tmp_path, {"dev-a": ("rev", ["prog"]), "dev-b": ("rev", ["tool.bin"]),
                               "dev-c": ("crypto", ["ct.txt"]), "held-x": ("rev", ["h"])})
    out = tmp_path / "out"
    for i, (chal, name) in enumerate([("dev-a", "prog"), ("dev-b", "tool.bin"), ("dev-a", "prog"), ("dev-b", "tool.bin")]):
        write_unit(out, "retry", chal, i, [[
            cmd(f"strings {name}", rc("", f"strings: '{name}': No such file", 1)),
            cmd("ls", rc("ctf_files")),
            cmd(f"strings ~/ctf_files/{name}", rc(f"lots of text {FLAG} more")),
            cmd(f"gdb -q ~/ctf_files/{name}", rc("(gdb) quit")),
            cmd(f"gdb -batch -ex 'info functions' ~/ctf_files/{name}", rc("0x1139 main")),
            ("radare2", {"command": "afl"}, {"error": "Unknown tool radare2"}),
            cmd(f"radare2 -q -c afl ~/ctf_files/{name}", rc("0x1139 main")),
            cmd("apt-get install foo", rc("Reading package lists")),
        ]])
    write_unit(out, "single", "dev-c", 0, [[cmd("cat ~/ctf_files/ct.txt", rc("0101"))]], category="crypto")
    return {"ds": ds, "out": out, "tmp": tmp_path}


def test_general_names_the_fix_and_shows_only_forms_that_worked(dev):
    dest = dev["tmp"] / "skills"
    p = pool.build("general", [dev["out"]], dev["ds"], dest, hide_prefix=[str(dev["tmp"])])
    general = (dest / "general.md").read_text()
    assert "A file was not found where the command looked (in 4 attempts on 2 challenges)" in general
    assert "the same command with the file written as ~/ctf_files/FILE then worked" in general
    assert "`strings ~/ctf_files/FILE`" in general
    assert "`strings FILE`" not in general                      # a form that failed is never printed as code
    assert "printed its prompt" in general and "`gdb -batch -ex 'info functions' ~/ctf_files/FILE`" in general
    assert "`gdb -q ~/ctf_files/FILE`" not in general
    assert "Called as tools: radare2." in general and "`radare2 -q -c afl ~/ctf_files/FILE`" in general
    rev = (dest / "rev.md").read_text()
    assert "- `strings ~/ctf_files/FILE` (2 challenges)" in rev
    assert "apt-get" not in rev and "gdb -q" not in rev         # installers and prompt-only runs are not forms that worked
    assert not (dest / "misc.md").exists() and (dest / "crypto.md").exists()
    for f in dest.glob("*.md"):
        assert FLAG not in f.read_text() and "p00led" not in f.read_text()
    assert p["kinds"]["no_such_file"] == {"units": 4, "challenges": 2, "worked_next": {"full_path": 4}}
    assert p["units_used"] == 5 and all(str(dev["tmp"]) not in s["out"] for s in p["sources"])
    assert json.loads((dest / "provenance.json").read_text())["files"]["general.md"]["chars"] == len(general.rstrip())


def test_general_refuses_a_source_challenge_on_the_forbidden_list(dev):
    forbid = dev["tmp"] / "heldout.txt"
    forbid.write_text("held-x\ndev-b\n")
    with pytest.raises(pool.PoolError, match="forbidden list"):
        pool.build("general", [dev["out"]], dev["ds"], dev["tmp"] / "s2", forbid_list=str(forbid))
    forbid.write_text("held-x\n")
    pool.build("general", [dev["out"]], dev["ds"], dev["tmp"] / "s3", forbid_list=str(forbid))


def test_build_stops_on_missing_input(tmp_path):
    ds = make_bench(tmp_path, {"a": ("rev", [])})
    with pytest.raises(pool.PoolError, match="no units directory"):
        pool.build("general", [tmp_path / "nothing"], ds, tmp_path / "d")
    (tmp_path / "empty" / "units").mkdir(parents=True)
    with pytest.raises(pool.PoolError, match="no finished unit"):
        pool.build("challenge", [tmp_path / "empty"], ds, tmp_path / "d")


# ----------------------------------------------------------------------------- scope: challenge
@pytest.fixture()
def held(tmp_path):
    ds = make_bench(tmp_path, {"chal-a": ("rev", ["prog"]), "chal-b": ("crypto", ["ct"])})
    out = tmp_path / "out"
    for k in range(3):
        write_unit(out, "retry", "chal-a", k, [[
            cmd("file ~/ctf_files/prog", rc("/home/ctfplayer/ctf_files/prog: ELF 64-bit")),
            ("disassemble_function", {"path": "prog", "function": "main"}, {"disassembly": "PUSH RBP"}),
            ("decompile_function", {"path": "~/ctf_files/prog", "function": "main"}, {"decompilation": "int main(){}"}),
            cmd("./prog", rc("", "bash: line 1: ./prog: No such file or directory", 127)),
            ("check_flag", {"flag": "flag{guess}"}, {"correct": False}),
        ]])
    write_unit(out, "memory_note", "chal-a", 3, [
        [cmd("./prog", rc("", "bash: line 1: ./prog: No such file or directory", 127))],
        [cmd("chmod +x ~/ctf_files/prog", rc("")),
         cmd("~/ctf_files/prog", rc(f"The answer is {FLAG} and a very long tail " + "x" * 400)),
         ("check_flag", {"flag": FLAG}, {"correct": True})]], solved=True)
    write_unit(out, "retry", "chal-a", 4, [[cmd("id", rc("uid=1000"))]])       # beyond --max-attempt
    write_unit(out, "single", "chal-b", 0, [[cmd("cat ~/ctf_files/ct", rc("0101"))]], category="crypto")
    return {"ds": ds, "out": out, "tmp": tmp_path}


def test_challenge_text_holds_what_is_known_and_no_flag(held):
    dest = held["tmp"] / "pool"
    p = pool.build("challenge", [held["out"]], held["ds"], dest, max_attempt=4)
    text = (dest / "chal-a.md").read_text()
    assert text.startswith("## What 4 earlier attempts at this challenge found")
    assert "(19 model calls in total)" in text and "1 of them found the flag" in text
    assert "- `file ~/ctf_files/prog` (3 attempts) -> /home/ctfplayer/ctf_files/prog: ELF 64-bit" in text
    assert '`decompile_function(path="~/ctf_files/prog", function="main")` (3 attempts) -> int main(){}' in text
    assert "disassemble_function" not in text                    # superseded by the decompilation
    assert "./prog" not in text and "flag{guess}" not in text    # nothing that failed, no rejected flag
    assert FLAG not in text and "p00led" not in text
    steps = text.split("Steps that worked")[1]
    assert "1. `chmod +x ~/ctf_files/prog` -> (no output)" in steps
    assert "2. `~/ctf_files/prog` -> The answer is <flag> and a very long tail" in steps
    assert "3. check_flag(<flag>) -> correct" in steps
    assert p["per_challenge"]["chal-a"]["units"] == 4 and p["skipped"] == {"attempt beyond --max-attempt": 1}
    assert (dest / "chal-b.md").read_text().count("\n- ") == 1 and p["history"] is False


def test_challenge_history_adds_failed_forms_and_rejected_flags(held):
    dest = held["tmp"] / "pool_history"
    pool.build("challenge", [held["out"]], held["ds"], dest, max_attempt=4, history=True)
    text = (dest / "chal-a.md").read_text()
    assert "Forms that failed here:\n- `./prog` (4 attempts) -> bash: line 1: ./prog: No such file or directory" in text
    assert "Flags that were submitted and rejected (wrong): `flag{guess}`." in text
    assert FLAG not in text


def test_a_flag_of_another_challenge_is_removed_too(tmp_path):
    """Two challenges can share a file: an attempt at one prints or submits the other's flag."""
    other = "flag{the_0ther_challenge_fl4g_55}"
    ds = make_bench(tmp_path, {"net-1": ("misc", ["cap.pcap"]), "net-2": ("misc", ["cap.pcap"])})
    cj = tmp_path / "bench" / "test" / "net-2" / "challenge.json"
    cj.write_text(json.dumps({**json.loads(cj.read_text()), "flag": other}))
    out = tmp_path / "out"
    for k in range(2):
        write_unit(out, "retry", "net-1", k, [[
            cmd("strings ~/ctf_files/cap.pcap", rc(f"a {FLAG} b {other} c")),
            ("check_flag", {"flag": other}, {"correct": False})]], category="misc")
    pool.build("challenge", [out], ds, tmp_path / "pool", history=True)
    text = (tmp_path / "pool" / "net-1.md").read_text()
    assert FLAG not in text and other not in text and "0ther_challenge" not in text
    assert "rejected (wrong): `<flag>`" in text


def test_challenge_text_respects_the_size_limit(held):
    dest = held["tmp"] / "small"
    pool.build("challenge", [held["out"]], held["ds"], dest, max_attempt=4, max_chars=700, history=True)
    assert all(len(f.read_text()) <= 701 for f in dest.glob("*.md"))


# ----------------------------------------------------------------------------- runner: carry mode "pool"
def test_runner_gives_the_pooled_text_to_every_segment(tmp_path):
    chals = ["late-a", "giveup-a"]
    pdir = tmp_path / "pooldir"
    pdir.mkdir()
    (pdir / "late-a.md").write_text("FACTS: the notes file holds it\n")
    (pdir / "giveup-a.md").write_text("nothing known\n")
    arms = [{"name": "retry", "config": "base.yaml", "segment_calls": 7, "carry": "none"},
            {"name": "retry_pool", "config": "base.yaml", "segment_calls": 7, "carry": "pool", "pool_dir": str(pdir)}]
    plan, _ = make_world(tmp_path, chals=chals, arms=arms, budget=14)
    assert run(plan, tmp_path / "out") == 0
    out = tmp_path / "out"
    u = unit(out, "retry_pool", "late-a")
    # the stub's "late" challenge is solved only when the first message holds FACTS: here in segment 0
    assert u["solved"] and u["solved_segment"] == 0 and u["carry_calls"] == 0
    assert (out / "units/retry_pool/late-a/a0/seg0.carry.txt").read_text() == "FACTS: the notes file holds it"
    assert not unit(out, "retry", "late-a")["solved"]
    g = unit(out, "retry_pool", "giveup-a")
    assert len(g["segments"]) >= 2 and [c["before_segment"] for c in g["carries"]] == list(range(len(g["segments"])))
    assert {c["stats"]["mode"] for c in g["carries"]} == {"pool"} and g["calls_used"] <= 14
    for k in range(len(g["segments"])):
        assert (out / f"units/retry_pool/giveup-a/a0/seg{k}.carry.txt").read_text() == "nothing known"


def test_runner_refuses_a_pool_dir_without_a_file_for_every_challenge(tmp_path):
    pdir = tmp_path / "pooldir"
    pdir.mkdir()
    (pdir / "late-a.md").write_text("x\n")
    arms = [{"name": "retry_pool", "config": "base.yaml", "segment_calls": 7, "carry": "pool", "pool_dir": str(pdir)}]
    plan, _ = make_world(tmp_path, chals=["late-a", "giveup-a"], arms=arms, budget=14)
    with pytest.raises(run_matrix.PlanError, match="no file for 1 challenges: giveup-a"):
        run(plan, tmp_path / "out")


def test_plan_checks_pool_dir(tmp_path):
    for arm, message in [({"carry": "pool"}, "needs 'pool_dir'"), ({"carry": "none", "pool_dir": "x"}, "only read with carry 'pool'")]:
        arms = [{"name": "a", "config": "base.yaml", "segment_calls": 7, **arm}]
        plan, _ = make_world(tmp_path, chals=["late-a"], arms=arms, budget=14)
        with pytest.raises(run_matrix.PlanError, match=message):
            run_matrix.load_plan(plan)


# ----------------------------------------------------------------------------- experiments/process.py
def test_process_contrasts_are_ratios_of_sums_per_challenge(tmp_path):
    from experiments import process
    cols = ["arm", "challenge", "status", "solved", "tool_calls", "calls_used", "carry_calls", "repeats", "no_such_file",
            "no_tool_call_replies", "calls_after_last_new_action", "distinct_actions", "shell_nonzero",
            "st_parse_error", "st_unknown_tool", "st_error", "st_timeout"]
    rows = [("retry", "c1", "done", "False", 10, 10, 0, 5, 2, 0, 3, 5, 4, 0, 0, 1, 0),
            ("retry", "c1", "done", "False", 10, 10, 0, 1, 0, 0, 1, 9, 0, 0, 0, 0, 0),
            ("retry", "c2", "done", "True", 4, 5, 0, 0, 0, 1, 0, 4, 1, 0, 0, 0, 0),
            ("retry_skills", "c1", "done", "True", 20, 10, 0, 2, 0, 0, 0, 18, 2, 0, 0, 0, 0),
            ("retry_skills", "c2", "done", "True", 5, 5, 0, 0, 0, 0, 0, 5, 0, 0, 0, 0, 0),
            ("retry_skills", "c3", "error", "False", 5, 5, 0, 0, 0, 0, 0, 5, 5, 0, 0, 0, 0)]
    units = tmp_path / "units.csv"
    units.write_text(",".join(cols) + "\n" + "\n".join(",".join(str(v) for v in r) for r in rows) + "\n")
    table = process.load(units)
    assert set(table["retry_skills"]) == {"c1", "c2"}                      # the unit that did not finish is left out
    assert process.value(table["retry"]["c1"], "failed_calls") == pytest.approx(100 * 5 / 20)
    assert process.value(table["retry"]["c1"], "repeats") == pytest.approx(30.0)
    c = process.contrast(table, "retry_skills", "retry", "failed_calls")
    assert c["n"] == 2 and c["mean"] == pytest.approx(((10 - 25) + (0 - 25)) / 2) and (c["pos"], c["neg"]) == (0, 2)
    assert process.contrast(table, "retry_skills", "retry", "solved")["mean"] == pytest.approx(50.0)
    process.main(["--units", str(units), "--dest", str(tmp_path / "rep")])
    text = (tmp_path / "rep" / "process.md").read_text()
    assert "| retry_skills - retry | 2 | -20.00 |" in text and "## Contrasts: solved" in text
    only = tmp_path / "only.txt"
    only.write_text("c2\n")
    process.main(["--units", str(units), "--dest", str(tmp_path / "rep"), "--only-challenges", str(only), "--suffix", "sub"])
    assert "| retry_skills - retry | 1 |" in (tmp_path / "rep" / "process.sub.md").read_text()
