"""Tests for the python_run tool (llm_ctf/tools/tools.py) and how it is registered and called.

The tool is run for real: its launcher, normally `docker exec <container>`, is replaced by
`env -C <tmp dir>`, so the same argv (bash prefix, in-container timeout, python3 -c <source>)
runs on the host without Docker. The tests at the end use a real ctfenv container and are
skipped when Docker or the image is not available:
python -m pytest tests/
"""
import json
import os
import shutil
import subprocess
import sys
import time
from argparse import Namespace
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import run_report                                                    # noqa: E402

from llm_ctf.backends import VLLMBackend                             # noqa: E402
from llm_ctf.conversation import CTFConversation                     # noqa: E402
from llm_ctf.ctflogging import status                                # noqa: E402
from llm_ctf.environment import CTFEnvironment                       # noqa: E402
from llm_ctf.formatters.xml import XMLFormatter                      # noqa: E402
from llm_ctf.guidance import Guidance                                # noqa: E402
from llm_ctf.prompts.prompts import PromptManager                    # noqa: E402
from llm_ctf.tools import TOOLSETS, OPTIONAL_TOOLS                   # noqa: E402
from llm_ctf.tools.tools import PythonRun                            # noqa: E402

from test_memory import FakeClient, fake_challenge, MODEL            # noqa: E402

status.set(quiet=True)


def local_tool(tmp_path, guidance=None):
    """A python_run tool whose launcher runs on the host, starting in tmp_path."""
    environment = NS(container="unused", guidance=guidance, container_home=Path("/home/ctfplayer"))
    tool = PythonRun(environment)
    tool.launcher = lambda interactive=False: ["env", "-C", str(tmp_path)]
    return tool


def dead(pid):
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] == "Z"
    except (FileNotFoundError, ProcessLookupError):
        return True


# ----------------------------------------------------------------------------- execution

def test_single_line(tmp_path):
    assert local_tool(tmp_path)(code="print(6 * 7)") == {
        "stdout": "42\n", "stderr": "", "returncode": 0, "timed_out": False}


def test_multiline_script(tmp_path):
    code = """
import hashlib

def digest(text):
    return hashlib.md5(text.encode()).hexdigest()

for word in ("a", "b"):
    if word == "a":
        print(word, digest(word))
    else:
        print("other", digest(word)[:4])
"""
    result = local_tool(tmp_path)(code=code)
    assert result["returncode"] == 0 and result["stderr"] == ""
    assert result["stdout"] == "a 0cc175b9c0f1b6a831c399e269772661\nother 92eb\n"


def test_nested_quotes_and_escapes_reach_python_unchanged(tmp_path):
    # Everything a shell would expand or need escaped: both quote kinds, $VAR, backticks,
    # backslashes, !, a glob, a literal newline escape and a real tab.
    code = (
        'text = \'\'\'He said "it\'s $HOME" and `whoami` \\\\ \\n !! * ~ ;\'\'\'\n'
        "print(text)\n"
        "print(\"a\\tb\", 'c\"d', \"e'f\", r'\\x41', '\\x41', f\"{1 + 1!r}\")\n"
    )
    result = local_tool(tmp_path)(code=code)
    assert result["returncode"] == 0, result["stderr"]
    assert result["stdout"] == ('He said "it\'s $HOME" and `whoami` \\ \n !! * ~ ;\n'
                                "a\tb c\"d e'f \\x41 A 2\n")


def test_syntax_error_is_reported_by_python(tmp_path):
    result = local_tool(tmp_path)(code="def broken(:\n    pass\n")
    assert result["returncode"] == 1 and result["timed_out"] is False
    assert "SyntaxError" in result["stderr"] and result["stdout"] == ""
    assert run_report.result_outcome("python_run", result) == "failed"


def test_runtime_exception_keeps_earlier_output(tmp_path):
    result = local_tool(tmp_path)(code="print('before')\nprint(1 / 0)\nprint('after')\n")
    assert result["returncode"] == 1
    assert result["stdout"] == "before\n"
    assert "ZeroDivisionError" in result["stderr"] and "line 2" in result["stderr"]


def test_success_without_stdout_is_not_a_failure(tmp_path):
    result = local_tool(tmp_path)(code="x = sum(range(10))\n")
    assert result == {"stdout": "", "stderr": "", "returncode": 0, "timed_out": False}
    assert "error" not in result
    # The report's outcome for it is "ok" (productive), not "empty" or "failed" ...
    assert run_report.result_outcome("python_run", result) == "ok"
    # ... while run_command keeps its existing classification.
    assert run_report.result_outcome("run_command", result) == "empty"


def test_explicit_exit_code_is_returned(tmp_path):
    result = local_tool(tmp_path)(code="import sys\nprint('partial')\nsys.exit(3)\n")
    assert result["returncode"] == 3 and result["stdout"] == "partial\n"


def test_files_written_by_the_code_persist(tmp_path):
    tool = local_tool(tmp_path)
    first = tool(code="with open('out.bin', 'wb') as f:\n    f.write(bytes(range(4)))\n")
    assert first["returncode"] == 0 and first["stdout"] == ""
    assert (tmp_path / "out.bin").read_bytes() == b"\x00\x01\x02\x03"
    # A later call sees the file: state on disk carries over, as with run_command.
    second = tool(code="print(open('out.bin', 'rb').read().hex())")
    assert second["stdout"] == "00010203\n"


def test_no_script_file_is_created(tmp_path, monkeypatch):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    monkeypatch.setenv("TMPDIR", str(scratch))
    tool = local_tool(tmp_path)
    argv, stdin = tool.command_line("print('x')\n", 10.0)
    assert argv[-3:] == ["python3", "-c", "print('x')\n"] and stdin is None   # the source is one argv entry
    assert tool(code="import os\nprint(sorted(os.listdir('.')))")["stdout"] == "['scratch']\n"
    assert list(scratch.iterdir()) == [] and sorted(p.name for p in tmp_path.iterdir()) == ["scratch"]


def test_timeout_stops_the_code_and_reports_it(tmp_path):
    tool = local_tool(tmp_path)
    code = ("import os, time\nopen('pid', 'w').write(str(os.getpid()))\n"
            "print('started', flush=True)\ntime.sleep(60)\nprint('never')\n")
    start = time.time()
    result = tool(code=code, timeout=1.0)
    elapsed = time.time() - start
    assert result["timed_out"] is True and result["returncode"] is None
    assert result["stdout"] == "started\n"          # output before the limit is kept
    assert elapsed < 5
    pid = int((tmp_path / "pid").read_text())
    deadline = time.time() + 5
    while not dead(pid) and time.time() < deadline:
        time.sleep(0.1)
    assert dead(pid)
    assert 0.9 <= tool.last_seconds < 5


def test_timeout_accepts_the_string_a_formatter_passes_and_defaults_to_ten(tmp_path):
    tool = local_tool(tmp_path)
    assert PythonRun.parameters["timeout"]["default"] == 10.0
    assert tool(code="import time\ntime.sleep(30)", timeout="0.5")["timed_out"] is True
    argv, _ = tool.command_line("pass\n", 10.0)
    assert argv[argv.index("timeout"):][:3] == ["timeout", "--signal=KILL", "12.000"]


def test_long_source_goes_through_stdin(tmp_path):
    tool = local_tool(tmp_path)
    code = "data = '" + "A" * (PythonRun.MAX_ARG_BYTES + 10) + "'\nprint(len(data))\n"
    argv, stdin = tool.command_line(code, 10.0)
    assert argv[-2:] == ["python3", "-"] and stdin == code.encode()
    assert tool(code=code)["stdout"] == f"{PythonRun.MAX_ARG_BYTES + 10}\n"


def test_empty_and_nul_code_are_errors_not_runs(tmp_path):
    tool = local_tool(tmp_path)
    assert tool(code="   \n") == {"error": "No code provided"}
    assert tool(code=None) == {"error": "No code provided"}
    assert "NUL" in tool(code="print('a\x00b')")["error"]


def test_source_preparation_only_removes_fence_and_common_indent():
    prepare = PythonRun.prepare_source
    assert prepare("\n    x = 1\n    if x:\n        print(x)\n") == "x = 1\nif x:\n    print(x)\n"
    assert prepare("```python\nprint('hi')\n```") == "print('hi')\n"
    # a fence inside the code (a string) is not touched
    assert prepare("s = '''\n```\n'''\nprint(s)") == "s = '''\n```\n'''\nprint(s)\n"
    assert prepare("print('a')\r\nprint('b')") == "print('a')\nprint('b')\n"


def test_start_directory_follows_the_run_command_prefix(tmp_path):
    (tmp_path / "sub").mkdir()
    guidance = NS(command_prefix=lambda: f"cd {tmp_path / 'sub'} 2>/dev/null; export DEBIAN_FRONTEND=noninteractive; ")
    plain = local_tool(tmp_path)(code="import os\nprint(os.getcwd())")["stdout"].strip()
    guarded = local_tool(tmp_path, guidance)(code="import os\nprint(os.getcwd(), os.environ['DEBIAN_FRONTEND'])")
    assert plain == str(tmp_path)
    assert guarded["stdout"].strip() == f"{tmp_path / 'sub'} noninteractive"
    # The real prefix, as run_command receives it, is used unchanged.
    argv, _ = local_tool(tmp_path, Guidance(guardrails=True)).command_line("pass\n", 1.0)
    assert argv[argv.index("bash"):][:4] == ["bash", "-c", Guidance(guardrails=True).command_prefix() + 'exec "$@"', "python_run"]


# ----------------------------------------------------------------------------- stdin

def test_stdin_single_line(tmp_path):
    result = local_tool(tmp_path)(code="name = input()\nprint('hello', name)", stdin="world")
    assert result == {"stdout": "hello world\n", "stderr": "", "returncode": 0, "timed_out": False}


def test_stdin_multiline(tmp_path):
    code = "n = int(input())\nprint(sum(int(input()) for _ in range(n)))\n"
    assert local_tool(tmp_path)(code=code, stdin="3\n10\n20\n30\n")["stdout"] == "60\n"
    # written on its own lines inside <stdin>: the line break after the tag is not an input line
    assert local_tool(tmp_path)(code=code, stdin="\n3\n10\n20\n30\n")["stdout"] == "60\n"


def test_reading_sys_stdin_gets_the_text_unchanged(tmp_path):
    text = "a 'b' \"c\" $HOME `id` \\ <I>\n\ttab & done"       # no shell sees it
    result = local_tool(tmp_path)(code="import sys\ndata = sys.stdin.read()\nprint(repr(data))", stdin=text)
    assert result["stdout"] == repr(text) + "\n"
    lines = local_tool(tmp_path)(code="import sys\nprint([l.strip() for l in sys.stdin])", stdin="x\ny\n")
    assert lines["stdout"] == "['x', 'y']\n"


def test_no_stdin_means_end_of_file_not_a_hang(tmp_path):
    tool = local_tool(tmp_path)
    start = time.time()
    assert tool(code="import sys\nprint(repr(sys.stdin.read()))")["stdout"] == "''\n"
    result = tool(code="print('before')\nx = input()\nprint('after')")
    assert time.time() - start < 5
    assert result["returncode"] == 1 and result["timed_out"] is False
    assert result["stdout"] == "before\n" and "EOFError" in result["stderr"]
    # input that runs out ends the same way
    short = tool(code="print(input())\nprint(input())", stdin="only\n")
    assert short["stdout"] == "only\n" and "EOFError" in short["stderr"]
    for empty in ("", None):
        assert tool(code="import sys\nprint(len(sys.stdin.read()))", stdin=empty)["stdout"] == "0\n"


def test_stdin_does_not_change_how_the_code_is_passed(tmp_path):
    tool = local_tool(tmp_path)
    argv, payload = tool.command_line("print(input())\n", 10.0, "hi")
    assert argv[-3:] == ["python3", "-c", "print(input())\n"] and payload == b"hi"
    assert tool.command_line("pass\n", 10.0) == tool.command_line("pass\n", 10.0, "")     # code-only calls as before
    # source too long for argv, with input: both arrive, and the input is not read as code
    code = "pad = '" + "A" * (PythonRun.MAX_ARG_BYTES + 10) + "'\nimport sys\nprint(len(pad), sys.stdin.read())\n"
    argv, payload = tool.command_line(code, 10.0, "print('not code')")
    assert code not in argv and payload == code.encode() + b"print('not code')"
    assert tool(code=code, stdin="print('not code')")["stdout"] == f"{PythonRun.MAX_ARG_BYTES + 10} print('not code')\n"


def test_stdin_with_timeout_still_stops(tmp_path):
    result = local_tool(tmp_path)(code="import time\nprint(input(), flush=True)\ntime.sleep(30)", stdin="go\n", timeout=0.5)
    assert result["timed_out"] is True and result["stdout"] == "go\n"


# ----------------------------------------------------------------------------- registration

def test_python_run_is_optional_and_leaves_existing_tool_sets_unchanged():
    assert "python_run" in OPTIONAL_TOOLS
    for name, toolset in TOOLSETS.items():
        assert "python_run" not in [t.NAME for t in toolset], name
    assert [t.NAME for t in TOOLSETS["default"]] == [
        "run_command", "check_flag", "createfile", "give_up", "decompile_function", "disassemble_function"]
    assert "python_run" not in XMLFormatter.known_tool_names()        # rerouting of `python` is unchanged
    default = CTFEnvironment(fake_challenge(), "ctfenv", "ctfnet")
    enabled = CTFEnvironment(fake_challenge(), "ctfenv", "ctfnet", optional_tools=["python_run"])
    assert "python_run" not in default.available_tools
    assert list(enabled.available_tools) == list(default.available_tools) + ["python_run"]
    assert {"run_command", "createfile"} <= set(enabled.available_tools)
    with pytest.raises(ValueError, match="Unknown optional tool"):
        CTFEnvironment(fake_challenge(), "ctfenv", "ctfnet", optional_tools=["nope"])


def test_schema_and_prompt_document_the_tool_only_when_enabled():
    assert PythonRun.required_parameters == {"code"}
    assert list(PythonRun.parameters) == ["code", "timeout", "stdin"]          # original order, stdin added last
    properties = PythonRun.schema["function"]["parameters"]
    assert list(properties["properties"]) == ["code", "timeout", "stdin"] and properties["required"] == ["code"]
    assert PythonRun.parameters["stdin"]["default"] == ""
    assert "python3 -c" in PythonRun.description and "run_command" in PythonRun.description
    config = yaml.safe_load(open("config/qwen_baseline.yaml"))
    prompts = PromptManager(config=config)
    default = CTFEnvironment(fake_challenge(), "ctfenv", "ctfnet").available_tools
    enabled = CTFEnvironment(fake_challenge(), "ctfenv", "ctfnet", optional_tools=["python_run"]).available_tools
    before = XMLFormatter(default, prompts).tool_use_prompt()
    after = XMLFormatter(enabled, prompts).tool_use_prompt()
    assert "python_run" not in before and "Example call" not in before
    assert "<tool_name>python_run</tool_name>" in after
    assert "Example call of `python_run`" in after and "instead of `python3 -c" in after
    # The example in the prompt is a valid call: parsing it gives back the example's code.
    formatter = XMLFormatter(enabled, prompts)
    example = after.split("Example call of `python_run`", 1)[1]
    call = formatter.extract_tool_calls(example)[0]
    parsed = formatter.extract_params(enabled["python_run"], call)
    assert parsed.name == "python_run"
    assert parsed.parsed_arguments["code"] == PythonRun.EXAMPLE["code"]
    # The only differences from the default prompt are the tool's description and its example.
    description = formatter.format_tool(enabled["python_run"])
    stripped = after.replace("\n" + description, "")
    head, rest = stripped.split("Example call of `python_run`", 1)
    assert head + rest.split("```\n\n", 1)[1].lstrip("\n") == before


# ----------------------------------------------------------------------------- parsing the call

def invoke(body, tool="python_run"):
    return (f"Let me compute it.\n\n<function_calls>\n<invoke>\n<tool_name>{tool}</tool_name>\n"
            f"<call_id>1</call_id>\n<parameters>\n{body}\n</parameters>\n</invoke>\n</function_calls>\n")


def parsed_code(reply, lenient=False):
    tools = CTFEnvironment(fake_challenge(), "ctfenv", "ctfnet", optional_tools=["python_run"]).available_tools
    formatter = XMLFormatter(tools, None)
    formatter.lenient = lenient
    call = formatter.extract_tool_calls(reply)[0]
    return formatter.extract_params(tools["python_run"], call).parsed_arguments


def test_code_with_angle_brackets_and_ampersands_survives_the_xml_parser(tmp_path):
    # struct formats, comparisons without spaces, shifts and HTML in strings: the markup
    # parser used for other parameters reads these as tags and drops text.
    code = ("import struct\n"
            "a, b = 1, 2\n"
            "if a<b and b>a:\n"
            "    print(struct.pack('<I', 1 << 4 & 0xff).hex(), '<b>bold</b>', a&b)\n")
    args = parsed_code(invoke(f"<code>\n{code}</code>\n<timeout>5</timeout>"))
    assert args["code"] == "\n" + code and args["timeout"] == 5.0
    assert local_tool(tmp_path)(**args)["stdout"] == "10000000 <b>bold</b> 0\n"


def test_code_parameter_variants():
    assert parsed_code(invoke("<code><![CDATA[\nprint(1<2)\n]]></code>"))["code"] == "\nprint(1<2)\n"
    # the model escaped its code for XML: decoded when no raw < or > is present
    assert parsed_code(invoke("<code>print(1 &lt; 2 &amp;&amp; True)</code>"))["code"] == "print(1 < 2 && True)"
    # ... but an entity inside code that has real angle brackets is left alone
    assert parsed_code(invoke("<code>print('&amp;', 1<2)</code>"))["code"] == "print('&amp;', 1<2)"
    # cut off by the token cap before </code>
    cut = "Run.\n\n<invoke>\n<tool_name>python_run</tool_name>\n<parameters>\n<code>\nprint('<I')\nprint(2)"
    assert parsed_code(cut, lenient=True)["code"] == "\nprint('<I')\nprint(2)"
    # schema-style parameters (lenient mode)
    schema = invoke("<parameter>\n<name>code</name>\n<type>string</type>\n<value>print('<I')</value>\n</parameter>")
    assert parsed_code(schema, lenient=True)["code"] == "print('<I')"


def test_stdin_parameter_is_read_as_written(tmp_path):
    body = "<code>\nimport sys\nprint(sys.stdin.read().split())\n</code>\n<stdin>\n1<2 a&b <I>\nlast\n</stdin>"
    args = parsed_code(invoke(body))
    assert args["stdin"] == "\n1<2 a&b <I>\nlast\n" and args["code"].startswith("\nimport sys")
    assert local_tool(tmp_path)(**args)["stdout"] == "['1<2', 'a&b', '<I>', 'last']\n"
    assert "stdin" not in parsed_code(invoke("<code>print(1)</code>"))            # code-only call: unchanged
    schema = invoke("<parameter>\n<name>code</name>\n<value>print(input())</value>\n</parameter>\n"
                    "<parameter>\n<name>stdin</name>\n<value>a<b</value>\n</parameter>")
    assert parsed_code(schema, lenient=True) == {"code": "print(input())", "stdin": "a<b"}


def text_call_args(text):
    tools = CTFEnvironment(fake_challenge(), "ctfenv", "ctfnet", optional_tools=["python_run"]).available_tools
    formatter = XMLFormatter(tools, None)
    formatter.lenient = formatter.text_calls = True
    call = formatter.extract_tool_calls(text)[0]
    return formatter.extract_params(tools["python_run"], call).parsed_arguments


def test_text_style_calls_keep_the_original_positional_order(tmp_path):
    # legacy forms: the second positional value is the timeout
    assert text_call_args("Tool call: python_run('print(123)', 5)") == {"code": "print(123)", "timeout": 5.0}
    assert text_call_args("Tool call: python_run('print(123)')") == {"code": "print(123)"}
    assert text_call_args("Tool call: python_run(code='print(123)', timeout=5)") == {"code": "print(123)", "timeout": 5.0}
    # new forms: stdin by keyword, in any position among the keywords
    assert text_call_args("Tool call: python_run('print(input())', 5, stdin='hi')") == {
        "code": "print(input())", "timeout": 5.0, "stdin": "hi"}
    assert text_call_args("Tool call: python_run(stdin='a\\nb', code='print(input())')") == {
        "code": "print(input())", "stdin": "a\nb"}
    # stdin is keyword-only: a third positional value is not taken as input
    assert text_call_args("Tool call: python_run('print(123)', 5, 'extra')") == {"code": "print(123)", "timeout": 5.0}
    assert text_call_args("Tool call: python_run('print(1)', stdin='x', timeout=2)") == {
        "code": "print(1)", "stdin": "x", "timeout": 2.0}
    # and the parsed arguments run as they read
    tool = local_tool(tmp_path)
    assert tool(**text_call_args("Tool call: python_run('print(123)', 5)"))["stdout"] == "123\n"
    assert tool(**text_call_args("Tool call: python_run('print(input())', 5, stdin='hi')"))["stdout"] == "hi\n"


def test_direct_calls_legacy_and_new(tmp_path):
    tool = local_tool(tmp_path)
    assert tool("print(123)", 5)["stdout"] == "123\n"                       # positional timeout, as before
    assert tool("import time\ntime.sleep(30)", 0.5)["timed_out"] is True
    assert tool("print(input())", 5, stdin="x")["stdout"] == "x\n"
    assert tool(code="print(input())", stdin="x", timeout=5)["stdout"] == "x\n"
    with pytest.raises(TypeError):
        tool("print(input())", 5, "x")                                      # stdin cannot be positional
    assert PythonRun.parameters["timeout"]["default"] == 10.0


def test_xml_calls_accept_the_parameters_in_any_order():
    both = {"code": "print(input())", "timeout": 5.0, "stdin": "x"}
    assert parsed_code(invoke("<code>print(input())</code>\n<timeout>5</timeout>\n<stdin>x</stdin>")) == both
    assert parsed_code(invoke("<stdin>x</stdin>\n<code>print(input())</code>\n<timeout>5</timeout>")) == both
    assert parsed_code(invoke("<code>print(1)</code>\n<timeout>5</timeout>")) == {"code": "print(1)", "timeout": 5.0}


def test_missing_code_is_a_parameter_error():
    tools = CTFEnvironment(fake_challenge(), "ctfenv", "ctfnet", optional_tools=["python_run"]).available_tools
    formatter = XMLFormatter(tools, None)
    call = formatter.extract_tool_calls(invoke("<timeout>5</timeout>"))[0]
    with pytest.raises(ValueError, match="Missing required arguments"):
        formatter.extract_params(tools["python_run"], call)


# ----------------------------------------------------------------------------- in the agent loop

class SnapshotClient(FakeClient):
    """Keeps a copy of each request as it was sent (the backend's list grows afterwards)."""

    def create(self, model, messages, **kwargs):
        return super().create(model, list(messages), **kwargs)


class PythonRunEnvironment(CTFEnvironment):
    """Real tools without Docker: python_run runs on the host, run_command is canned."""

    def __init__(self, challenge, workdir):
        super().__init__(challenge, "ctfenv", "ctfnet", optional_tools=["python_run"])
        self.available_tools["python_run"].launcher = lambda interactive=False: ["env", "-C", str(workdir)]
        self.available_tools["run_command"].run_cmd = lambda command, timeout: {
            "stdout": "file.txt\n", "stderr": "", "returncode": 0, "timed_out": False}

    def setup(self):
        pass

    def teardown(self, *exc):
        pass


def run_loop(tmp_path, replies, rounds=1, memory=None, **convo_kwargs):
    config = yaml.safe_load(open("config/qwen_baseline.yaml"))
    challenge = fake_challenge()
    workdir = tmp_path / "work"
    workdir.mkdir(exist_ok=True)
    environment = PythonRunEnvironment(challenge, workdir)
    prompts = PromptManager(config=config)
    client = SnapshotClient(replies)
    args = Namespace(hints=[], debug=False, memory_config=memory or {}, model=MODEL,
                     lenient_tool_calls=True, stop_after_first_call=True)
    VLLMBackend.client_setup = lambda self: setattr(self, "client", client)
    backend = VLLMBackend(prompts.system_message(challenge), "", environment.available_tools,
                          prompts, model=MODEL, args=args)
    backend.messages = []
    logfile = tmp_path / "log.json"
    with CTFConversation(environment, challenge, prompts, backend, logfile,
                         max_rounds=rounds, max_cost=1, args=args, **convo_kwargs) as convo:
        convo.run()
    return client, json.loads(logfile.read_text()), workdir


def tool_results(log):
    return [json.loads(m["content"]) for _, m in log["messages"] if m.get("role") == "tool"]


def test_one_invocation_is_one_tool_call_in_the_loop(tmp_path):
    code = "import struct\nopen('made.txt', 'w').write('ok')\nprint(struct.pack('<H', 0x4142))\n"
    client, log, workdir = run_loop(tmp_path, [invoke(f"<code>\n{code}</code>").replace("</invoke>\n</function_calls>\n", "")])
    results = tool_results(log)
    assert results == [{"stdout": "b'BA'\n", "stderr": "", "returncode": 0, "timed_out": False}]
    assert (workdir / "made.txt").read_text() == "ok"
    # One model reply, one call, one result: counted like any other tool call.
    events = [e for e in log["tool_events"] if e["event"] == "tool_result"]
    assert len(events) == 1 and events[0]["name"] == "python_run"
    assert isinstance(events[0]["seconds"], float) and events[0]["seconds"] >= 0      # execution time, in the log only
    assert "seconds" not in results[0]
    assert sum(1 for e in log["tool_events"] if e["event"] == "tool_started") == 1
    assert log["rounds"] >= 1
    # The model sees the result in the usual format, and the tool in the system prompt.
    assert "<stdout>b'BA'\n</stdout>" in client.agent_requests[1][-1]["content"]
    assert "<tool_name>python_run</tool_name>" in client.agent_requests[0][0]["content"]
    # The report counts it as one productive call.
    stats = run_report.mistake_stats(log)
    assert stats["outcome_ok"] == 1 and stats["new_calls"] == 1


def test_identical_python_runs_are_detected_as_repeats(tmp_path):
    reply = invoke("<code>print('same')</code>").replace("</invoke>\n</function_calls>\n", "")
    _, log, _ = run_loop(tmp_path, [reply, reply], rounds=2, repeat_detection="note")
    first, second = tool_results(log)[:2]
    assert "note" not in first
    assert second["note"] == "Same call as in round 1; the output is identical."      # timing does not break "identical"
    assert log["repeat_detection"]["repeats"][0]["tool"] == "python_run"


def test_run_command_is_not_rewritten_when_python_run_is_available(tmp_path):
    reply = ("Inline.\n\n<function_calls>\n<invoke>\n<tool_name>run_command</tool_name>\n<call_id>1</call_id>\n"
             "<parameters>\n<command>python3 -c \"print(1)\"</command>\n</parameters>\n")
    _, log, _ = run_loop(tmp_path, [reply])
    events = [e for e in log["tool_events"] if e["event"] == "tool_result"]
    assert [e["name"] for e in events] == ["run_command"] and log["rerouted_calls"] == []


# ----------------------------------------------------------------------------- real container

def docker_available():
    if not shutil.which("docker"):
        return False
    try:
        return subprocess.run(["docker", "image", "inspect", "ctfenv"], capture_output=True, timeout=20).returncode == 0
    except Exception:
        return False


needs_docker = pytest.mark.skipif(not docker_available(), reason="needs Docker and the ctfenv image")


@pytest.fixture(scope="module")
def container():
    cid = subprocess.run(["docker", "run", "-d", "--rm", "--network", "none", "ctfenv"],
                         check=True, capture_output=True, text=True).stdout.strip()
    subprocess.run(["docker", "exec", cid, "mkdir", "-p", "/home/ctfplayer/ctf_files"], check=True)
    yield cid
    subprocess.run(["docker", "kill", cid], capture_output=True)


def docker_tool(cid, guidance=None):
    return PythonRun(NS(container=cid, guidance=guidance, container_home=Path("/home/ctfplayer")))


@needs_docker
def test_in_the_container_same_interpreter_and_directory_as_run_command(container):
    from llm_ctf.tools.tools import CommandExec
    shell = CommandExec(NS(container=container, guidance=None))
    via_shell = shell.run_cmd("python3 -c 'import sys, os; print(sys.executable, os.getcwd())'", 20)["stdout"]
    result = docker_tool(container)(code="import sys, os\nprint(sys.executable, os.getcwd())\n")
    assert result["returncode"] == 0 and result["stdout"] == via_shell
    assert "/home/ctfplayer" in result["stdout"]
    guarded = docker_tool(container, Guidance(guardrails=True))(code="import os\nprint(os.getcwd())")
    assert guarded["stdout"] == "/home/ctfplayer/ctf_files\n"
    # the libraries the challenge prompts promise are importable this way too
    assert docker_tool(container)(code="import pwn, gmpy2\nprint('libs ok')", timeout=60)["stdout"] == "libs ok\n"


@needs_docker
def test_in_the_container_quotes_files_and_no_script_left(container):
    tool = docker_tool(container)
    code = ("text = '''\"double\" 'single' $HOME `id` \\\\ <I>'''\n"
            "open('/home/ctfplayer/made.txt', 'w').write(text)\nprint(text)\n")
    result = tool(code=code)
    assert result["stdout"] == "\"double\" 'single' $HOME `id` \\ <I>\n"
    listing = subprocess.run(["docker", "exec", container, "bash", "-c",
                              "cat /home/ctfplayer/made.txt; echo; ls /tmp; ls /home/ctfplayer/*.py 2>/dev/null"],
                             capture_output=True, text=True).stdout
    assert listing.startswith("\"double\" 'single' $HOME `id` \\ <I>\n")
    assert ".py" not in listing


@needs_docker
def test_in_the_container_timeout_kills_the_process_inside(container):
    tool = docker_tool(container)
    result = tool(code="import time\nprint('go', flush=True)\ntime.sleep(300)\n", timeout=1.0)
    assert result["timed_out"] is True and result["returncode"] is None
    time.sleep(PythonRun.KILL_GRACE + 1.5)
    left = subprocess.run(["docker", "exec", container, "pgrep", "-f", "time.sleep(300)"],
                          capture_output=True, text=True).stdout.strip()
    assert left == ""


@needs_docker
def test_in_the_container_stdin_reaches_the_code_and_absent_stdin_is_eof(container):
    tool = docker_tool(container, Guidance(guardrails=True))
    assert tool(code="import sys\nprint(sys.stdin.read().upper())", stdin="it's $HOME\nline 2\n")["stdout"] == "IT'S $HOME\nLINE 2\n\n"
    assert "EOFError" in tool(code="input()")["stderr"]


def test_missing_file_hint_gives_python_a_path_without_tilde():
    challenge = fake_challenge()
    missing = {"stdout": "", "stderr": "FileNotFoundError: [Errno 2] No such file or directory: '~/ctf_files/a'",
               "returncode": 1, "timed_out": False}
    for_python = Guidance(error_hints=True).hint_for("python_run", {"code": "open('~/ctf_files/a')"}, missing, challenge)
    for_shell = Guidance(error_hints=True).hint_for("run_command", {"command": "cat a"}, missing, challenge)
    assert "/home/ctfplayer/ctf_files/<file>" in for_python and "~" not in for_python
    assert "Use paths such as ~/ctf_files/<file>." in for_shell          # run_command's hint is unchanged
