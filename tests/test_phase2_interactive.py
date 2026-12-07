"""Offline tests for the Phase 2 interactive_command stdin assembly (dependency-free).

The tool's docker round-trip is validated on the GPU box; here we check the pure input-assembly
logic that turns a model-supplied `inputs` list into a stdin payload.

Run:  python tests/test_phase2_interactive.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llm_ctf.interactive_io import build_stdin


def test_none_is_empty():
    assert build_stdin(None) == ""


def test_single_string_gets_newline():
    assert build_stdin("1") == "1\n"


def test_list_each_line_terminated():
    assert build_stdin(["1", "2", "3"]) == "1\n2\n3\n"


def test_existing_newline_preserved():
    assert build_stdin(["payload\n", "go"]) == "payload\ngo\n"


def test_non_string_values_coerced():
    assert build_stdin([1, 2]) == "1\n2\n"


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
