"""Offline interruption tests: synthetic clients only; no Docker or model calls."""
import json
import os
import signal
import subprocess
import sys
import time
from argparse import Namespace
from unittest.mock import Mock

import pytest

from llm_ctf.backends import VLLMBackend
from llm_ctf.conversation import CTFConversation
from llm_ctf.prompts.prompts import PromptManager
from llm_ctf.tools import ToolCall
from test_memory import FakeClient, FakeEnvironment, fake_challenge, MODEL, tool_call_reply


@pytest.fixture
def conversation(tmp_path, monkeypatch):
    challenge = fake_challenge()
    environment = FakeEnvironment(challenge, ["first output", "second output"])
    client = FakeClient([tool_call_reply("echo test", "Synthetic reply.")])
    monkeypatch.setattr(VLLMBackend, "client_setup", lambda self: setattr(self, "client", client))
    pm = PromptManager()
    args = Namespace(hints=[], memory_config={}, model=MODEL, api_key="test-secret")
    backend = VLLMBackend(pm.system_message(challenge), "", environment.available_tools,
                          pm, model=MODEL, args=args)
    backend.messages = []
    return CTFConversation(environment, challenge, pm, backend, tmp_path / "log.json",
                           max_rounds=0, args=args)


def read(convo):
    return json.loads(convo.logfile.read_text())


def test_reply_saved_before_tool_execution(conversation):
    convo = conversation
    def interrupted(command, timeout):
        saved = read(convo)
        assert saved["phase"] == "tool_running"
        assert any(m["role"] == "assistant" for _, m in saved["messages"])
        assert saved["tool_events"][-1]["event"] == "tool_started"
        raise KeyboardInterrupt()
    convo.environment.available_tools["run_command"].run_cmd = interrupted
    with convo:
        convo.run()
    saved = read(convo)
    assert saved["status"] == "interrupted"
    assert saved["finish_reason"] == "user_cancel"
    assert saved["args"]["api_key"] == "<redacted>"


def test_completed_tool_saved_if_next_tool_is_interrupted(conversation):
    convo = conversation
    calls = [ToolCall.create_parsed("run_command", str(i), {"command": "echo test"})
             for i in range(2)]
    count = 0
    def interrupt_second(command, timeout):
        nonlocal count
        count += 1
        if count == 2:
            saved = read(convo)
            assert saved["tool_events"][-2]["result"]["stdout"] == "first output"
            raise KeyboardInterrupt()
        return {"stdout": "first output", "returncode": 0}
    convo.environment.available_tools["run_command"].run_cmd = interrupt_second
    with pytest.raises(KeyboardInterrupt):
        with convo:
            convo.run_tools(calls)
    saved = read(convo)
    assert saved["status"] == "interrupted"
    assert any(e.get("result", {}).get("stdout") == "first output" for e in saved["tool_events"])


def test_cleanup_failure_keeps_log_and_attempts_both_cleanups(conversation):
    convo = conversation
    def fail(*args):
        assert read(convo)["phase"] == "cleanup"
        raise RuntimeError("synthetic cleanup failure")
    convo.environment.teardown = fail
    convo.challenge.stop_challenge_container = Mock()
    with pytest.raises(RuntimeError, match="synthetic cleanup"):
        with convo:
            convo.run()
    saved = read(convo)
    assert saved["messages"]
    assert saved["status"] == "failed"
    assert saved["cleanup_errors"][0]["stage"] == "environment"
    convo.challenge.stop_challenge_container.assert_called_once()


def test_setup_failure_and_cleanup_failure_preserve_original(conversation):
    convo = conversation
    convo.environment.setup = Mock(side_effect=ValueError("synthetic setup failure"))
    convo.environment.teardown = Mock(side_effect=RuntimeError("cleanup failure"))
    with pytest.raises(ValueError, match="synthetic setup failure"):
        with convo:
            pytest.fail("must not enter")
    saved = read(convo)
    assert saved["rounds"] == 0
    assert saved["finish_reason"] == "error"
    assert saved["exception_info"]["type"] == "ValueError"
    assert saved["cleanup_errors"]


def test_failed_atomic_replace_keeps_previous_valid_snapshot(conversation, monkeypatch):
    convo = conversation
    convo.checkpoint("ready")
    old = convo.logfile.read_bytes()
    monkeypatch.setattr(os, "replace", Mock(side_effect=OSError("synthetic disk failure")))
    with pytest.raises(OSError, match="synthetic disk failure"):
        convo.checkpoint("model_request")
    assert convo.logfile.read_bytes() == old
    assert not list(convo.logfile.parent.glob("*.tmp"))


# Exercise actual process termination without a real agent, GPU, network, or containers.
CHILD = '''
import signal, sys, time
from pathlib import Path
from types import SimpleNamespace as NS
from llm_ctf.conversation import CTFConversation
signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
backend=NS(setup=lambda: None, get_timestamped_messages=lambda: [], extra_log=lambda: {})
env=NS(solved=False, setup=lambda: None, teardown=lambda *args: None)
challenge=NS(challenge_info={}, start_challenge_container=lambda: None,
             stop_challenge_container=lambda: None)
with CTFConversation(env, challenge, None, backend, Path(sys.argv[1])):
    while True: time.sleep(1)
'''


@pytest.mark.parametrize("termination", [signal.SIGTERM, signal.SIGKILL])
def test_real_process_termination_keeps_checkpoint(tmp_path, termination):
    logfile = tmp_path / "child.json"
    proc = subprocess.Popen([sys.executable, "-c", CHILD, str(logfile)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if logfile.exists() and json.loads(logfile.read_text())["phase"] == "ready":
                break
            if proc.poll() is not None:
                pytest.fail(proc.stderr.read().decode())
            time.sleep(.05)
        else:
            pytest.fail("synthetic child failed to become ready")
        proc.send_signal(termination)
        proc.wait(timeout=10)
        saved = json.loads(logfile.read_text())
        if termination == signal.SIGTERM:
            assert saved["status"] == "interrupted"
            assert saved["finish_reason"] == "killed"
        else:
            assert saved["status"] == "running"
            assert saved["phase"] == "ready"
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.communicate(timeout=10)
