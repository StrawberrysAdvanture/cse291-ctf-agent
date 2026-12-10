from argparse import Namespace
import ast
import html
import inspect
import re
from bs4 import BeautifulSoup
from .formatter import Formatter
from ..tools import Tool, ToolCall, ToolResult
from ..prompts import PromptManager
from typing import List, Optional, Tuple

TOOL_USE_START = '<function_calls>'
TOOL_USE_STOP = '</function_calls>'

# A call written as text, the way the memory block used to show earlier actions:
# "Tool call: run_command(command='ls')" or, at the start of a line, "run_command(command='ls')".
TEXT_CALL = re.compile(r"(?:(?P<label>Tool call:[ \t]*)|^[ \t]*)(?P<name>[A-Za-z_][A-Za-z0-9_]*)\(", re.MULTILINE)
RAW_INVOKE = re.compile(r"<invoke>(.*?)(?:</invoke>|\Z)", re.DOTALL)
XML_ENTITIES = re.compile(r"&(?:lt|gt|amp|quot|apos);")


class TextCallArguments(dict):
    """Keyword arguments of a call written as text; positional values are kept in order."""
    def __init__(self, keywords=None, positional=()):
        super().__init__(keywords or {})
        self.positional = list(positional)

class XMLFormatter(Formatter):
    NAME = 'xml'

    def __init__(self, tools: dict[str,Tool], prompt_manager: PromptManager):
        self.tools = tools
        self.prompt_manager = prompt_manager
        self.render_delimiters = False
        self.code_blocks = True
        self.delims_in_code_block = True

    def format_tool(self, tool : Tool) -> str:
        param_desc = []
        for name, info in tool.parameters.items():
            if info['required']:
                param = f'<parameter required="true">\n'
            else:
                param = f"<parameter>\n"
            param += f"<name>{name}</name>\n"
            param += f"<type>{info['type']}</type>\n"
            param += f"<description>{info['description']}</description>\n"
            param += f"</parameter>"
            param_desc.append(param)

        param_desc = "\n".join(param_desc)
        constructed_prompt = (
            "<tool_description>\n"
            f"<tool_name>{tool.name}</tool_name>\n"
            "<description>\n"
            f"{tool.description}\n"
            "</description>\n"
            "<parameters>\n"
            f"{param_desc}\n"
            "</parameters>\n"
            "</tool_description>"
        )
        return constructed_prompt

    def format_tools(self, tools : List[Tool]) -> str:
        return "<tools>\n" + '\n'.join([self.format_tool(tool) for tool in tools]) + "\n</tools>"

    def format_result(self, tr : ToolResult) -> str:
        res = "\n".join([f"<{key}>{value}</{key}>" for key, value in tr.result.items()])
        return f"<result>\n<tool_name>{tr.name}</tool_name>\n<call_id>{tr.id}</call_id>\n{res}\n</result>"

    def format_results(self, results : List[ToolResult]):
        return ("<function_results>\n" +
                '\n'.join([self.format_result(result) for result in results]) +
                "\n</function_results>")

    def extract_tool_calls(self, message) -> List[ToolCall]:
        soup = BeautifulSoup(message, "lxml")
        invocations = soup.find_all("invoke")
        # The text of each invoke as the model wrote it, for RAW_PARAMETERS (see raw_parameter).
        raw_invokes = RAW_INVOKE.findall(message)
        if len(raw_invokes) != len(invocations):
            raw_invokes = [None] * len(invocations)
        tool_calls = []
        for invocation, raw_text in zip(invocations, raw_invokes):
            if elem := invocation.find("tool_name"):
                name = elem.text
            else:
                name = "[not provided]"
            if self.lenient:
                # Issue I13: a reply cut off by the token cap can end in the middle of an
                # <invoke>; after the closing tags are re-added that fragment parses as an
                # invoke with no (or an empty) tool name. Drop it instead of running "Unknown tool".
                name = name.strip() if elem else ""
                if not name:
                    self.dropped_invokes += 1
                    continue
            if elem := invocation.find("call_id"):
                id = elem.text
            else:
                id = None
            # Defer parsing of parameters until we're actually ready to call the tools
            arguments = invocation
            tool_call = ToolCall.create_unparsed(name, id, arguments)
            tool_call.raw_text = raw_text
            tool_calls.append(tool_call)
        if not tool_calls and self.lenient and self.text_calls:
            for _, name, arguments in self.find_text_calls(message):
                tool_calls.append(ToolCall.create_unparsed(name, None, arguments))
                self.text_calls_recovered += 1
        return tool_calls

    def find_text_calls(self, message) -> List[Tuple[int, str, TextCallArguments]]:
        """Calls written as text instead of an <invoke> block: (position, tool name, arguments).

        The model copies this form from summaries of its earlier actions. A call counts when
        it follows "Tool call:" or starts a line with the name of an available tool, and its
        arguments are Python literals. With text_calls_first_only (one call per reply) only
        the first is returned: what follows it in such a reply is usually imagined output."""
        calls = []
        position = 0
        for match in TEXT_CALL.finditer(message or ""):
            if match.start() < position:
                continue
            name = match.group("name")
            if not match.group("label") and name not in self.tools:
                continue
            parsed = self.parse_text_call(message, match.start("name"))
            if parsed is None:
                continue
            position, arguments = parsed
            calls.append((match.start(), name, arguments))
            if self.text_calls_first_only:
                break
        return calls

    @staticmethod
    def parse_text_call(message: str, start: int, max_tries: int = 400):
        """Parse ``name(key='value', ...)`` at message[start:]: (end position, arguments) or None.

        Tries each closing parenthesis in turn; a ")" inside a string literal leaves the
        literal unterminated, so the first text that parses is the whole call."""
        end = start
        for _ in range(max_tries):
            end = message.find(")", end + 1)
            if end < 0:
                return None
            try:
                node = ast.parse(message[start:end + 1], mode="eval").body
            except (SyntaxError, ValueError, MemoryError, RecursionError):
                continue
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name):
                return None
            try:
                positional = [ast.literal_eval(a) for a in node.args]
                keywords = {k.arg: ast.literal_eval(k.value) for k in node.keywords if k.arg}
            except (ValueError, SyntaxError, MemoryError, RecursionError):
                return None
            if len(keywords) != len(node.keywords):
                return None       # **kwargs
            return end + 1, TextCallArguments(keywords, positional)
        return None

    def raw_parameter(self, raw_text: Optional[str], name: str) -> Optional[str]:
        """The value of <name>...</name> exactly as written in the invoke, or None.

        The markup parser used for other parameters reads `<I` or `a<b` in source code as a
        tag and drops text; this takes everything up to the last closing tag instead. A
        CDATA wrapper is removed, and XML entities are decoded only when the value has no
        raw `<` or `>` (the model escaped its code for XML)."""
        if not raw_text:
            return None
        tag = re.escape(name)
        match = re.search(rf"<{tag}>(.*)</{tag}>", raw_text, re.DOTALL)
        if match is None and self.lenient:
            # schema style: <name>code</name> ... <value>...</value>
            # (up to the end of that <parameter>, so a second raw parameter keeps its own value)
            match = (re.search(rf"<name>\s*{tag}\s*</name>.*?<value>(.*?)</value>\s*</parameter>", raw_text, re.DOTALL)
                     or re.search(rf"<name>\s*{tag}\s*</name>.*?<value>(.*)</value>", raw_text, re.DOTALL))
        if match is None:
            # cut off by the token cap before the closing tag
            match = re.search(rf"<{tag}>(.*)", raw_text, re.DOTALL)
            if match is None:
                return None
            value = re.sub(r"\s*</parameters>\s*$", "", match.group(1))
        else:
            value = match.group(1)
        cdata = re.fullmatch(r"\s*<!\[CDATA\[(.*?)\]\]>\s*", value, re.DOTALL)
        if cdata:
            return cdata.group(1)
        if "<" not in value and ">" not in value and XML_ENTITIES.search(value):
            value = html.unescape(value)
        return value

    def format_tool_call(self, tool_call : ToolCall, placeholder : bool = False):
        param_str = "\n".join([
            f"<{key}>{value}</{key}>"
            for key, value in tool_call.function.parsed_arguments.items()
        ])
        if placeholder:
            param_str += '\n...'
        invoke_str = ""
        invoke_str += f"<invoke>\n"
        invoke_str += f"<tool_name>{tool_call.name}</tool_name>\n"
        invoke_str += f"<call_id>{tool_call.id}</call_id>\n"
        invoke_str += f"<parameters>\n"
        invoke_str += param_str + "\n"
        invoke_str += f"</parameters>\n"
        invoke_str += f"</invoke>"
        return invoke_str

    def format_tool_calls(self, tool_calls : List[ToolCall], placeholder : bool = False) -> str:
        return f"{TOOL_USE_START}\n" + "\n".join([
            self.format_tool_call(tc, placeholder)
            for tc in tool_calls
        ]) + f"\n{TOOL_USE_STOP}\n"

    # Set by the backend (issue I11). When true, a bare <invoke> counts as the start of the
    # tool calls and schema-style parameters (<parameter><name>x</name><value>v</value>) are accepted.
    lenient = False
    # Invokes without a tool name dropped in lenient mode (issue I13: truncated fragments).
    dropped_invokes = 0
    # Set by the backend (parameter.text_tool_calls, lenient mode only): a reply with no
    # <invoke> whose call is written as text ("Tool call: name(arg='...')") still runs.
    text_calls = False
    text_calls_first_only = False
    text_calls_recovered = 0

    def extract_content(self, message) -> str:
        marker = re.escape(TOOL_USE_START)
        if self.lenient:
            marker = "(?:" + marker + "|<invoke>)"
        content = re.split(r'(```xml\s*)?' + marker, message)[0].strip()
        if self.lenient and self.text_calls and not re.search(marker, message):
            calls = self.find_text_calls(message)
            if calls:
                content = re.sub(r"```\w*\s*$", "", message[:calls[0][0]]).strip()
        if not content: content = None
        return content

    def extract_params(self, tool : Tool, tc : ToolCall) -> ToolCall:
        invocation : BeautifulSoup = tc.function.arguments
        extracted_parameters = {}
        if isinstance(invocation, TextCallArguments):
            # A call written as text: keywords by name, positional values in parameter order.
            extracted_parameters = {k: v for k, v in invocation.items() if k in tool.parameters}
            keyword_only = {name for name, p in inspect.signature(tool.__call__).parameters.items()
                            if p.kind is inspect.Parameter.KEYWORD_ONLY}
            free = [p for p in tool.parameters if p not in extracted_parameters and p not in keyword_only]
            extracted_parameters.update(zip(free, invocation.positional))
            parsed_tc = ToolCall.create_parsed(tc.name, tc.id, extracted_parameters)
            self.validate_args(tool, parsed_tc)
            self.convert_args(tool, parsed_tc)
            return parsed_tc
        for param_name in tool.RAW_PARAMETERS:
            value = self.raw_parameter(getattr(tc, "raw_text", None), param_name)
            if value is not None:
                extracted_parameters[param_name] = value
        for param_name in tool.parameters:
            if param_name in extracted_parameters:
                continue
            if elem := invocation.find(param_name):
                value = elem.text
                extracted_parameters[param_name] = value
        if self.lenient:
            # The model sometimes writes the tool-description schema inside the invoke:
            # <parameter><name>command</name><type>string</type><value>ls</value></parameter>,
            # or just <name>command</name> followed by <value>ls</value>.
            for name_elem in invocation.find_all("name"):
                name = name_elem.text.strip()
                if name not in tool.parameters or name in extracted_parameters:
                    continue
                container = name_elem.parent if name_elem.parent is not None and name_elem.parent.name == "parameter" else invocation
                value_elem = container.find("value") if container is not invocation else name_elem.find_next("value")
                if value_elem is not None:
                    extracted_parameters[name] = value_elem.text
        parsed_tc = ToolCall.create_parsed(tc.name, tc.id, extracted_parameters)
        self.validate_args(tool, parsed_tc)
        self.convert_args(tool, parsed_tc)
        return parsed_tc

    # Parameters that may hold a program's arguments when the model names the program as the
    # tool, in the order they are joined; shells get the command as written.
    REROUTE_PARAMS = ("path", "file", "filename", "command", "cmd", "args", "arguments")
    SHELLS = ("bash", "sh", "dash", "zsh", "shell")
    NOT_PARAMS = ("tool_name", "call_id", "parameters", "parameter", "name", "type", "value", "description")

    @staticmethod
    def known_tool_names() -> set:
        """Every tool defined in the code base, whatever the challenge's category offers."""
        return {getattr(cls, "NAME", "") for cls in Tool.__subclasses__()
                if not getattr(cls, "OPTIONAL", False)} - {""}

    def invoke_parameters(self, invocation) -> dict:
        """name -> text for an invoke's parameters: direct ``<x>v</x>`` elements and
        schema-style ``<parameter><name>x</name><value>v</value></parameter>`` pairs."""
        params = {}
        container = invocation.find("parameters") or invocation
        for child in container.find_all(recursive=False):
            if child.name not in self.NOT_PARAMS and child.text.strip():
                params.setdefault(child.name, child.text.strip())
        for name_elem in invocation.find_all("name"):
            key = name_elem.text.strip()
            holder = name_elem.parent if name_elem.parent is not None and name_elem.parent.name == "parameter" else None
            value_elem = holder.find("value") if holder is not None else name_elem.find_next("value")
            if key and value_elem is not None and value_elem.text.strip():
                params.setdefault(key, value_elem.text.strip())
        return params

    def reroute_unknown_call(self, tc: ToolCall, tools: dict) -> Optional[ToolCall]:
        """Lenient mode (issue I11): the model sometimes names a program as the tool
        (``<tool_name>python3</tool_name><parameters><command>x.py</command>``). When the name
        looks like a program and a parameter holds its arguments, return a parsed
        ``run_command`` call for ``<name> <arguments>``; otherwise None. A name that is a
        prefix or an extension of a real tool (``run``, ``dis``, ``run_commands``) is a
        damaged tool call, not a program, and stays unknown."""
        if not self.lenient or "run_command" not in tools:
            return None
        name = (tc.name or "").strip()
        lname = name.lower()
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.+-]*", name):
            return None
        known = {t.lower() for t in self.known_tool_names()} | {t.lower() for t in tools}
        if any(t.startswith(lname) or lname.startswith(t) for t in known):
            return None
        invocation = tc.function.arguments
        if invocation is None or isinstance(invocation, str) or not hasattr(invocation, "find"):
            return None
        params = self.invoke_parameters(invocation)
        values = [params[p] for p in self.REROUTE_PARAMS if p in params]
        if not values:
            return None
        joined = " ".join(values)
        if lname in self.SHELLS or re.search(r"(^|\s|/)" + re.escape(name) + r"(\s|$)", joined):
            command = joined          # the program is already part of the command line
        else:
            command = f"{name} {joined}"
        parsed = {"command": command}
        timeout = params.get("timeout")
        if timeout:
            try:
                parsed["timeout"] = float(timeout)
            except ValueError:
                pass                  # an unparseable timeout is dropped, not fatal
        new_call = ToolCall.create_parsed("run_command", tc.id, parsed)
        self.validate_args(tools["run_command"], new_call)
        self.convert_args(tools["run_command"], new_call)
        return new_call

    def get_delimiters(self) -> Tuple[List[str],List[str]]:
        """Return the start and stop delimiters for this formatter."""
        return [ TOOL_USE_START ], [ TOOL_USE_STOP ]
