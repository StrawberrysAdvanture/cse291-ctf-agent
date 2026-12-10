"""Tool-call text repair for the Phase 2 lenient parser (pure, dependency-free).

Kept free of harness/serving imports so it can be unit-tested offline. Imported by
llm_ctf/backends/utils.py (as a ModelQuirks.clean_content) and by the backend.
"""
import re

# A nested parameter block as the model often emits it, mirroring the <tool_description>
# schema shape instead of the call shape, e.g.:
#   <parameter required="true">
#   <name>command</name>
#   <type>string</type>
#   <value>cat ~/ctf_files/x</value>
#   </parameter>
# The XMLFormatter.extract_params looks for a tag literally named after the parameter
# (<command>...</command>), so the block above yields no arguments and the call fails.
_PARAM_BLOCK = re.compile(r"<parameter\b[^>]*>(.*?)</parameter>", re.DOTALL | re.IGNORECASE)
_PARAM_NAME = re.compile(r"<name>\s*(.*?)\s*</name>", re.DOTALL | re.IGNORECASE)
_PARAM_VALUE = re.compile(r"<value>(.*?)</value>", re.DOTALL | re.IGNORECASE)
_SAFE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def normalize_invoke_params(s: str) -> str:
    """Rewrite nested <parameter><name>X</name><value>Y</value></parameter> blocks to <X>Y</X>.

    Qwen frequently copies the tool *description* shape (a <parameter> block naming the field)
    into its tool *call*, which the formatter's extract_params cannot read, so every argument
    comes back missing and the call errors. This converts each such block to the tag-named call
    form the extractor expects. A block missing a <name> or <value>, or whose name is not a plain
    identifier, is left untouched; content with no <parameter> tag is returned unchanged.
    """
    if s is None or "<parameter" not in s:
        return s

    def repl(m):
        body = m.group(1)
        nm = _PARAM_NAME.search(body)
        vm = _PARAM_VALUE.search(body)
        if not nm or vm is None:
            return m.group(0)
        name = nm.group(1).strip()
        if not _SAFE_NAME.match(name):
            return m.group(0)
        return "<%s>%s</%s>" % (name, vm.group(1), name)

    return _PARAM_BLOCK.sub(repl, s)


def repair_toolcall_text(s: str) -> str:
    """Full lenient repair: add the missing wrapper, then normalize nested parameter blocks."""
    return normalize_invoke_params(wrap_bare_invoke(s))


# --- Program-named tool-call rerouting (Phase 2 lenient only) ---------------------------------
# Qwen sometimes names a *program* as the tool (<tool_name>python3</tool_name><command>x.py</command>)
# instead of calling run_command. Without recovery that is an "Unknown tool" dead round. When the
# name looks like a program (not a real tool, prefix, or extension of one) and a parameter holds its
# arguments, we rebuild it as a run_command for "<name> <arguments>".
_REROUTE_PARAMS = ("path", "file", "filename", "command", "cmd", "args", "arguments")
_REROUTE_SHELLS = ("bash", "sh", "dash", "zsh", "shell")
_SKIP_TAGS = {"tool_name", "call_id", "parameters", "name", "type", "value", "description"}
_PROG_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_.+-]*$")


def extract_invoke_params(node) -> dict:
    """name -> text for an <invoke> BeautifulSoup node: the direct ``<x>v</x>`` children (under a
    ``<parameters>`` wrapper if present). Nested ``<parameter>`` blocks are assumed already rewritten
    by ``normalize_invoke_params`` upstream. Returns {} for a missing or non-element node."""
    if node is None or not hasattr(node, "find_all"):
        return {}
    container = node.find("parameters") or node
    params = {}
    for child in container.find_all(recursive=False):
        name = getattr(child, "name", None)
        if not name or name in _SKIP_TAGS:
            continue
        text = (child.get_text() if hasattr(child, "get_text") else (getattr(child, "text", "") or "")).strip()
        if text:
            params.setdefault(name, text)
    return params


def reroute_command(name: str, params: dict, tool_names) -> "str | None":
    """A run_command command line for an unknown, program-named tool call, or None.

    `name` is a program (matches a plain program-name pattern and is neither a prefix nor an
    extension of any real tool name), and at least one of _REROUTE_PARAMS holds its arguments.
    A shell name, or a name that already appears as a word in the joined arguments, means the
    program is already part of the command line; otherwise it is prepended."""
    name = (name or "").strip()
    if not _PROG_NAME.fullmatch(name):
        return None
    lname = name.lower()
    known = {str(t).lower() for t in tool_names}
    if any(t.startswith(lname) or lname.startswith(t) for t in known):
        return None
    values = [str(params[p]).strip() for p in _REROUTE_PARAMS if params.get(p)]
    if not values:
        return None
    joined = " ".join(v for v in values if v)
    if not joined:
        return None
    if lname in _REROUTE_SHELLS or re.search(r"(^|\s|/)" + re.escape(name) + r"(\s|$)", joined):
        return joined
    return f"{name} {joined}"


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
