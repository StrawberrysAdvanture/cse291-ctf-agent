"""Tests for experiments/pool.py (memory pooled over many attempts) and the runner's carry mode "pool"."""
import base64
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from experiments import pool, run_matrix, sanitize, score  # noqa: E402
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


# ----------------------------------------------------------------------------- flags in hex or base64, host details
OTHER = "flag{t3st_only_not_a_real_one}"


def xxd(s):
    """s as xxd prints it: the offset, then the hex of two bytes to a group, the groups separated by spaces."""
    h = s.encode().hex()
    return "00000000: " + " ".join(h[i:i + 4] for i in range(0, len(h), 4))


def b64(s):
    return base64.b64encode(s.encode()).decode()


def build_shown(tmp_path, command, shown):
    """Two attempts at chal-e whose second call returned `shown`; chal-o, never attempted, has the flag
    OTHER. Returns the provenance, the text of chal-e.md, the output directory and the dataset path."""
    ds = make_bench(tmp_path, {"chal-e": ("forensics", ["dump.bin"]), "chal-o": ("forensics", ["x"])})
    cj = tmp_path / "bench" / "test" / "chal-o" / "challenge.json"
    cj.write_text(json.dumps({**json.loads(cj.read_text()), "flag": OTHER}))
    out = tmp_path / "out"
    for k in range(2):
        write_unit(out, "retry", "chal-e", k, [[cmd("file ~/ctf_files/dump.bin", rc("dump.bin: data")),
                                                 cmd(command, rc(shown))]], category="forensics")
    p = pool.build("challenge", [out], ds, tmp_path / "pool")
    return p, (tmp_path / "pool" / "chal-e.md").read_text(), out, ds


def test_a_flag_shown_in_hex_is_removed_with_its_line(tmp_path):
    shown = xxd(FLAG)
    assert score.flag_form_matcher(FLAG)(shown) == "hex"                    # the scorer counts it as seen
    p, text, _, _ = build_shown(tmp_path, "xxd ~/ctf_files/dump.bin | head -2", shown)
    assert score.flag_form_matcher(FLAG)(text) is None
    assert text.endswith(f"\n- {pool.ENCODED_MARK}\n") and "-> dump.bin: data\n" in text
    assert p["encoded_lines_removed"] == {"chal-e.md": 1} and p["host_details_replaced"] == {}
    assert p["files"]["chal-e.md"]["chars"] == len(text.rstrip())
    assert json.loads((tmp_path / "pool" / "provenance.json").read_text())["encoded_lines_removed"] == {"chal-e.md": 1}


def test_a_flag_shown_in_base64_is_removed_with_its_line(tmp_path):
    shown = b64(FLAG)
    assert score.flag_form_matcher(FLAG)(shown) == "base64"
    p, text, _, _ = build_shown(tmp_path, "base64 ~/ctf_files/dump.bin", shown)
    assert score.flag_form_matcher(FLAG)(text) is None
    assert f"returned:\n- {pool.ENCODED_MARK}\n- `file ~/ctf_files/dump.bin`" in text
    assert p["encoded_lines_removed"] == {"chal-e.md": 1}


def test_an_encoded_flag_of_another_challenge_is_removed_too(tmp_path):
    shown = b64(OTHER[5:-1])                                                  # the inner part is enough
    assert score.flag_form_matcher(OTHER)(shown) == "base64" and score.flag_form_matcher(FLAG)(shown) is None
    p, text, _, _ = build_shown(tmp_path, "strings ~/ctf_files/dump.bin | tail -1", shown)
    assert score.flag_form_matcher(OTHER)(text) is None and "t3st_only" not in text
    assert f"\n- {pool.ENCODED_MARK}\n" in text and p["encoded_lines_removed"] == {"chal-e.md": 1}


def test_without_an_encoded_flag_the_text_is_the_rendered_text(tmp_path):
    shown = xxd("only data bytes, no flag") + " " + b64("other bytes entirely, no flag either")
    p, text, out, ds = build_shown(tmp_path, "xxd ~/ctf_files/dump.bin", shown)
    assert pool.ENCODED_MARK not in text and f"-> {shown}" in text
    assert p["encoded_lines_removed"] == {} and p["host_details_replaced"] == {}
    units, _, flags = pool.load_units([out], ds)
    rendered, _ = pool.render_challenge(units, 3200)
    assert text == rendered.rstrip() + "\n"
    assert pool.drop_encoded(rendered, pool.encoded_finder(flags), "chal-e.md") == (rendered, 0)


def test_encoded_forms_are_the_scorers_and_a_plain_match_does_not_hide_them():
    flags = {"chal-a": FLAG, "chal-b": OTHER, "chal-c": OTHER}
    find = pool.encoded_finder(flags)
    upper = "".join(f"\\x{b:02X}" for b in FLAG.encode())                     # every separator kind, either case
    mixed = " 0X".join(f"{b:02X}" for b in OTHER[5:-1].encode()) + "\n:,"
    cases = [(xxd(FLAG), ["chal-a"]), (b64(OTHER), ["chal-b", "chal-c"]), (b64(OTHER[5:-1]), ["chal-b", "chal-c"]),
             (upper, ["chal-a"]), (f"data {mixed}", ["chal-b", "chal-c"]), (upper[:-8], []),     # inner part cut
             ("0x1139 main", []), (b64("other bytes entirely"), []), ("", [])]
    for text, chals in cases:
        assert sorted(c for cs in find(text).values() for c in cs) == chals
        assert sorted(c for c, f in flags.items() if score.flag_form_matcher(f)(text)) == chals   # the scorer agrees
    both = f"inner {FLAG[5:-1]} and {xxd(FLAG)}"
    assert score.flag_form_matcher(FLAG)(both) == "plain" and list(find(both).values()) == [["chal-a"]]


def test_a_form_across_a_line_break_goes_by_the_coarse_pass_or_stops_the_build():
    find = pool.encoded_finder({"chal-a": FLAG})
    h = FLAG.encode().hex()
    text = f"intro line\n- a {h[:30]}\n{h[30:]} b\nlast line"
    assert find(text) and not any(find(line) for line in text.split("\n"))
    clean, n = pool.drop_encoded(text, find, "chal-a.md")
    assert (clean, n) == (f"intro line\n- {pool.ENCODED_MARK}\n{pool.ENCODED_MARK}\nlast line", 2)
    assert score.flag_form_matcher(FLAG)(clean) is None
    short = "x\n" + "\n".join(h[i:i + 4] for i in range(0, len(h), 4)) + "\ny"   # no line long enough
    with pytest.raises(pool.PoolError, match="chal-a.md") as e:
        pool.drop_encoded(short, find, "chal-a.md")
    assert "p00led" not in str(e.value) and h[:8] not in str(e.value)


def test_check_clean_refuses_an_encoded_flag_without_naming_it():
    flags = {"chal-a": FLAG, "chal-b": OTHER}
    pool._check_clean("- `xxd x` -> 00000000: 0011 2233", flags, "chal-a.md")
    commas = ",".join(f"0x{b:02x}" for b in FLAG.encode())                  # as a C array prints it
    for text, chal in ((f"- `xxd x` -> {xxd(OTHER)}", "chal-b"), (f"bytes {commas}", "chal-a")):
        with pytest.raises(pool.PoolError, match=f"chal-a.md: .* {chal} in hex or base64 form") as e:
            pool._check_clean(text, flags, "chal-a.md")
        assert "t3st" not in str(e.value) and "p00led" not in str(e.value)


@pytest.fixture()
def machine(monkeypatch):
    """The sanitizer's rules for an invented machine, of the shapes sanitize.py builds: mount root
    /mnt/vault, user mallory, host gpu9, and the generic /home rule."""
    home = r"/(?:home|Users)/(?!" + sanitize.SANDBOX_USER + r"\b)" + sanitize.SEG
    monkeypatch.setattr(sanitize, "SUBS", [
        (re.compile(r"/mnt/vault(?:/" + sanitize.SEG + ")?"), "<HOST_PATH>"),
        (re.compile(home), "<HOME>"),
        (re.compile("mallory"), "<USER>"),
        (re.compile(r"[A-Za-z0-9_.-]*gpu9[A-Za-z0-9_.-]*", re.I), "<HOST>")])
    monkeypatch.setattr(sanitize, "CHECKS", [
        ("user name", re.compile("mallory")), ("/mnt/vault path", re.compile(r"/mnt/vault\b")),
        ("/home path", re.compile(home)), ("host gpu9", re.compile("gpu9", re.I))])


def test_this_machines_details_are_replaced_and_other_home_paths_kept(tmp_path, machine):
    ds = make_bench(tmp_path, {"chal-h": ("misc", ["notes.txt"])})
    out = tmp_path / "out"
    for k in range(2):
        write_unit(out, "retry", "chal-h", k, [[
            cmd("file ~/ctf_files/notes.txt", rc("/home/ctfplayer/ctf_files/notes.txt: ASCII text")),
            cmd("cat /home/alice/notes.txt", rc("reminder from /home/alice/notes.txt")),
            cmd("ls /home/mallory/x", rc("/home/mallory/x")),
            cmd("ls /mnt/vault/run/x", rc("/mnt/vault/run/x"))]], category="misc")
    p = pool.build("challenge", [out], ds, tmp_path / "pool", history=True)
    text = (tmp_path / "pool" / "chal-h.md").read_text()
    assert "- `ls <HOST_PATH>/x` (2 attempts) -> <HOST_PATH>/x\n" in text and "vault" not in text
    assert "- `ls /home/<USER>/x` (2 attempts) -> /home/<USER>/x\n" in text and "mallory" not in text
    assert "- `cat /home/alice/notes.txt` (2 attempts) -> reminder from /home/alice/notes.txt\n" in text
    assert "-> /home/ctfplayer/ctf_files/notes.txt: ASCII text" in text and "<HOME>" not in text
    assert p["host_details_replaced"] == {"chal-h.md": 2} and p["encoded_lines_removed"] == {}


def test_check_clean_names_the_kind_of_machine_detail_not_the_name(machine):
    flags = {"chal-h": FLAG}
    for text, kind, name in (("see /mnt/vault/run/x", "machine path", "vault"), ("by mallory", "user name", "mallory"),
                             ("on node-gpu9.lab", "host name", "gpu9")):
        with pytest.raises(pool.PoolError, match=rf"chal-h\.md: the text still holds a detail of this machine \({kind}\)$") as e:
            pool._check_clean(text, flags, "chal-h.md")
        assert name not in str(e.value)
    pool._check_clean("see /home/alice/notes.txt and /home/ctfplayer/ctf_files/x", flags, "chal-h.md")


def test_the_home_rule_left_out_is_found_in_sanitize():
    """A rename in sanitize.py must fail here, not bring the /home rule back into pooled texts."""
    assert sum(1 for _, rep in sanitize.SUBS if rep == pool._HOME_SUB) == 1
    assert sum(1 for label, _ in sanitize.CHECKS if label == pool._HOME_CHECK) == 1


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
