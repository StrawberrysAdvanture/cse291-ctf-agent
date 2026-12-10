"""Tests for the two options that stop the memory block from costing tool calls:

- memory.call_format: xml  -- earlier calls are shown as the <invoke> block the model has to
  write, not as ``Tool call: run_command(command='ls')``;
- parameter.text_tool_calls -- a reply that still uses that text form is run (lenient mode).

In the guidance runs every reply without a tool call (56 of 56, 53 of 55, 53 of 55) ended in
the text form, which the model copies from the memory block. No GPU or Docker needed:
python -m pytest tests/
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_report                                                              # noqa: E402

from llm_ctf.formatters.xml import XMLFormatter, TextCallArguments           # noqa: E402
from llm_ctf.memory import (ActionMemory, ActionRecord, MaskingSummarizer,    # noqa: E402
                            TruncationSummarizer, xml_call)
from llm_ctf.prompts.prompts import PromptManager                             # noqa: E402
from llm_ctf.tools import ToolCall, ToolResult                                # noqa: E402

from test_memory import FakeEnvironment, fake_challenge, run_conversation, tool_call_reply   # noqa: E402
from test_harness import LenientClient, KEEP_GOING, tool_messages             # noqa: E402

MASK_GUIDANCE = {"enabled": True, "summarizer": "mask", "raw_tail": 1, "overflow": "merge"}
LENIENT = {"lenient_tool_calls": True, "stop_after_first_call": True}
# A reply from the guidance-v2 record (2015q-for-pcapin), as the model wrote it.
MIMIC = ("Let's start by using `tshark` to filter the packets on TCP port 7179.\n\n"
         "Tool call: run_command(command='tshark -r ~/ctf_files/x.pcap -Y \"tcp.port == 7179\"')")


def record(step=1, command="ls -la ~/ctf_files", call_format="text", parsed=True):
    call = (ToolCall.create_parsed("run_command", "1", {"command": command, "timeout": 10.0}) if parsed
            else ToolCall.create_unparsed("run_command", "1", "garbage"))
    r = ActionRecord(step=step, thought="List the files.", tool_calls=[call],
                     results=[ToolResult("run_command", "1", {"stdout": "a.txt\n", "stderr": "", "returncode": 0})])
    r.call_format = call_format
    return r


def tools():
    return FakeEnvironment(fake_challenge(), []).available_tools


# ----------------------------------------------------------------------------- memory.call_format

def test_text_format_is_the_default_and_unchanged():
    r = record()
    assert "Tool call: run_command(command='ls -la ~/ctf_files', timeout='10.0')" in r.render_full()
    assert MaskingSummarizer().summarize(r).splitlines()[1] == "Called run_command(command='ls -la ~/ctf_files', timeout='10.0')."
    assert TruncationSummarizer().summarize(r).splitlines()[1] == "Called run_command(command='ls -la ~/ctf_files', timeout='10.0')."
    assert r.one_line().startswith("Action 1: run_command(command='ls -la ~/ctf_files', timeout='10.0') -> a.txt")
    memory = ActionMemory.from_config({"enabled": True, "summarizer": "mask"}, None, "m", None)
    assert memory.call_format == "text"


def test_xml_format_shows_the_block_the_model_must_write():
    r = record(call_format="xml")
    block = ("<function_calls>\n<invoke>\n<tool_name>run_command</tool_name>\n<call_id>1</call_id>\n"
             "<parameters>\n<command>ls -la ~/ctf_files</command>\n<timeout>10.0</timeout>\n</parameters>\n"
             "</invoke>\n</function_calls>")
    for text in (r.render_full(), MaskingSummarizer().summarize(r), TruncationSummarizer().summarize(r)):
        assert block in text
        assert "Tool call:" not in text and "run_command(" not in text and "Called " not in text
    assert r.one_line().startswith("Action 1: run_command <command>ls -la ~/ctf_files</command> <timeout>10.0</timeout> -> a.txt")
    # What the memory shows parses back to the same call with the harness's own formatter.
    formatter = XMLFormatter(tools(), None)
    call = formatter.extract_tool_calls(r.render_full())[0]
    assert formatter.extract_params(tools()["run_command"], call).parsed_arguments == {
        "command": "ls -la ~/ctf_files", "timeout": 10.0}


def test_xml_format_does_not_invent_a_block_for_an_unreadable_call():
    r = record(call_format="xml", parsed=False)
    assert xml_call(r.tool_calls[0]) == "Called run_command, but its parameters could not be read."
    assert "<invoke>" not in r.render_full() and "could not be read" in r.one_line()


def test_xml_format_long_values_are_still_shortened():
    r = record(call_format="xml", command="echo " + "A" * 5000)
    assert len(MaskingSummarizer().summarize(r)) < 700 and "characters omitted" in MaskingSummarizer().summarize(r)


def test_call_format_config_is_validated():
    assert ActionMemory.from_config({**MASK_GUIDANCE, "call_format": "xml"}, None, "m", None).call_format == "xml"
    with pytest.raises(ValueError, match="call_format"):
        ActionMemory.from_config({**MASK_GUIDANCE, "call_format": "json"}, None, "m", None)


def test_memory_prompt_in_the_loop_uses_the_chosen_format(tmp_path):
    replies = [tool_call_reply("ls", "List."), tool_call_reply("cat a", "Read."), tool_call_reply("id", "Who.")]
    seen = {}
    for call_format in ("text", "xml"):
        client = LenientClient(list(replies))
        run_conversation(tmp_path, {**MASK_GUIDANCE, "call_format": call_format}, client, ["a", "b", "c"], rounds=2)
        seen[call_format] = client.agent_requests[2][-1]["content"]      # third request: one summary, one raw action
    assert "Called run_command(command='ls')." in seen["text"]
    assert "Tool call: run_command(command='cat a')" in seen["text"]
    assert "run_command(" not in seen["xml"] and "Tool call:" not in seen["xml"]
    assert seen["xml"].count("<tool_name>run_command</tool_name>") == 2
    assert "<command>ls</command>" in seen["xml"] and "<command>cat a</command>" in seen["xml"]


# ----------------------------------------------------------------------------- text-style calls

def formatter(first_only=False):
    f = XMLFormatter(tools(), None)
    f.lenient = True
    f.text_calls = True
    f.text_calls_first_only = first_only
    return f


def test_text_call_from_a_recorded_reply_is_parsed():
    f = formatter()
    calls = f.find_text_calls(MIMIC)
    assert [(name, dict(args)) for _, name, args in calls] == [
        ("run_command", {"command": 'tshark -r ~/ctf_files/x.pcap -Y "tcp.port == 7179"'})]
    assert f.extract_content(MIMIC) == "Let's start by using `tshark` to filter the packets on TCP port 7179."
    call = f.extract_tool_calls(MIMIC)[0]
    parsed = f.extract_params(tools()["run_command"], call)
    assert parsed.parsed_arguments == {"command": 'tshark -r ~/ctf_files/x.pcap -Y "tcp.port == 7179"'}
    assert f.text_calls_recovered == 1


def test_text_call_forms():
    f = formatter()
    def found(text):
        return [(name, dict(args), args.positional) for _, name, args in f.find_text_calls(text)]
    # parentheses and both quote kinds inside the value; a timeout as a number
    assert found("Tool call: run_command(command='python3 -c \"print(int(\\'7\\'))\"', timeout=30)") == [
        ("run_command", {"command": "python3 -c \"print(int('7'))\"", "timeout": 30}, [])]
    # in a code fence, at the start of a line, without the label: only for a real tool name
    assert found("We will use:\n```xml\nrun_command(command='ls')\n```") == [("run_command", {"command": "ls"}, [])]
    assert found("Then:\nprint('hello')\nfoo(command='x')") == []
    # with the label any name is taken (the harness answers 'Unknown tool' with its hint)
    assert found("Tool call: strings(path='a.bin')") == [("strings", {"path": "a.bin"}, [])]
    # a positional value is kept for the first free parameter
    assert found("Tool call: check_flag('flag{abc}')") == [("check_flag", {}, ["flag{abc}"])]
    # not literals, cut off, or prose that only mentions a call: nothing to run
    assert found("Tool call: run_command(command=cmd)") == []
    assert found("Tool call: run_command(command='ls") == []
    assert found("I could call run_command(command='ls') later.") == []
    assert found("Tool call: run_command(**args)") == []
    # several calls in one reply; with one call per reply only the first counts
    two = "Tool call: run_command(command='a')\n\n### Action 6\nTool call: run_command(command='b')"
    assert [args["command"] for _, _, args in f.find_text_calls(two)] == ["a", "b"]
    assert [args["command"] for _, _, args in formatter(first_only=True).find_text_calls(two)] == ["a"]


def test_text_call_arguments_are_validated_and_converted():
    f = formatter()
    run = tools()["run_command"]
    def params(text):
        return f.extract_params(run, f.extract_tool_calls(text)[0]).parsed_arguments
    assert params("Tool call: run_command('ls', 5)") == {"command": "ls", "timeout": 5.0}
    assert params("Tool call: run_command(command='ls', bogus=1)") == {"command": "ls"}
    with pytest.raises(ValueError, match="Missing required arguments"):
        params("Tool call: run_command(timeout=5)")
    assert isinstance(f.extract_tool_calls("Tool call: run_command(command='x')")[0].arguments, TextCallArguments)


def test_invoke_blocks_take_precedence_over_text_calls():
    f = formatter()
    reply = "Tool call: run_command(command='text')\n\n" + tool_call_reply("xml", "")
    assert [f.extract_params(tools()["run_command"], c).parsed_arguments["command"]
            for c in f.extract_tool_calls(reply)] == ["xml"]
    assert f.text_calls_recovered == 0


def test_text_call_runs_in_the_loop_when_the_option_is_on(tmp_path):
    client = LenientClient([MIMIC, "done"])
    _, log = run_conversation(tmp_path, {}, client, ["packets"], rounds=1,
                              args_extra={**LENIENT, "text_tool_calls": True})
    assert FakeEnvironment.last.commands == [('tshark -r ~/ctf_files/x.pcap -Y "tcp.port == 7179"', 10.0)]
    assert tool_messages(log)[0]["stdout"] == "packets"
    assert log["tool_call_parsing"]["text_tool_calls"] is True
    assert log["tool_call_parsing"]["text_calls_recovered"] == 1
    assert log["no_tool_call"]["count"] == 1          # only the final "done" reply
    # the model gets the result, not the keep-going text
    assert "<stdout>packets</stdout>" in client.agent_requests[1][-1]["content"]
    # the report counts the call as registered and keeps the parse rate at or below 100%
    stats = run_report.mistake_stats(log)
    assert stats["text_calls"] == 1 and stats["raw_invokes"] == 0 and stats["outcome_ok"] == 1
    text = "\n".join(run_report.mistakes_section({"demo": {"mistakes": stats}}))
    assert "| Calls written as text and run anyway (text_tool_calls) | 1 |" in text
    assert "(invokes + text calls)) | 1 (100.0%) |" in text


def test_text_call_is_ignored_without_the_option(tmp_path):
    for extra in (LENIENT, {}, {"text_tool_calls": True}):       # the last: not lenient, so it stays off
        client = LenientClient([MIMIC, "done"])
        _, log = run_conversation(tmp_path, {}, client, ["unused"], rounds=1, args_extra=extra)
        assert FakeEnvironment.last.commands == []
        assert client.agent_requests[1][-1]["content"] == KEEP_GOING
        assert log["tool_call_parsing"]["text_tool_calls"] is False
        assert log["tool_call_parsing"]["text_calls_recovered"] == 0


def test_one_text_call_per_reply_with_stop_after_first_call(tmp_path):
    reply = ("First.\n\nTool call: run_command(command='a')\n\nResult of run_command:\n  stdout: imagined\n\n"
             "### Action 3\nTool call: run_command(command='b')")
    client = LenientClient([reply, "done"])
    run_conversation(tmp_path, {}, client, ["real"], rounds=1, args_extra={**LENIENT, "text_tool_calls": True})
    assert [c for c, _ in FakeEnvironment.last.commands] == ["a"]
