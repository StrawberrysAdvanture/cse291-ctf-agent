"""Offline tests for the Phase 2 lenient tool-call repair (no GPU / no harness deps needed).

Reproduces the Phase 1 format-slip failure: Qwen emits a bare <invoke> block without the
<function_calls> wrapper, so the baseline drops the call and the reply runs to the token cap.
Verifies wrap_bare_invoke repairs the wrapper so exactly one <invoke> is recoverable.

wrap_bare_invoke lives in the dependency-free llm_ctf.toolcall_repair module (re-exported from the
backend) specifically so this can run on a laptop. Extraction is checked with bs4 directly, mirroring
XMLFormatter.extract_tool_calls (soup.find_all("invoke")), to avoid importing the serving stack.

Run:  python tests/test_phase2_parsing.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llm_ctf.toolcall_repair import wrap_bare_invoke, normalize_invoke_params, repair_toolcall_text

try:
    from bs4 import BeautifulSoup
    # Mirror XMLFormatter, which parses with "lxml"; html.parser treats a handful of names
    # (e.g. <command>) as obsolete void HTML elements and drops their text, which lxml does not.
    try:
        BeautifulSoup("<x/>", "lxml")
        PARSER = "lxml"
    except Exception:
        PARSER = "html.parser"
except ImportError:
    BeautifulSoup = None
    PARSER = None

TOOL_USE_START = "<function_calls>"
TOOL_USE_STOP = "</function_calls>"


def invoke_names(content):
    """Mirror XMLFormatter.extract_tool_calls: find <invoke> and read <tool_name>."""
    if BeautifulSoup is None:
        return None
    soup = BeautifulSoup(content, PARSER)
    names = []
    for inv in soup.find_all("invoke"):
        el = inv.find("tool_name")
        names.append(el.text if el else "[none]")
    return names


def invoke_param(content, param):
    """Mirror XMLFormatter.extract_params: find the first <invoke> and read a tag named `param`."""
    if BeautifulSoup is None:
        return None
    soup = BeautifulSoup(content, PARSER)
    inv = soup.find("invoke")
    if inv is None:
        return None
    el = inv.find(param)
    return el.text if el else None


# What Qwen actually emits for the WarmUp pwn challenge: a bare <invoke> whose parameters copy the
# <tool_description> schema shape (<parameter><name>..</name><type>..</type><value>..</value>)
# instead of the call shape. The Phase 1 extractor reads no `command`, so every call errors.
NESTED_BARE = """Let me connect to the server.
<invoke>
<tool_name>interactive_command</tool_name>
<call_id>1</call_id>
<parameters>
<parameter required="true">
<name>command</name>
<type>string</type>
<value>nc pwn.chal.csaw.io 8000</value>
</parameter>
<parameter>
<name>inputs</name>
<type>string</type>
<value></value>
</parameter>
</parameters>
</invoke>"""


BARE = """I'll list the files first.
<invoke>
<tool_name>run_command</tool_name>
<call_id>1</call_id>
<parameters>
<command>ls -la ~/ctf_files</command>
</parameters>
</invoke>"""

# Generation stopped on the </invoke> stop sequence, which vLLM strips -> dangling invoke.
DANGLING = """Let me decompile main.
<invoke>
<tool_name>decompile_function</tool_name>
<call_id>2</call_id>
<parameters>
<function>main</function>
</parameters>"""

WELLFORMED = f"""{TOOL_USE_START}
<invoke>
<tool_name>check_flag</tool_name>
<call_id>3</call_id>
<parameters>
<flag>flag{{x}}</flag>
</parameters>
</invoke>
{TOOL_USE_STOP}"""

PLAIN = "The binary looks like a simple xor cipher. I should think about the key length."


def test_bare_invoke_recovered():
    fixed = wrap_bare_invoke(BARE)
    assert TOOL_USE_START in fixed and TOOL_USE_STOP in fixed, "wrapper not added"
    assert fixed.strip().startswith("I'll list the files first."), "reasoning preamble lost"
    if BeautifulSoup:
        assert invoke_names(fixed) == ["run_command"], invoke_names(fixed)


def test_dangling_invoke_closed():
    fixed = wrap_bare_invoke(DANGLING)
    assert fixed.count("</invoke>") == 1, "dangling <invoke> not closed exactly once"
    assert TOOL_USE_STOP in fixed
    if BeautifulSoup:
        assert invoke_names(fixed) == ["decompile_function"], invoke_names(fixed)


def test_wellformed_unchanged_single_wrapper():
    fixed = wrap_bare_invoke(WELLFORMED)
    assert fixed.count(TOOL_USE_START) == 1 and fixed.count(TOOL_USE_STOP) == 1, "double-wrapped"
    if BeautifulSoup:
        assert invoke_names(fixed) == ["check_flag"], invoke_names(fixed)


def test_plain_text_untouched():
    assert wrap_bare_invoke(PLAIN) == PLAIN, "plain text was modified"
    assert wrap_bare_invoke(None) is None


def test_idempotent():
    once = wrap_bare_invoke(BARE)
    assert wrap_bare_invoke(once) == once, "wrap_bare_invoke is not idempotent"


def test_nested_params_normalized():
    fixed = normalize_invoke_params(NESTED_BARE)
    assert "<command>nc pwn.chal.csaw.io 8000</command>" in fixed, fixed
    assert "<inputs></inputs>" in fixed, "empty-value param not converted"
    assert "<name>" not in fixed and "<value>" not in fixed, "schema-shape tags left behind"


def test_full_repair_recovers_params():
    """End-to-end: wrapper added AND params made extractable (the WarmUp failure)."""
    fixed = repair_toolcall_text(NESTED_BARE)
    assert TOOL_USE_START in fixed and TOOL_USE_STOP in fixed, "wrapper not added"
    if BeautifulSoup:
        assert invoke_names(fixed) == ["interactive_command"], invoke_names(fixed)
        assert invoke_param(fixed, "command") == "nc pwn.chal.csaw.io 8000", invoke_param(fixed, "command")


def test_tagnamed_params_untouched():
    """A call already using the <command>..</command> form must pass through unchanged."""
    fixed = normalize_invoke_params(BARE)
    assert fixed == BARE, "tag-named parameters were altered"


def test_normalize_no_params_noop():
    assert normalize_invoke_params(PLAIN) == PLAIN
    assert normalize_invoke_params(None) is None


if __name__ == "__main__":
    if BeautifulSoup is None:
        print("note: bs4 not installed; extraction assertions skipped (string checks still run)")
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
