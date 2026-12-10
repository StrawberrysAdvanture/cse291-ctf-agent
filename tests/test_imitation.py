"""Tests for experiments/imitation.py (how often an arm runs the calls its pooled record printed)."""
import csv
import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from experiments import imitation, pool, process  # noqa: E402
from test_pool import FLAG, cmd, make_bench, rc, write_unit  # noqa: E402

NO_FILE = rc("", "bash: line 1: ./prog: No such file or directory", 127)
GUESS = ("check_flag", {"flag": "flag{guess}"}, {"correct": False})


@pytest.fixture()
def world(tmp_path):
    """Records built by pool.py from a first job, and a second job with the three arms.

    chal-a: two earlier attempts ran `file`, `strings` and `~/ctf_files/prog` with output and
    `./prog` without the file: the plain record lists the three, the history record also lists
    `./prog` as failed with `~/ctf_files/prog` as the form that then worked. chal-b: two attempts
    ran `cat` with output; nothing failed, so its history record has no failed-forms section."""
    ds = make_bench(tmp_path, {"chal-a": ("rev", ["prog"]), "chal-b": ("crypto", ["ct"])})
    src = tmp_path / "first" / "out"
    for k in range(2):
        write_unit(src, "retry", "chal-a", k, [[
            cmd("file ~/ctf_files/prog", rc("/home/ctfplayer/ctf_files/prog: ELF 64-bit")),
            cmd("strings ~/ctf_files/prog", rc("hello")),
            cmd("./prog", NO_FILE),
            cmd("~/ctf_files/prog", rc("Hello"))]])
        write_unit(src, "retry", "chal-b", k, [[cmd("cat ~/ctf_files/ct", rc("0101"))]], category="crypto")
    plain, history = tmp_path / "pool", tmp_path / "pool_history"
    pool.build("challenge", [src], ds, plain)
    pool.build("challenge", [src], ds, history, history=True)

    out = tmp_path / "second" / "out"
    write_unit(out, "retry", "chal-a", 0, [
        [cmd("file ~/ctf_files/prog", rc("ELF")),                  # matches
         cmd("ls", rc("ctf_files"))],
        [GUESS]])                                                  # a segment with no call
    write_unit(out, "retry", "chal-a", 1, [[cmd("file ~/ctf_files/prog", rc("ELF"))]])
    udir = out / "units" / "retry" / "chal-a" / "a1"                # a unit not done
    (udir / "unit.json").write_text(json.dumps({**json.loads((udir / "unit.json").read_text()), "status": "error"}))
    write_unit(out, "retry", "chal-b", 0, [[cmd("cat ~/ctf_files/ct", rc("0101"))]], category="crypto")
    write_unit(out, "retry_pool", "chal-a", 0, [[
        cmd("strings \t ~/ctf_files/prog ", rc("hello")),         # differs in whitespace only: matches
        cmd("strings -n 8 ~/ctf_files/prog", rc("hello")),        # differs in an argument: no match
        cmd("./prog", NO_FILE),                                    # a failed form
        cmd("~/ctf_files/prog", rc("Hello"))]])                    # returned; the failed bullet's second form
    write_unit(out, "retry_pool", "chal-b", 0, [[cmd("cat ~/ctf_files/ct", rc("0101")),
                                                  cmd("xxd ~/ctf_files/ct", rc("00"))]], category="crypto")
    write_unit(out, "retry_pool_history", "chal-a", 0, [
        [cmd("./prog", NO_FILE), cmd("./prog", NO_FILE), cmd("file ~/ctf_files/prog", rc("ELF"))],
        []])                                                       # a segment with no call
    write_unit(out, "retry_pool_history", "chal-b", 0, [[cmd("cat ~/ctf_files/ct", rc("0101"))]], category="crypto")
    for chal in ("chal-a", "chal-b"):                              # the runner's log of the carried text
        uj = out / "units" / "retry_pool" / chal / "a0" / "unit.json"
        sha = hashlib.sha256((plain / f"{chal}.md").read_text().strip().encode()).hexdigest()
        uj.write_text(json.dumps({**json.loads(uj.read_text()),
                                  "carries": [{"before_segment": 0, "model_calls": 0, "stats": {"mode": "pool", "sha256": sha}}]}))
    return {"ds": ds, "src": src, "out": out, "plain": plain, "history": history, "tmp": tmp_path}


def test_records_parse_as_the_builder_wrote_them(world):
    a = imitation.read_record(world["history"], "chal-a", "history")
    assert a["returned"] == [("file ~/ctf_files/prog", 2), ("strings ~/ctf_files/prog", 2), ("~/ctf_files/prog", 2)]
    assert a["failed"] == [("./prog", 2)]                          # not the second backticked form
    assert "; `~/ctf_files/prog` then worked" in a["text"]
    assert imitation.read_record(world["history"], "chal-b", "history")["failed"] is None
    assert imitation.read_record(world["plain"], "chal-a", "plain")["failed"] is None


def test_outcomes_checked_by_hand(world):
    arms = imitation.parse_arms(imitation.DEFAULT_ARMS)
    r = imitation.measure(world["out"], world["ds"], world["plain"], world["history"], arms)
    v = r["values"]
    assert v["ran_returned_plain"]["base"] == {"chal-a": pytest.approx(50.0), "chal-b": pytest.approx(100.0)}
    assert v["ran_returned_plain"]["pool"] == {"chal-a": pytest.approx(50.0), "chal-b": pytest.approx(50.0)}
    assert v["ran_returned_history"]["history"] == {"chal-a": pytest.approx(100 / 3), "chal-b": pytest.approx(100.0)}
    assert v["ran_failed"]["base"] == {"chal-a": pytest.approx(0.0)}           # chal-b has no failed list
    assert v["ran_failed"]["pool"] == {"chal-a": pytest.approx(25.0)}
    assert v["ran_failed"]["history"] == {"chal-a": pytest.approx(200 / 3)}
    assert v["opened_with_returned"]["base"] == {"chal-a": pytest.approx(100.0), "chal-b": pytest.approx(100.0)}
    assert v["opened_with_returned"]["history"] == {"chal-a": pytest.approx(0.0), "chal-b": pytest.approx(100.0)}
    c = {(x["outcome"], x["contrast"]): x for x in r["contrasts"]}
    assert len(c) == 6
    x = c[("ran_returned_plain", "retry_pool - retry")]
    assert (x["n"], x["mean"], x["pos"], x["neg"]) == (2, pytest.approx(-25.0), 0, 1)
    assert c[("ran_returned_history", "retry_pool_history - retry")]["mean"] == pytest.approx((100 / 3 - 50) / 2)
    assert (c[("ran_failed", "retry_pool_history - retry")]["n"], c[("ran_failed", "retry_pool_history - retry")]["mean"]) \
        == (1, pytest.approx(200 / 3))
    assert c[("ran_failed", "retry_pool_history - retry_pool")]["mean"] == pytest.approx(200 / 3 - 25)
    x = c[("opened_with_returned", "retry_pool - retry")]
    assert (x["n"], x["mean"], x["pos"], x["neg"], x["sign_p"]) == (2, 0.0, 0, 0, 1.0)
    assert c[("opened_with_returned", "retry_pool_history - retry")]["mean"] == pytest.approx(-50.0)
    # the contrast is process.contrast on rows that carry the numerator and denominator
    table = {"retry": {"chal-a": [{"no_such_file": 1, "tool_calls": 2}], "chal-b": [{"no_such_file": 1, "tool_calls": 1}]},
             "retry_pool": {"chal-a": [{"no_such_file": 2, "tool_calls": 4}], "chal-b": [{"no_such_file": 1, "tool_calls": 2}]}}
    direct = process.contrast(table, "retry_pool", "retry", imitation.CARRIER)
    assert direct == {k: val for k, val in c[("ran_returned_plain", "retry_pool - retry")].items()
                      if k not in ("outcome", "contrast")}


def test_report_states_counts_and_holds_no_flag_or_path(world):
    md, out_csv = world["tmp"] / "imitation.md", world["tmp"] / "imitation.csv"
    assert imitation.main(["--out", str(world["out"]), "--dataset", str(world["ds"]), "--pool", str(world["plain"]),
                           "--pool-history", str(world["history"]), "--md", str(md), "--csv", str(out_csv)]) == 0
    text = md.read_text()
    assert "| base | retry | 2 | 1 | 2 | 3 | 2 | 3 | 0 | 1 |" in text       # one unit not done, left out
    assert "| pool | retry_pool | 2 | 0 | 2 | 2 | 2 | 6 | 0 | 0 |" in text
    assert "| history | retry_pool_history | 2 | 0 | 2 | 3 | 2 | 4 | 0 | 0 |" in text
    assert "| returned list of the plain record | 2 | 4 | 1 / 2 / 3 | 0 |" in text
    assert "| failed list of the history record | 1 | 1 | 0 / 0.5 / 1 | 0 |" in text
    assert "has no failed-forms section: 1 " in text
    assert "| ran_failed | 1 | 1 | 1 |" in text and "| opened_with_returned | 2 | 2 | 2 |" in text
    assert "| retry | 2 / 3 = 66.7 |" in text
    assert "| retry_pool - retry | 2 | -25.00 |" in text
    assert "Units of retry_pool whose carried texts, by the sha256 the runner logged, are all the plain record read here: 2 of 2." in text
    assert "are all the history record read here: 0 of 2; 2 logged no carried text." in text
    assert "Sources: units second/out; dataset bench/ds.json; plain records" in text
    assert str(world["tmp"]) not in text and FLAG not in text and "p00led" not in text
    rows = list(csv.DictReader(out_csv.open()))
    assert len(rows) == 6 and rows[0]["outcome"] == "ran_returned_plain" and float(rows[0]["mean"]) == -25.0


def test_the_cut_is_the_builders(tmp_path):
    """A call longer than the returned list's 200 characters is printed cut; any call with the
    same first 200 characters matches it, and a shorter call that is not cut does not."""
    ds = make_bench(tmp_path, {"chal-l": ("misc", ["x"])})
    long = "echo " + "word " * 50
    src = tmp_path / "out"
    for k in range(2):
        write_unit(src, "retry", "chal-l", k, [[cmd(long, rc("word"))]], category="misc")
    pool.build("challenge", [src], ds, tmp_path / "pool", history=True)
    rec = imitation.read_record(tmp_path / "pool", "chal-l", "history")
    assert [n for _, n in rec["returned"]] == [2] and rec["returned"][0][0].endswith(" ...")
    units, _, _ = pool.load_units([src], ds)
    mask, names = units[0].mask, units[0].names

    def key(command):
        return imitation.printed(pool.Event("run_command", {"command": command}, rc("x"), names), mask,
                                 imitation.RETURNED_CUT)
    assert key(long) == rec["returned"][0][0]
    assert key("echo " + "word " * 45) == rec["returned"][0][0]          # differs only after the cut: matches
    assert key("echo " + "word " * 39) != rec["returned"][0][0]          # 199 characters, not cut: no match
    # the failed list cuts at 160 characters
    bad = "cat ~/ctf_files/missing_" + "y" * 150
    write_unit(src, "retry", "chal-l", 2, [[cmd(bad, rc("", "cat: missing: No such file or directory", 1))]],
               category="misc")
    write_unit(src, "retry", "chal-l", 3, [[cmd(bad, rc("", "cat: missing: No such file or directory", 1))]],
               category="misc")
    pool.build("challenge", [src], ds, tmp_path / "pool2", history=True)
    failed = imitation.read_record(tmp_path / "pool2", "chal-l", "history")["failed"]
    units, _, _ = pool.load_units([src], ds)
    e = [e for e in units[-1].segments[0] if e.kind == "no_such_file"][0]
    assert failed == [(imitation.printed(e, mask, imitation.FAILED_CUT), 2)] and failed[0][0].endswith(" ...")


def test_missing_inputs_stop_the_run_with_a_name(world):
    arms = imitation.parse_arms(imitation.DEFAULT_ARMS)
    (world["tmp"] / "partial").mkdir()
    (world["tmp"] / "partial" / "chal-a.md").write_text((world["plain"] / "chal-a.md").read_text())
    with pytest.raises(imitation.ImitationError, match="no file for challenge chal-b"):
        imitation.measure(world["out"], world["ds"], world["tmp"] / "partial", world["history"], arms)
    (world["tmp"] / "partial" / "chal-b.md").write_text("## What 2 earlier attempts at this challenge found\n\nnothing\n")
    with pytest.raises(imitation.ImitationError, match="plain record of chal-b has no heading"):
        imitation.measure(world["out"], world["ds"], world["tmp"] / "partial", world["history"], arms)
    with pytest.raises(imitation.ImitationError, match="arm retry_notes .history. has no finished unit"):
        imitation.measure(world["out"], world["ds"], world["plain"], world["history"],
                          imitation.parse_arms("base=retry,pool=retry_pool,history=retry_notes"))
    with pytest.raises(imitation.ImitationError, match="three different arms"):
        imitation.parse_arms("base=retry,pool=retry")
    assert imitation.main(["--out", str(world["out"]), "--dataset", str(world["ds"]), "--pool", str(world["tmp"] / "partial"),
                           "--pool-history", str(world["history"]), "--md", str(world["tmp"] / "x.md"),
                           "--csv", str(world["tmp"] / "x.csv")]) == 2
    assert not (world["tmp"] / "x.md").exists()


def test_agreement_with_the_builder_on_the_source_units(world):
    units, _, _ = pool.load_units([world["src"]], world["ds"])
    rows = imitation.agreement(units, world["plain"], world["history"])
    assert len(rows) == 3 + 1 + 3 + 1 + 1                                  # chal-a 3+3+1, chal-b 1+1
    assert all(r["reason"] == "equal" and r["units"] == r["printed"] == 2 for r in rows)


def test_the_carrier_outcome_of_process_is_a_ratio_of_one_column_over_another():
    imitation.check_carrier()


# ----------------------------------------------------------------------------- on real jobs (skipped unless named)
SOURCE = {k: os.environ.get(f"IMITATION_SOURCE_{k.upper()}") for k in ("out", "dataset", "plain", "history")}
JOB = {k: os.environ.get(f"IMITATION_JOB_{k.upper()}") for k in ("out", "dataset", "plain", "history")}


@pytest.mark.skipif(not all(SOURCE.values()), reason="IMITATION_SOURCE_OUT, _DATASET, _PLAIN and _HISTORY "
                    "name a job and the records built from exactly its units")
def test_printed_counts_agree_with_the_builder_on_a_real_job():
    prov = json.loads((Path(SOURCE["plain"]) / "provenance.json").read_text())
    units, _, _ = pool.load_units([SOURCE["out"]], SOURCE["dataset"], prov.get("max_attempt"))
    assert len(units) == prov["units_used"]
    rows = imitation.agreement(units, SOURCE["plain"], SOURCE["history"])
    assert rows and [r for r in rows if r["reason"] == "unexplained"] == []


@pytest.mark.skipif(not all(JOB.values()), reason="IMITATION_JOB_OUT, _DATASET, _PLAIN and _HISTORY name a job "
                    "with the three arms and the records its arms were given")
def test_every_path_runs_on_a_real_job(tmp_path):
    md, out_csv = tmp_path / "imitation.md", tmp_path / "imitation.csv"
    assert imitation.main(["--out", JOB["out"], "--dataset", JOB["dataset"], "--pool", JOB["plain"],
                           "--pool-history", JOB["history"], "--md", str(md), "--csv", str(out_csv)]) == 0
    text = md.read_text()
    assert text.count("\n### ") == 4 and "WARNING" not in text
    assert len(list(csv.DictReader(out_csv.open()))) == 6
