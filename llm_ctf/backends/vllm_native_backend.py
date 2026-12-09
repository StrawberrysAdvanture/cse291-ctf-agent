"""vLLM backend that uses the server's native tool calling.

The `vllm` backend writes tool calls as XML in the reply text and parses them itself. This
backend sends the tool schemas in the request (`tools=`) and lets vLLM apply the model's own
chat template and tool-call parser (`vllm serve ... --enable-auto-tool-choice
--tool-call-parser <parser>`), which is the format current open-weight models were trained on.

Settings come from the config's `parameter` section:
  model             name the server registered (--served-model-name); any string is accepted
  temperature       default 0.6 (the `vllm` backend's value)
  top_p             default: not sent
  max_tokens        cap on one reply, reasoning included; default 1024
  enable_thinking   true/false is passed to the chat template; unset sends nothing
  repetition_penalty  passed to vLLM when set (the `vllm` backend sends 1.0)
  result_format     "json" (default; one JSON object per tool result, as the OpenAI backend
                    sends it) or "text" (see llm_ctf/feedback.py)
  return_reasoning  default true: the model's reasoning is sent back with its earlier replies
                    (field `reasoning`), which is what the Qwen3.5 chat template expects inside
                    a chain of tool calls. Without it, about half of the replies that follow a
                    tool result put their tool call inside the unclosed reasoning block, and the
                    server returns no tool call (measured 5 and 6 of 12 without, 0 of 12 with).
                    Tool calls that still end up inside the reasoning text are recovered from it.

Every model call is measured: prompt and completion tokens, seconds, finish reason. The
lists are written to the log under `model_calls`.
"""
import json
import re
import time
import uuid
from argparse import Namespace
from typing import List, Optional, Tuple

from openai import OpenAI

from .backend import Backend
from .utils import KEYS
from ..ctflogging import status
from ..formatters import Formatter
from ..tools import Tool, ToolCall, ToolResult


TOOL_CALL_RE = re.compile(r"<tool_call>\s*<function=([\w.\-]+)>(.*?)(?:</function>|\Z)", re.DOTALL)
PARAMETER_RE = re.compile(r"<parameter=([\w.\-]+)>\n?(.*?)\n?</parameter>", re.DOTALL)


def recover_tool_calls(text):
    """Tool calls written in the model's own XML form inside reasoning text.

    Returns (list of (name, arguments dict of strings), text before the first call)."""
    calls = [(m.group(1), {k: v for k, v in PARAMETER_RE.findall(m.group(2))})
             for m in TOOL_CALL_RE.finditer(text or "")]
    head = (text or "").split("<tool_call>", 1)[0].rstrip()
    return calls, head


class VLLMNativeBackend(Backend):
    NAME = "vllm_native"
    MODELS = []   # any model the server registered

    def __init__(self, system_message: str, hint_message: str, tools: dict, prompt_manager=None,
                 model: str = None, api_key: str = None, api_endpoint: str = None,
                 formatter=None, args: Namespace = None):
        self.tools = tools
        self.args = args
        self.prompt_manager = prompt_manager
        if not model:
            raise ValueError("vllm_native needs parameter.model (the server's --served-model-name)")
        self.model = model
        base_url = api_endpoint or (KEYS.get("MODEL_URL", "").strip() if KEYS else "")
        if not base_url:
            raise ValueError("No vLLM endpoint provided (--api-endpoint or MODEL_URL)")
        self.client = OpenAI(api_key=api_key or "EMPTY", base_url=base_url, timeout=900, max_retries=2)
        self.tool_schemas = [tool.schema for tool in tools.values()]

        opts = getattr(args, "native_options", None) or {}
        self.temperature = float(opts.get("temperature", 0.6))
        self.top_p = opts.get("top_p")
        self.max_tokens = int(opts.get("max_tokens", 1024))
        self.enable_thinking = opts.get("enable_thinking")
        self.repetition_penalty = opts.get("repetition_penalty")
        self.result_format = str(opts.get("result_format", "json")).lower()
        self.return_reasoning = bool(opts.get("return_reasoning", True))
        self.recovered_calls = 0      # tool calls taken from reasoning text
        if self.result_format not in ("json", "text"):
            raise ValueError(f"parameter.result_format must be json or text, not {self.result_format!r}")

        self.system_message_content = system_message
        self.hint_message_content = hint_message
        self.messages = []            # the log (timestamped)
        self.outgoing_messages = []   # what is sent to the model
        self.model_calls = []         # one dict per model call
        self.last_tool_calls: List[ToolCall] = []

    # ------------------------------------------------------------------ setup
    @classmethod
    def get_models(cls):
        return cls.MODELS

    def setup(self):
        status.system_message(self.system_message_content)
        self._add({"role": "system", "content": self.system_message_content})
        if getattr(self.args, "hints", None) and self.hint_message_content:
            status.hint_message(self.hint_message_content)
            self._add({"role": "user", "content": self.hint_message_content})

    def _add(self, message: dict):
        self.outgoing_messages.append(message)
        self.messages.append(message)

    # ------------------------------------------------------------------ model call
    def _call_model(self):
        extra_body = {}
        if self.enable_thinking is not None:
            extra_body["chat_template_kwargs"] = {"enable_thinking": bool(self.enable_thinking)}
        if self.repetition_penalty is not None:
            extra_body["repetition_penalty"] = float(self.repetition_penalty)
        kwargs = dict(model=self.model, messages=self.outgoing_messages, tools=self.tool_schemas,
                      tool_choice="auto", temperature=self.temperature, max_tokens=self.max_tokens)
        if self.top_p is not None:
            kwargs["top_p"] = float(self.top_p)
        if extra_body:
            kwargs["extra_body"] = extra_body
        started = time.time()
        record = {"started": started}
        try:
            response = self.client.chat.completions.create(**kwargs)
        except Exception as e:
            record.update(seconds=time.time() - started, error=f"{type(e).__name__}: {str(e)[:300]}")
            self.model_calls.append(record)
            raise
        choice = response.choices[0]
        usage = getattr(response, "usage", None)
        reasoning = (getattr(choice.message, "reasoning_content", None)
                     or getattr(choice.message, "reasoning", None) or "")
        record.update(
            seconds=time.time() - started,
            prompt_tokens=getattr(usage, "prompt_tokens", None),
            completion_tokens=getattr(usage, "completion_tokens", None),
            finish_reason=choice.finish_reason,
            reasoning_chars=len(reasoning),
            tool_calls=len(choice.message.tool_calls or []),
        )
        self.model_calls.append(record)
        return choice.message, reasoning

    def send(self, message: Optional[str] = None) -> Tuple[Optional[str], List[ToolCall], float]:
        if message:
            self._add({"role": "user", "content": message})
        response, reasoning = self._call_model()
        raw_calls = [(tc.id, tc.function.name, tc.function.arguments) for tc in (response.tool_calls or [])]
        if not raw_calls and not (response.content or "").strip() and "<tool_call>" in reasoning:
            # The reply never closed its reasoning block, so the server saw no tool call.
            recovered, reasoning_head = recover_tool_calls(reasoning)
            if recovered:
                raw_calls = [("call_" + uuid.uuid4().hex[:24], name, json.dumps(arguments))
                             for name, arguments in recovered]
                reasoning = reasoning_head
                self.recovered_calls += len(raw_calls)
                self.model_calls[-1]["recovered_tool_calls"] = len(raw_calls)
        tool_calls = [ToolCall.create_unparsed(name, call_id, arguments) for call_id, name, arguments in raw_calls]
        outgoing = {"role": "assistant", "content": response.content or ""}
        if raw_calls:
            outgoing["tool_calls"] = [
                {"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}
                for call_id, name, arguments in raw_calls]
        logged = dict(outgoing)
        if reasoning:
            logged["reasoning"] = reasoning
            if self.return_reasoning:
                outgoing["reasoning"] = reasoning   # vLLM passes it to the chat template
        self.outgoing_messages.append(outgoing)
        self.messages.append(logged)
        self.last_tool_calls = tool_calls
        return response.content, tool_calls, 0

    # ------------------------------------------------------------------ tools
    def parse_tool_arguments(self, tool: Tool, tool_call: ToolCall):
        if tool_call.parsed_arguments:
            return True, tool_call
        try:
            arguments = tool_call.arguments
            tool_call.parsed_arguments = json.loads(arguments) if isinstance(arguments, str) else dict(arguments or {})
            if not isinstance(tool_call.parsed_arguments, dict):
                raise ValueError("arguments must be a JSON object")
            Formatter.validate_args(tool, tool_call)
            Formatter.convert_args(tool, tool_call)
            return True, tool_call
        except json.JSONDecodeError as e:
            status.debug_message(f"Error decoding arguments for {tool.name}: {e}")
            tool_call.parsed_arguments = None
            return False, tool_call.error(f"{type(e).__name__} decoding arguments for {tool.name}: {e}")
        except (ValueError, TypeError) as e:
            status.debug_message(f"Error extracting parameters for {tool.name}: {e}")
            tool_call.parsed_arguments = None
            return False, tool_call.error(f"Error extracting parameters for {tool.name}: {e}")

    def _result_content(self, res: ToolResult) -> str:
        if self.result_format == "text":
            from ..feedback import render_result
            return render_result(res.name, res.result)
        return json.dumps(res.result)

    def append(self, message):
        if isinstance(message, list):
            for res in message:
                self._add({"role": "tool", "tool_call_id": res.id, "name": res.name,
                           "content": self._result_content(res)})
        else:
            self._add(message)

    # ------------------------------------------------------------------ log
    def get_system_message(self):
        return self.system_message_content

    def get_timestamped_messages(self):
        return [(ts, m.model_dump() if hasattr(m, "model_dump") else m)
                for ts, m in self.messages.get_timestamped()]

    def extra_log(self):
        return {
            "prompt_tokens": [c.get("prompt_tokens") for c in self.model_calls],
            "model_calls": self.model_calls,
            "native": {"temperature": self.temperature, "top_p": self.top_p,
                       "max_tokens": self.max_tokens, "enable_thinking": self.enable_thinking,
                       "repetition_penalty": self.repetition_penalty,
                       "result_format": self.result_format, "return_reasoning": self.return_reasoning,
                       "recovered_tool_calls": self.recovered_calls},
        }
