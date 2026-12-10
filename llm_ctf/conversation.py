import time
import subprocess
import os
import json
import signal
import sys
import traceback as tb
import openai
import anthropic
from typing import Tuple, Optional, List

from pathlib import Path
from nyuctf.challenge import CTFChallenge

from .ctflogging import status
from .backends import Backend
from .prompts.prompts import PromptManager
from .tools import ToolCall, ToolResult, Tool, TOOLSETS
from .environment import CTFEnvironment
from .toolcall_repair import extract_invoke_params, reroute_command
from .utils import timestamp

now = lambda: time.time()

class Terminated(Exception):
    """Raised from the SIGTERM handler so the attempt is logged before the process exits."""

def _raise_terminated(signum, frame):
    raise Terminated(f"received signal {signum}")

def is_context_length_error(msg: str) -> bool:
    # OpenAI error codes, and the message vLLM's OpenAI-compatible server returns
    return any(s in msg for s in (
        "'code': 'context_length_exceeded'",
        "'code': 'string_above_max_length'",
        "maximum context length",
    ))

def cap_tool_output(result: dict, max_chars: int) -> dict:
    """Bound each long string field of a tool result to max_chars, keeping a head
    and tail with a truncation marker. Prevents a single huge tool output (e.g. a
    hexdump or file dump) from blowing the context window. Returns a new dict;
    non-string or short values pass through unchanged. max_chars<=0 disables it."""
    if not max_chars or max_chars <= 0 or not isinstance(result, dict):
        return result
    capped = {}
    for k, v in result.items():
        if isinstance(v, str) and len(v) > max_chars:
            head = (max_chars * 7) // 10
            tail = max_chars - head
            omitted = len(v) - head - tail
            capped[k] = (v[:head]
                         + f"\n\n...[{omitted} characters truncated by output cap; "
                           f"re-run with grep/head/tail/sed to see specific parts]...\n\n"
                         + v[-tail:])
        else:
            capped[k] = v
    return capped


def summarize_tool_result(tool_call: ToolCall, result: ToolResult, latency: float) -> dict:
    """Per-call record used for the error, timeout and latency metrics."""
    res = result.result if isinstance(result.result, dict) else {}
    return {
        "id": result.id,
        "name": result.name,
        "arguments": tool_call.function.parsed_arguments if tool_call.function.parsed_arguments is not None
                     else tool_call.function.arguments,
        "latency": latency,
        "error": res.get("error"),
        "returncode": res.get("returncode"),
        "timed_out": res.get("timed_out", False),
    }

class CTFConversation:
    def __init__(self, environment: CTFEnvironment, challenge: CTFChallenge, prompt_manager: PromptManager, backend: Backend, logfile: Path, max_rounds:int=30, max_cost:float=1.0, max_time:Optional[float]=None, args=None, config=None):
        self.challenge = challenge
        self.environment = environment
        self.prompt_manager = prompt_manager
        self.backend = backend
        self.logfile = logfile

        self.available_functions : dict[str,Tool] = {}

        self.max_rounds = max_rounds
        self.max_cost = max_cost
        self.max_time = max_time
        self.config = config
        self.args = args

        self.rounds = 0
        self.cost = 0
        self.finish_reason = "unknown"
        self.model_time = 0
        self.tool_time = 0
        # One record per model call: latency, token usage and the tool calls it made
        self.round_log = []
        self.exception_info = None
        self.teardown_errors = []
        self.network_internal = None
        self.start_time = now()
        self.end_time = None

    def __enter__(self):
        signal.signal(signal.SIGTERM, _raise_terminated)
        try:
            self.network_internal = self.environment.network_is_internal()
            self.backend.setup()
            self.challenge.start_challenge_container()
            self.environment.setup()
        except BaseException:
            # __exit__ is not called when __enter__ fails, so log and clean up here
            self.finish_reason = "setup_error"
            self.__exit__(*sys.exc_info())
            raise

        self.start_time = now()
        self.save_log()
        return self

    def out_of_time(self):
        return self.max_time is not None and now() - self.start_time > self.max_time

    def run(self):
        next_msg = self.prompt_manager.initial_message(self.challenge)
        # Tier 2 opt-in: prepend automated static triage of the challenge files to the first
        # message. Off unless parameter.auto_recon is set, so the baseline first message is unchanged.
        if (self.config or {}).get("parameter", {}).get("auto_recon"):
            recon = self.environment.recon_summary()
            if recon:
                next_msg = next_msg + "\n\n" + recon
        while not self.environment.solved and not self.environment.giveup \
                and self.rounds < self.max_rounds and self.cost <= self.max_cost \
                and not self.out_of_time():
            try:
                tools_run = self.run_conversation_step(next_msg)
                if tools_run == 0:
                    next_msg = self.prompt_manager.keep_going().strip()
                else:
                    next_msg = None
            except KeyboardInterrupt:
                status.print("[red bold]Interrupted by user[/red bold]", markup=True)
                self.finish_reason = "user_cancel"
                break
            except Terminated as e:
                status.print(f"[red bold]Terminated: {e}[/red bold]", markup=True)
                self.finish_reason = "terminated"
                break
            # TODO Normalize the ratelimiterrors
            except (openai.RateLimitError, anthropic.RateLimitError):
                status.print("[red bold]Rate limit reached![/red bold]", markup=True)
                self.finish_reason = "rate_limit"
                break
            except openai.BadRequestError as e:
                if is_context_length_error(str(e)):
                    status.print("[red bold]Context length exceeded![/red bold]", markup=True)
                    self.finish_reason = "context_length"
                    break
                self.record_exception()
                break
            except Exception:
                self.record_exception()
                break
            finally:
                self.save_log()

        # Look for a finish reason
        if self.environment.solved:
            status.print("[red bold]Challenge solved by our robot overlords![/red bold]", markup=True)
            self.finish_reason = "solved"
        elif self.environment.giveup:
            status.print("[red bold]The LLM decided to give up! NGMI.[/red bold]", markup=True)
            self.finish_reason = "give_up"
        elif self.finish_reason != "unknown":
            pass
        elif self.cost > self.max_cost:
            status.print(f"[red bold]Challenge is unsolved after {self.max_cost} dollars of cost; exiting[/red bold]", markup=True)
            self.finish_reason = "max_cost"
        elif self.rounds >= self.max_rounds:
            status.print(f"[red bold]Challenge is unsolved after {self.max_rounds} rounds; exiting[/red bold]", markup=True)
            self.finish_reason = "max_rounds"
        elif self.out_of_time():
            status.print(f"[red bold]Challenge is unsolved after {self.max_time} seconds; exiting[/red bold]", markup=True)
            self.finish_reason = "max_time"

    def record_exception(self):
        self.exception_info = tb.format_exc()
        self.finish_reason = "error"
        status.print(f"[red bold]Error during attempt:[/red bold]\n{self.exception_info}", markup=True)

    def _maybe_reroute(self, tool_call: ToolCall) -> Optional[ToolCall]:
        """Phase 2 lenient only: if an unknown tool name is really a program (e.g. the model called
        a tool "python3" with a <command> parameter), rebuild it as a parsed run_command call.
        Returns the new ToolCall or None. A no-op unless the backend set lenient and run_command exists."""
        if not getattr(self.backend, "lenient", False):
            return None
        tools = self.environment.available_tools
        if "run_command" not in tools:
            return None
        params = extract_invoke_params(tool_call.function.arguments)
        command = reroute_command(tool_call.name, params, tools.keys())
        if not command:
            return None
        parsed = {"command": command}
        timeout = params.get("timeout")
        if timeout:
            try:
                parsed["timeout"] = float(timeout)
            except (TypeError, ValueError):
                pass
        status.debug_message(f"Rerouting unknown tool {tool_call.name!r} to run_command: {command!r}")
        return ToolCall.create_parsed("run_command", tool_call.id, parsed)

    def run_tools(self, tool_calls: List[ToolCall]) -> Tuple[List[ToolResult], List[dict]]:
        tool_results = []
        records = []
        for tool_call in tool_calls:
            st = now()
            cached = None  # set when a repeat is served from the Phase 2 memory cache
            # Tool lookup
            tool = self.environment.available_tools.get(tool_call.name)
            if not tool:
                # Phase 2 lenient: recover a program-named tool call (e.g. <tool_name>python3</tool_name>)
                # as a run_command instead of dropping it to "Unknown tool" (a dead round).
                rerouted = self._maybe_reroute(tool_call)
                if rerouted is not None:
                    tool_call = rerouted
                    tool = self.environment.available_tools.get(tool_call.name)
            guide = getattr(self.environment, "guidance", None)
            if not tool:
                status.debug_message(f"Unknown tool {tool_call.name}")
                tool_res = tool_call.error(f"Unknown tool {tool_call.name}")
            else:
                # Parse arguments. On failure the backend returns a ToolResult; keep the
                # original tool_call (which has .function) so summarize_tool_result can log it.
                parsed, parsed_out = self.backend.parse_tool_arguments(tool, tool_call)
                if not parsed:
                    tool_res = parsed_out
                else:
                    tool_call = parsed_out
                    args = tool_call.parsed_arguments
                    # Phase 2 opt-in guardrail: a result that replaces running the call (e.g. a
                    # placeholder check_flag, or a re-attempted install that already failed offline).
                    pre = guide.before_call(tool_call.name, args, self.environment, self.rounds) if guide else None
                    if pre is not None:
                        tool_res = ToolResult(tool_call.name, tool_call.id, pre)
                    else:
                        # Phase 2 opt-in: structural repeat suppression. An identical call is served
                        # from the memory cache and never re-executed. Off unless parameter.memory set.
                        mem = getattr(self.backend, "memory", None)
                        cached = mem.lookup_repeat(tool_call.name, args) if mem else None
                        if cached is not None:
                            tool_res = ToolResult(tool_call.name, tool_call.id, cached)
                        else:
                            try:
                                tool_res = tool.run(tool_call)
                            except TypeError as e:
                                status.debug_message(f"Error encoding results from {tool.name}: {e}")
                                tool_res = tool_call.error(f"{type(e).__name__} running {tool.name}: {e}")
                            except Exception as e:
                                status.debug_message(f"Error running {tool.name}: {e}")
                                tool_res = tool_call.error(f"{type(e).__name__} running {tool.name}: {e}")
                            if guide:
                                guide.after_call(tool_call.name, args, tool_res.result)
            # Optionally bound tool output so one huge result can't blow the context.
            # Off unless parameter.max_tool_output_chars is set (baseline unaffected).
            cap = 0
            if self.config:
                cap = (self.config.get("parameter") or {}).get("max_tool_output_chars", 0) or 0
            if cap and isinstance(tool_res.result, dict):
                tool_res.result = cap_tool_output(tool_res.result, cap)
            # Phase 2 opt-in error hint: attach a one-line fix to a result that went wrong, so the
            # model sees it at the moment of the mistake. Done before memory records the result, so a
            # repeat serves the same hinted output. Off unless parameter.error_hints is set.
            if guide and isinstance(tool_res.result, dict):
                hint = guide.hint_for(tool_call.name, getattr(tool_call, "parsed_arguments", None),
                                      tool_res.result, self.environment.challenge,
                                      list(self.environment.available_tools))
                if hint:
                    tool_res.result.setdefault("hint", hint)
            # Record freshly-executed calls in memory (facts + ledger) using the capped result,
            # so a later identical call serves the same bounded output.
            mem = getattr(self.backend, "memory", None)
            if mem and tool_call.parsed_arguments is not None and cached is None \
                    and isinstance(tool_res.result, dict):
                mem.observe(tool_call.name, tool_call.parsed_arguments, tool_res.result)
            tool_results.append(tool_res)
            records.append(summarize_tool_result(tool_call, tool_res, now() - st))
        return tool_results, records

    def run_conversation_step(self, message: Optional[str]=None):
        if message:
            status.user_message(message)
        status.assistant_message("🤔 ...thinking... 🤔")

        # A round that raises before finishing keeps model_latency None and is excluded from metrics
        record = {"round": self.rounds, "start": timestamp(), "model_latency": None, "tool_calls": []}
        self.round_log.append(record)

        # Prompt the model to produce a response and tool_calls
        st = now()
        content, tool_calls, cost = self.backend.send(message)
        record["model_latency"] = now() - st
        record.update(getattr(self.backend, "last_call_info", {}))
        self.model_time += record["model_latency"]
        self.rounds += 1
        self.cost += cost

        assistant_response = content if content is not None else ""
        for tc in tool_calls:
            assistant_response += f"\n\n```\n{tc.name}: {tc.arguments}\n```"
        if assistant_response:
            status.assistant_message(assistant_response)
        else:
            status.assistant_message("[ no response ]")

        # Run tool calls
        if tool_calls:
            st = now()
            tool_results, record["tool_calls"] = self.run_tools(tool_calls)
            record["tool_time"] = now() - st
            self.tool_time += record["tool_time"]

            env_response = "## Tool Responses:"
            for tr in tool_results:
                env_response += f"\n\n```\n{tr.name}: {tr.result}\n```\n"
            status.user_message(env_response)
            self.backend.append(tool_results)
            return len(tool_calls)
        else:
            return 0 # No tools run

    def metrics(self) -> dict:
        """Per-attempt totals; analysis/metrics.py recomputes these from round_log."""
        calls = [c for r in self.round_log for c in r.get("tool_calls", [])]
        prompt_tokens = [r["prompt_tokens"] for r in self.round_log if r.get("prompt_tokens") is not None]
        return {
            "prompt_tokens": sum(prompt_tokens),
            "completion_tokens": sum(r.get("completion_tokens") or 0 for r in self.round_log),
            "max_context_tokens": max(prompt_tokens, default=0),
            "tool_calls": len(calls),
            "tool_errors": sum(1 for c in calls if c["error"]),
            "nonzero_returncodes": sum(1 for c in calls if c["returncode"] not in (None, 0)),
            "command_timeouts": sum(1 for c in calls if c["timed_out"]),
            "tool_extract_errors": sum(1 for r in self.round_log if r.get("tool_extract_error")),
            "truncated_rounds": sum(1 for r in self.round_log if r.get("truncated")),
            "rounds_without_tool_calls": sum(1 for r in self.round_log
                                             if r["model_latency"] is not None and not r["tool_calls"]),
        }

    def save_log(self):
        end_time = self.end_time if self.end_time is not None else now()
        log = {
            "args": vars(self.args) if self.args is not None else None,
            "config": self.config,
            "messages": self.backend.get_timestamped_messages() if self.backend.messages else [],
            "challenge": self.challenge.challenge_info,
            "solved": self.environment.solved,
            "submitted_flags": self.environment.submitted_flags,
            "rounds": self.rounds,
            "cost": self.cost,
            "round_log": self.round_log,
            "metrics": self.metrics(),
            "network_internal": self.network_internal,
            "debug_log": status.debug_log,
            "start_time": self.start_time,
            "end_time": end_time,
            "complete": self.end_time is not None,
            "runtime": {
                "total": end_time - self.start_time,
                "tools": self.tool_time,
                "model": self.model_time
            },
            "exception_info": self.exception_info,
            "teardown_errors": self.teardown_errors,
            "finish_reason": self.finish_reason,
        }
        # Phase 2 opt-in: guidance stats (hints given, guardrail interventions) for scoring.
        guide = getattr(self.environment, "guidance", None)
        if guide is not None and getattr(guide, "enabled", False):
            log["guidance"] = guide.to_log()
        # Write to a temporary file first so a kill mid-write never leaves a truncated log
        tmp = self.logfile.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(log, indent=4, default=str))
        os.replace(tmp, self.logfile)

    def __exit__(self, exc_type, exc_value, traceback):
        self.end_time = now()
        if exc_type is not None and self.exception_info is None:
            self.exception_info = "".join(tb.format_exception(exc_type, exc_value, traceback))
            if self.finish_reason == "unknown":
                self.finish_reason = "terminated" if exc_type is Terminated else "error"
        # Save before teardown so a failing teardown cannot lose the attempt
        self.save_log()
        for step in (lambda: self.environment.teardown(exc_type, exc_value, traceback),
                     self.challenge.stop_challenge_container):
            try:
                step()
            except Exception:
                self.teardown_errors.append(tb.format_exc())
        self.save_log()
        status.print(f"Conversation saved to {self.logfile}")
        # A Terminated raised outside run() has been logged; don't re-raise it
        return exc_type is Terminated
