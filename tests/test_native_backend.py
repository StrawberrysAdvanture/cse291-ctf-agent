"""Tests for the native tool-calling vLLM backend. A fake client stands in for the server."""
import json
from types import SimpleNamespace as NS

from llm_ctf.backends.vllm_native_backend import VLLMNativeBackend, recover_tool_calls
from llm_ctf.ctflogging import status
from llm_ctf.tools.tools import CommandExec, CheckFlag

status.set(quiet=True)

REASONING_WITH_CALL = ("Let me look at the file first.\n\n<tool_call>\n<function=run_command>\n<parameter=command>\n"
                       "file ~/ctf_files/rock\n</parameter>\n<parameter=timeout>\n5\n</parameter>\n</function>\n</tool_call>")


def test_tool_calls_are_recovered_from_reasoning_text():
    calls, head = recover_tool_calls(REASONING_WITH_CALL)
    assert calls == [("run_command", {"command": "file ~/ctf_files/rock", "timeout": "5"})]
    assert head == "Let me look at the file first."


def test_multiline_parameter_and_cut_off_call():
    text = ("<tool_call>\n<function=createfile>\n<parameter=path>\nsolve.py\n</parameter>\n<parameter=contents>\n"
            "import sys\nprint(1)\n</parameter>\n</function>\n</tool_call>\n<tool_call>\n<function=run_command>\n"
            "<parameter=command>\npython3 solve.py\n</parameter>")           # second call lost its closing tags
    calls, _ = recover_tool_calls(text)
    assert calls[0] == ("createfile", {"path": "solve.py", "contents": "import sys\nprint(1)"})
    assert calls[1] == ("run_command", {"command": "python3 solve.py"})


def test_no_call_in_plain_reasoning():
    assert recover_tool_calls("I think the key is 42.") == ([], "I think the key is 42.")


class FakeClient:
    """Returns the queued replies and records the messages of every request."""
    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, **kwargs):
        self.requests.append(json.loads(json.dumps(kwargs["messages"])))
        message = self.replies.pop(0)
        return NS(choices=[NS(message=message, finish_reason="tool_calls" if message.tool_calls else "stop")],
                  usage=NS(prompt_tokens=100, completion_tokens=20))


def make_backend(replies, **options):
    env = NS(challenge=NS(flag="flag{x}"), container="c", sandbox=None)
    tools = {t.name: t for t in (CommandExec(env), CheckFlag(env))}
    args = NS(hints=[], native_options=options)
    backend = VLLMNativeBackend("system prompt", "", tools, None, model="m", api_endpoint="http://x/v1", args=args)
    backend.client = FakeClient(replies)
    backend.setup()
    return backend


def reply(content="", reasoning="", calls=()):
    tool_calls = [NS(id=f"id{i}", function=NS(name=name, arguments=json.dumps(arguments)))
                  for i, (name, arguments) in enumerate(calls)]
    return NS(content=content, reasoning=reasoning, reasoning_content=None, tool_calls=tool_calls or None)


def test_reasoning_is_sent_back_with_the_earlier_reply():
    backend = make_backend([reply(reasoning="think A", calls=[("run_command", {"command": "ls"})]),
                            reply(content="done")])
    content, calls, _ = backend.send("task")
    assert [c.name for c in calls] == ["run_command"]
    ok, call = backend.parse_tool_arguments(backend.tools["run_command"], calls[0])
    assert ok and call.parsed_arguments["command"] == "ls"
    backend.append([calls[0].error("boom")])
    backend.send(None)
    second = backend.client.requests[1]
    assistant = [m for m in second if m["role"] == "assistant"][0]
    assert assistant["reasoning"] == "think A" and assistant["tool_calls"][0]["function"]["name"] == "run_command"
    assert [m["role"] for m in second] == ["system", "user", "assistant", "tool"]


def test_reasoning_is_not_sent_back_when_switched_off():
    backend = make_backend([reply(reasoning="think A", calls=[("run_command", {"command": "ls"})]), reply(content="x")],
                           return_reasoning=False)
    _, calls, _ = backend.send("task")
    backend.append([calls[0].error("boom")])
    backend.send(None)
    assistant = [m for m in backend.client.requests[1] if m["role"] == "assistant"][0]
    assert "reasoning" not in assistant
    assert backend.get_timestamped_messages()[2][1]["reasoning"] == "think A"      # still in the log


def test_call_inside_unclosed_reasoning_is_run_and_counted():
    backend = make_backend([reply(reasoning=REASONING_WITH_CALL)])
    content, calls, _ = backend.send("task")
    assert [c.name for c in calls] == ["run_command"]
    ok, call = backend.parse_tool_arguments(backend.tools["run_command"], calls[0])
    assert ok and call.parsed_arguments == {"command": "file ~/ctf_files/rock", "timeout": 5.0}
    log = backend.extra_log()
    assert log["native"]["recovered_tool_calls"] == 1 and log["model_calls"][0]["recovered_tool_calls"] == 1
    assert backend.outgoing_messages[-1]["reasoning"] == "Let me look at the file first."
