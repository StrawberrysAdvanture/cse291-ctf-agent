"""Offline tests for the Phase 2 working memory (pure Python, no GPU / serving deps).

Run:  python tests/test_phase2_memory.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llm_ctf.memory import (
    MemoryManager, ActionLedger, FactsBlock, extract_facts, normalize_call,
)


def test_normalize_whitespace_insensitive():
    a = normalize_call("run_command", {"command": "ls   -la\n~/ctf_files"})
    b = normalize_call("run_command", {"command": "ls -la ~/ctf_files"})
    assert a == b, (a, b)
    assert normalize_call("run_command", {"command": "ls"}) != \
           normalize_call("run_command", {"command": "cat x"})


def test_extract_facts_targets_durable_values():
    text = ("Found flag abc{s0me_fl4g} at 0xdeadbeef, md5 = d41d8cd98f00b204e9800998ecf8427e, "
            "password: hunter2, file /home/ctf/secret.bin")
    facts = extract_facts(text)
    joined = " | ".join(facts)
    assert any("abc{s0me_fl4g}" in f for f in facts), joined
    assert any("0xdeadbeef" in f for f in facts), joined
    assert any("d41d8cd98f00b204e9800998ecf8427e" in f for f in facts), joined
    assert any("hunter2" in f for f in facts), joined
    assert any("/home/ctf/secret.bin" in f for f in facts), joined


def test_facts_block_dedup_and_cap():
    fb = FactsBlock(max_facts=2)
    fb.observe("0xaaaa 0xbbbb 0xcccc")
    fb.observe("0xaaaa")  # duplicate, ignored
    assert len(fb.facts) == 2, fb.facts
    assert "0xaaaa" in fb.render() and "do not re-derive" in fb.render()


def test_dedup_suppresses_exact_repeat():
    mm = MemoryManager({})
    name, args = "run_command", {"command": "ls -la"}
    assert mm.lookup_repeat(name, args) is None          # first time: not seen
    mm.observe(name, args, {"stdout": "file1\nfile2"})    # executed, recorded
    cached = mm.lookup_repeat(name, args)                 # repeat: served from cache
    assert cached is not None
    assert cached["stdout"] == "file1\nfile2"
    assert "_memory_note" in cached and "cached" in cached["_memory_note"]


def test_dedup_can_be_disabled():
    mm = MemoryManager({"dedup": False})
    mm.observe("run_command", {"command": "ls"}, {"stdout": "x"})
    assert mm.lookup_repeat("run_command", {"command": "ls"}) is None


def test_compact_pins_facts_and_condenses_old_output():
    mm = MemoryManager({"keep_last": 2, "summary_chars": 120})
    # harvest a durable fact from an observed result
    mm.observe("run_command", {"command": "strings bin"}, {"stdout": "key: s3cr3t_k3y_value"})
    big = "A" * 2000
    messages = [
        {"role": "system", "content": "system prompt"},
        {"role": "user", "content": "TASK: solve the challenge"},
        {"role": "assistant", "content": "I'll dump strings."},
        {"role": "user", "content": "## Tool Responses:\n" + big},   # old tool output
        {"role": "assistant", "content": "Now I'll try the key."},
        {"role": "user", "content": "## Tool Responses:\nnope"},      # recent (kept verbatim)
    ]
    out = mm.compact(messages)

    # head (system + first task user) preserved verbatim
    assert out[0]["content"] == "system prompt"
    assert out[1]["content"] == "TASK: solve the challenge"
    # a pinned facts/history block was inserted
    blob = "\n".join(m["content"] for m in out if isinstance(m, dict))
    assert "s3cr3t_k3y_value" in blob, "fact not pinned"
    assert "Actions already taken" in blob, "action history not pinned"
    # the 2000-char old output was condensed
    assert big not in blob, "old tool output was not condensed"
    assert max(len(m["content"]) for m in out if "A" * 50 in m["content"]) <= 121 \
        if any("A" * 50 in m["content"] for m in out) else True
    # the most recent tool output is kept verbatim
    assert any(m["content"].endswith("nope") for m in out), "recent turn not kept verbatim"


def test_disabled_memory_is_passthrough():
    mm = MemoryManager({"enabled": False})
    msgs = [{"role": "user", "content": "x"}]
    assert mm.compact(msgs) is msgs
    assert mm.lookup_repeat("run_command", {"command": "ls"}) is None


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {t.__name__}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
