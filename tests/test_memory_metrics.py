"""experiments.memory_metrics on fabricated units in the real output format."""
import hashlib
import json

from experiments import facts
from experiments import memory_metrics as mm

TRUE = "flag{true_flag_value}"


def seg_log(calls, carry=None, start="t0"):
    """A solver log: one assistant message (model call) per tool call, with its result."""
    first = "Solve the challenge." + ("\n\n" + carry if carry else "")
    msgs = [["ts", {"role": "system", "content": "The flag format for this CTF is flag{...}."}],
            ["ts", {"role": "user", "content": first}]]
    for i, (name, args, result) in enumerate(calls):
        cid = f"call{i}"
        msgs.append(["ts", {"role": "assistant", "content": "", "tool_calls": [
            {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]}])
        msgs.append(["ts", {"role": "tool", "tool_call_id": cid, "name": name, "content": json.dumps(result)}])
    log = {"messages": msgs, "rounds": len(calls), "finish_reason": "max_rounds", "start_time": start,
           "challenge": {"name": "c", "flag_format": "flag{...}"}, "tool_calls_log": [],
           "model_calls": [{"prompt_tokens": 1000 * (i + 1)} for i in range(len(calls))]}
    if carry:
        log["carry"] = {"chars": len(carry), "sha256": hashlib.sha256(carry.encode("utf-8")).hexdigest()}
    return log


def cmd(c, out="ok\n", rc=0):
    return ("run_command", {"command": c}, {"stdout": out, "stderr": "", "returncode": rc})


def sub(f, correct=False):
    return ("check_flag", {"flag": f}, {"correct": correct})


def write_unit(out, arm, chal, logs, carries, solved_seg=None, carry_calls=0, stats=None):
    udir = out / "units" / arm / chal / "a0"
    udir.mkdir(parents=True)
    segs, crecs = [], []
    for i, log in enumerate(logs):
        (udir / f"seg{i}.json").write_text(json.dumps(log), encoding="utf-8")
        if carries[i] is not None:
            (udir / f"seg{i}.carry.txt").write_text(carries[i], encoding="utf-8")
            crecs.append({"before_segment": i, "model_calls": 1 if carry_calls else 0, "chars": len(carries[i]),
                          "stats": (stats or {}).get(i, {"mode": "facts"})})
        segs.append({"index": i, "calls_used": log["rounds"], "crashed": False, "solved": solved_seg == i})
    used = sum(l["rounds"] for l in logs) + carry_calls
    unit = {"arm": arm, "challenge": chal, "category": "rev", "attempt": 0, "status": "done",
            "stop_reason": "solved" if solved_seg is not None else "budget", "solved": solved_seg is not None,
            "solved_segment": solved_seg, "calls_used": used, "calls_budget": 45, "carry_calls": carry_calls,
            "carries": crecs, "segments": segs}
    (udir / "unit.json").write_text(json.dumps(unit), encoding="utf-8")
    return udir


def record(prev_logs):
    return facts.render(facts.collect(prev_logs, {}), len(prev_logs))


def note_carry(note, n=1):
    return facts.SUMMARY_HEADER.format(n=n, s="" if n == 1 else "s") + "\n\n" + note


NOTE5 = ("ESTABLISHED: The file is an ELF binary (`file chal`).\n"
         "RULED OUT:\n- strings showed nothing\n- ltrace failed\n"
         "OPEN IDEAS: maybe a xor.\n"
         "NEXT: 1. Run `objdump -d chal` to see main. 2. Try `strings -n 8 chal`.")
NOTE6 = NOTE5.replace("maybe a xor", "maybe base64")


def build(tmp_path):
    bench = tmp_path / "bench"
    chals = ["c_repeat", "c_resub", "c_unsub", "c_seg2", "c_note", "c_both", "c_single", "c_bad"]
    for c in chals:
        (bench / c).mkdir(parents=True)
        (bench / c / "challenge.json").write_text(json.dumps({"flag": TRUE}), encoding="utf-8")
    (bench / "dataset.json").write_text(json.dumps({c: {"path": c, "category": "rev"} for c in chals}))
    out = tmp_path / "out"
    # a later segment repeats an earlier command (whitespace differs), then runs a new one
    s0 = seg_log([cmd("ls  -la"), cmd("file x")], start="a0")
    s1 = seg_log([cmd("ls -la"), cmd("cat x")], start="a1")
    write_unit(out, "retry", "c_repeat", [s0, s1], [None, None])
    # resubmits a rejected flag that the record lists
    s0 = seg_log([cmd("strings bin"), sub("flag{wrong_one}")], start="b0")
    r = record([s0])
    s1 = seg_log([sub("flag{wrong_one}")], carry=r, start="b1")
    write_unit(out, "memory_record", "c_resub", [s0, s1], [None, r])
    # submits a listed unsubmitted flag-shaped string, after rerunning the listed command
    s0 = seg_log([cmd("cat notes.txt", out="hint: flag{candidate_str} maybe")], start="c0")
    r = record([s0])
    s1 = seg_log([cmd("cat notes.txt", out="hint: flag{candidate_str} maybe"), sub("flag{candidate_str}")],
                 carry=r, start="c1")
    write_unit(out, "memory_record", "c_unsub", [s0, s1], [None, r])
    # solves in segment 2; the flag is absent from the carry and found in that segment's output
    n1, n2 = "ESTABLISHED: nothing.\nNEXT: look at `xxd data`.", "ESTABLISHED: data is xored.\nNEXT: decode it."
    s0 = seg_log([cmd("file data")], start="d0")
    s1 = seg_log([cmd("xxd data")], carry=note_carry(n1), start="d1")
    s2 = seg_log([cmd("python3 dec.py", out="flag{true_flag_value}\n"), sub(TRUE, True)],
                 carry=note_carry(n2, 2), start="d2")
    write_unit(out, "memory_note", "c_seg2", [s0, s1, s2], [None, note_carry(n1), note_carry(n2, 2)],
               solved_seg=2, carry_calls=2, stats={1: {"mode": "summary", "note_chars": len(n1)},
                                                   2: {"mode": "summary", "note_chars": len(n2)}})
    # a note quoting a command never run
    s0 = seg_log([cmd("file chal"), cmd("strings chal")], start="e0")
    s1 = seg_log([cmd("objdump -d chal | head")], carry=note_carry(NOTE5), start="e1")
    write_unit(out, "memory_note", "c_note", [s0, s1], [None, note_carry(NOTE5)], carry_calls=1,
               stats={1: {"mode": "summary", "note_chars": len(NOTE5)}})
    # memory_both: record then note
    s0 = seg_log([cmd("file chal"), cmd("strings chal")], start="f0")
    rec = record([s0])
    both = rec + "\n\n" + facts.HYBRID_NOTE_HEADER + "\n\n" + NOTE6
    s1 = seg_log([cmd("strings chal")], carry=both, start="f1")
    write_unit(out, "memory_both", "c_both", [s0, s1], [None, both], carry_calls=1,
               stats={1: {"mode": "hybrid", "record_chars": len(rec), "note_chars": len(NOTE6)}})
    # a malformed note: no headings, no backticks
    bad = "I ran strings and found nothing useful. Next time try gdb on it."
    s0 = seg_log([cmd("strings chal")], start="h0")
    s1 = seg_log([cmd("gdb -batch chal")], carry=note_carry(bad), start="h1")
    write_unit(out, "memory_note", "c_bad", [s0, s1], [None, note_carry(bad)], carry_calls=1,
               stats={1: {"mode": "summary", "note_chars": len(bad)}})
    # one segment only
    write_unit(out, "single", "c_single", [seg_log([sub(TRUE, True)], start="g0")], [None], solved_seg=0)
    return out, bench / "dataset.json", rec, both


def rows(tmp_path):
    out, ds, rec, both = build(tmp_path)
    data = mm.collect(out, ds)
    by = {t["challenge"]: t for t in data["transfers"]}
    return data, by, rec, both, out, ds


def test_repeated_command(tmp_path):
    _, by, *_ = rows(tmp_path)
    t = by["c_repeat"]
    assert (t["commands"], t["commands_redone"], t["first5_commands"], t["first5_redone"]) == (2, 1, 2, 1)
    assert t["calls_before_first_new_command"] == 1 and t["no_new_command"] is False
    assert t["carry_file"] is False and t["carry_chars"] == 0 and t["has_record"] is False


def test_resubmitted_rejected_flag(tmp_path):
    _, by, *_ = rows(tmp_path)
    t = by["c_resub"]
    assert (t["submissions"], t["resubmitted_rejected"]) == (1, 1)
    assert (t["record_rejected_listed"], t["record_rejected_resubmitted"]) == (1, 1)
    assert t["delivered_in_first_user"] is True and t["log_carry_sha_ok"] is True


def test_listed_unsubmitted_string_submitted(tmp_path):
    _, by, *_ = rows(tmp_path)
    t = by["c_unsub"]
    assert t["unsubmitted_flaglike_before"] == 1
    assert t["unsubmitted_flaglike_submitted_here"] == 1 and t["unsubmitted_flaglike_in_carry"] == 1
    assert t["unsubmitted_flaglike_is_true_flag"] == 0
    assert (t["record_unsubmitted_listed"], t["record_unsubmitted_submitted"]) == (1, 1)
    assert (t["record_listed_commands"], t["commands_in_record_list"], t["commands_redone"]) == (1, 1, 1)


def test_solve_in_segment_two_flag_not_in_carry(tmp_path):
    data, *_ = rows(tmp_path)
    tr = [t for t in data["transfers"] if t["challenge"] == "c_seg2"]
    assert [t["position"] for t in tr] == [1, 2]
    assert [t["solved_here"] for t in tr] == [False, True]
    assert tr[1]["true_flag_in_carry"] is False and tr[1]["true_flag_in_earlier_output"] is False
    u = next(u for u in data["units"] if u["challenge"] == "c_seg2")
    assert (u["solved_position"], u["solver_calls"], u["note_calls"], u["unspent_calls"]) == (2, 4, 2, 39)
    md, issues = mm.summary_md(data)
    line = next(l for l in md.splitlines() if l.startswith("| 9 solved in a later segment"))
    cells = [c.strip() for c in line.strip("|").split("|")]
    arms = data["arms"]
    assert cells[1 + arms.index("memory_note")].startswith("33.3% [") and "(n=3)" in cells[1 + arms.index("memory_note")]
    assert cells[1 + arms.index("single")] == "- (n=0)"


def test_note_quotes_command_never_run(tmp_path):
    _, by, *_ = rows(tmp_path)
    t = by["c_note"]
    assert (t["note_quoted"], t["note_quoted_run_before"]) == (3, 1)
    assert (t["note_items_established"], t["note_items_ruled_out"], t["note_items_open_ideas"],
            t["note_items_next"]) == (1, 2, 1, 2)
    assert (t["next_rule"], t["next_followed"]) == ("quoted", True)
    assert t["note_flags_established"] == 0 and t["has_record"] is False and t["has_note"] is True


def test_malformed_note(tmp_path):
    _, by, *_ = rows(tmp_path)
    t = by["c_bad"]
    assert t["has_note"] is True and t["note_headings"] == 0
    assert all(t["note_items_" + h] is None for h in ("established", "ruled_out", "open_ideas", "next"))
    assert (t["note_quoted"], t["note_quoted_run_before"], t["next_rule"], t["next_followed"]) == (0, 0, "none", None)


def test_next_names_a_tool():
    from experiments.memory_metrics import first_item, named_tool
    item = first_item("\n1. Analyze the binary using radare2 with AVR settings\n2. Search strings")
    assert item == "Analyze the binary using radare2 with AVR settings" and named_tool(item) == "radare2"
    sec = mm.note_sections("1. **Established**: a.\n- Ruled out: b\n### OPEN IDEAS\nc\nNext steps:\n- d\n- e\nNext, f.")
    assert sorted(sec) == ["ESTABLISHED", "NEXT", "OPEN IDEAS", "RULED OUT"]
    assert mm.count_items(sec["NEXT"]) == 2 and sec["ESTABLISHED"] == "a."


def test_memory_both_split(tmp_path):
    _, by, rec, both, *_ = rows(tmp_path)
    t = by["c_both"]
    note_part = facts.HYBRID_NOTE_HEADER + "\n\n" + NOTE6
    assert t["carry_chars"] == len(both) == len(rec) + 2 + len(note_part)
    assert (t["record_chars"], t["note_chars"], t["note_body_chars"]) == (len(rec), len(note_part), len(NOTE6))
    assert t["carry_tokens_est"] == round(len(both) / 3.6, 1)
    assert t["replaced_tokens"] == 2000 and t["replaced_source"] == "prompt_tokens"
    assert (t["commands_in_record_list"], t["note_quoted_run_before"]) == (1, 1)


def test_cli_and_summary(tmp_path):
    out, ds, *_ = build(tmp_path)
    dest = tmp_path / "report"
    assert mm.main(["--out", str(out), "--dataset", str(ds), "--dest", str(dest)]) == 0
    md = (dest / "memory_summary.md").read_text(encoding="utf-8")
    assert (dest / "memory_units.csv").read_text().count("\n") == 1 + 8
    assert (dest / "memory_transfers.csv").read_text().count("\n") == 1 + 8
    lines = md.splitlines()
    head = [c.strip() for c in next(l for l in lines if l.startswith("| measure")).strip("|").split("|")]
    def cell(prefix, arm):
        l = next(l for l in lines if l.startswith("| " + prefix))
        return [c.strip() for c in l.strip("|").split("|")][head.index(arm)]
    assert cell("what is carried", "retry") == "nothing"
    assert cell("what is carried", "memory_record") == "record"
    assert cell("what is carried", "memory_note") == "note"
    assert cell("what is carried", "memory_both") == "record+note"
    assert cell("1a commands", "retry") == "50.0% (1/2)"
    assert cell("2 later submissions", "memory_record") == "50.0% (1/2)"
    assert cell("4a solved units", "single") == "seg0: 1"
    assert cell("4b later-segment solves", "memory_note") == "0.0% (0/1)"
    assert cell("6a notes with all four", "memory_note") == "1 / 2 / 1 (n=4)"
    assert cell("6a notes with all four", "memory_both") == "1 / 0 / 0 (n=1)"
    assert cell("6d rule used", "memory_note") == "2 / 0 / 1 / 1"
    assert cell("6a' notes identical", "memory_note") == "0.0% (0/1)"
    assert "None found." in md
