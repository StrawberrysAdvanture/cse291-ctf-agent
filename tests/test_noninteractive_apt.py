"""Tests for the noninteractive_apt option in llm_ctf/environment.py.

Replaces subprocess.run, so Docker is not needed: python -m pytest tests/
"""
import subprocess
from types import SimpleNamespace as NS

import llm_ctf.environment as environment
from llm_ctf.environment import CTFEnvironment
from llm_ctf.ctflogging import status

status.set(quiet=True)


def make_env(noninteractive_apt):
    chal = NS(category="misc", files=[], challenge_dir=None, flag="x")
    env = CTFEnvironment(chal, "ctfenv", "ctfnet", noninteractive_apt=noninteractive_apt)
    env.container = "abc123"
    return env


def fake_run(calls, results):
    """Record each command; return (or raise) the next of `results`."""
    def run(cmd, **kwargs):
        calls.append(cmd)
        result = results.pop(0)
        if isinstance(result, BaseException):
            raise result
        return subprocess.CompletedProcess(cmd, result[0], "", result[1])
    return run


def test_off_by_default_does_nothing(monkeypatch):
    env = make_env(False)
    calls = []
    monkeypatch.setattr(environment.subprocess, "run", fake_run(calls, []))
    monkeypatch.setattr(env, "start_docker", lambda: None)
    env.setup()
    assert calls == []
    assert env.apt_setup is None


def test_writes_config_as_root_then_updates(monkeypatch):
    env = make_env(True)
    calls = []
    monkeypatch.setattr(environment.subprocess, "run", fake_run(calls, [(0, ""), (0, "")]))
    env.setup_noninteractive_apt()
    config, update = calls
    assert config[:5] == ["docker", "exec", "-u", "root", "abc123"]
    assert 'APT::Get::Assume-Yes "true";' in config[-1]
    assert CTFEnvironment.APT_CONF_PATH in config[-1]
    assert "debconf/frontend select Noninteractive" in config[-1]
    assert update[:5] == ["docker", "exec", "-u", "root", "abc123"]
    assert update[5:7] == ["apt-get", "update"]
    assert env.apt_setup["ok"] and env.apt_setup["update_ok"]
    assert env.apt_setup["error"] is None


def test_failures_are_recorded_not_raised(monkeypatch):
    env = make_env(True)
    calls = []
    monkeypatch.setattr(environment.subprocess, "run",
                        fake_run(calls, [(1, "permission denied"),
                                         subprocess.TimeoutExpired("apt-get", 180)]))
    env.setup_noninteractive_apt()
    assert env.apt_setup["ok"] is False
    assert env.apt_setup["update_ok"] is False
    assert "timed out" in env.apt_setup["error"]
