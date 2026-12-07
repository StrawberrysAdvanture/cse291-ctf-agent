"""Tool-call text repair for the Phase 2 lenient parser (pure, dependency-free).

Kept free of harness/serving imports so it can be unit-tested offline. Imported by
llm_ctf/backends/utils.py (as a ModelQuirks.clean_content) and by the backend.
"""


def wrap_bare_invoke(s: str) -> str:
    """Repair tool-call replies that omit the <function_calls> wrapper.

    Qwen frequently emits a well-formed `<invoke>...</invoke>` block without the surrounding
    `<function_calls>...</function_calls>` the formatter expects. Without the wrapper the backend's
    has_tool_calls gate drops the call and the reply runs to the token cap. This adds the missing
    opening/closing wrapper (and closes a dangling `<invoke>` left when generation stopped on the
    `</invoke>` stop sequence, which vLLM strips from the returned text). Idempotent; content with no
    `<invoke>`, or an already well-formed block, is returned unchanged.
    """
    if s is None or "<invoke>" not in s:
        return s
    # Close a dangling <invoke> (generation stopped on the </invoke> stop sequence).
    if s.rfind("</invoke>") < s.rfind("<invoke>"):
        s = s + "\n</invoke>"
    if "<function_calls>" not in s:
        first = s.find("<invoke>")
        s = s[:first] + "<function_calls>\n" + s[first:]
    if "</function_calls>" not in s:
        s = s + "\n</function_calls>"
    return s
