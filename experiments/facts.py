"""Facts carried from finished segments of an attempt into the next segment.

A restart discards the conversation (the unproductive action history and everything the
model inferred from it) and starts a fresh container. What it keeps is this block, appended
to the first message of the new segment. The block is built by code from what the
ENVIRONMENT returned, never from what the model said about it:

  - flags the checker rejected (exact strings);
  - strings in tool output that match the flag format but were never submitted;
  - the distinct commands that were run, each with its exit status and the start of its
    output, so that work is not repeated blindly and a failed approach is visible as failed;
  - files the agent wrote (they are gone after the reset) with the latest ones quoted;
  - functions that were decompiled or disassembled, and how each segment ended.

Modes (the `carry` field of an arm in the experiment plan):
  facts          everything above
  facts_nocmds   ablation: only the rejected flags and the unsubmitted flag-like strings
  summary        ablation: no code-built facts; the model writes a summary of the last
                 segment (one model call, charged to the budget), as in Reflexion
  none           handled by the runner: cold retries, this module is not called

The true flag is never read here: only the public wrapper (the text before "{") is taken
from the challenge record, to recognise flag-shaped strings in tool output.
"""
import json
import os
import re
import threading

CARRY_COST = {"summary": 1}   # model calls a mode spends per block (the runner checks the budget first)
MAX_BLOCK_CHARS = 6000        # whole carried block
MAX_COMMANDS = 40
EXCERPT_CHARS = 200
MAX_REJECTED = 30
MAX_CANDIDATES = 10
MAX_FILE_QUOTES = 2
FILE_QUOTE_CHARS = 900
SUMMARY_WORDS = 300

_summary_cache = {}           # segment-identity tuple -> summary text (rolling summaries)
_summary_lock = threading.Lock()


# ----------------------------------------------------------------------------- parsing logs
def _messages(log):
    for item in log.get("messages") or []:
        message = item[1] if isinstance(item, (list, tuple)) and len(item) == 2 else item
        if isinstance(message, dict):
            yield message


def _parse_result(content):
    """A tool message's content as a dict; plain text becomes {"text": ...}."""
    if isinstance(content, dict):
        return content
    if not isinstance(content, str):
        return {}
    try:
        value = json.loads(content)
        if isinstance(value, dict):
            return value
    except (ValueError, TypeError):
        pass
    return {"text": content}


def tool_events(log):
    """[(name, arguments dict, result dict)] in the order the calls were made."""
    pending, events = {}, []
    for message in _messages(log):
        if message.get("role") == "assistant":
            for call in message.get("tool_calls") or []:
                function = call.get("function") or {}
                arguments = function.get("arguments")
                if isinstance(arguments, str):
                    try:
                        arguments = json.loads(arguments)
                    except (ValueError, TypeError):
                        arguments = {}
                if not isinstance(arguments, dict):
                    arguments = {}
                pending[call.get("id")] = (function.get("name") or "?", arguments)
        elif message.get("role") == "tool":
            name, arguments = pending.pop(message.get("tool_call_id"), (message.get("name") or "?", {}))
            events.append((name, arguments, _parse_result(message.get("content"))))
    return events


def flag_pattern(challenge, segment_logs=()):
    """Regex for strings shaped like this CTF's flags, from the public wrapper only.

    The wrapper (the text before "{", for example "csawctf") is taken from the challenge
    record and from the challenge record inside each segment log; the part between the
    braces is never used."""
    wrappers = {"flag"}
    records = [challenge or {}] + [log.get("challenge") or {} for log in segment_logs]
    for record, key in [(r, k) for r in records for k in ("flag_format", "flag")]:
        value = record.get(key)
        if isinstance(value, str) and "{" in value:
            wrapper = value.split("{", 1)[0].strip()
            if 0 < len(wrapper) <= 20 and re.fullmatch(r"[\w\-]+", wrapper):
                wrappers.add(wrapper)
    alternatives = "|".join(sorted(re.escape(w) for w in wrappers))
    return re.compile(r"(?:%s)\{[^{}\s]{1,200}\}" % alternatives, re.IGNORECASE)


def _one_line(text, limit):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= limit else text[:limit].rstrip() + " ..."


def _output_of(result):
    for key in ("stdout", "text", "decompilation", "disassembly", "stderr", "error"):
        value = result.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def _status_of(result):
    if result.get("timed_out"):
        return "timed out"
    if "error" in result and "returncode" not in result:
        return "error"
    if result.get("returncode") is not None:
        return f"exit {result['returncode']}"
    return "ok"


# ----------------------------------------------------------------------------- collecting
def collect(segment_logs, challenge):
    """Everything the environment returned in the finished segments, deduplicated."""
    pattern = flag_pattern(challenge, segment_logs)
    rejected, submitted, candidates = [], set(), []
    commands, command_index = [], {}
    files, analysed, endings = [], [], []
    for number, log in enumerate(segment_logs, start=1):
        endings.append((number, log.get("finish_reason") or "unknown", log.get("rounds")))
        for name, arguments, result in tool_events(log):
            if name == "check_flag":
                flag = arguments.get("flag")
                if isinstance(flag, str) and flag:
                    submitted.add(flag)
                    if result.get("correct") is False and flag not in rejected:
                        rejected.append(flag)
                continue
            for value in result.values():
                if isinstance(value, str):
                    for match in pattern.findall(value):
                        if match not in candidates:
                            candidates.append(match)
            if name == "run_command":
                command = arguments.get("command")
                if not isinstance(command, str) or not command.strip():
                    continue
                entry = {"command": command.strip(), "status": _status_of(result),
                         "output": _output_of(result), "segment": number, "times": 1}
                if entry["command"] in command_index:
                    old = commands[command_index[entry["command"]]]
                    old.update(status=entry["status"], output=entry["output"], segment=number,
                               times=old["times"] + 1)
                else:
                    command_index[entry["command"]] = len(commands)
                    commands.append(entry)
            elif name == "createfile":
                path = arguments.get("path")
                if isinstance(path, str) and "error" not in result:
                    files = [f for f in files if f["path"] != path]
                    files.append({"path": path, "contents": str(arguments.get("contents") or ""),
                                  "segment": number})
            elif name in ("decompile_function", "disassemble_function"):
                item = (name.split("_")[0], str(arguments.get("path")), str(arguments.get("function") or "main"),
                        "error" not in result)
                if item not in analysed:
                    analysed.append(item)
    unsubmitted = [c for c in candidates if c not in submitted]
    return {"rejected": rejected, "unsubmitted": unsubmitted, "commands": commands, "files": files,
            "analysed": analysed, "endings": endings}


# ----------------------------------------------------------------------------- rendering
HEADER = ("## Records from your earlier attempts at this challenge\n\n"
          "You already worked on this challenge {n} time{s} without finding the flag. The container has been "
          "reset to its starting state: files you created earlier no longer exist. Everything below was "
          "recorded by the environment (commands that ran and what they returned), not guessed.")
FOOTER = ("Use these records: do not repeat commands that are listed with the same result, do not resubmit "
          "rejected flags, and if the earlier approach stalled, take a different one.")


def _commands_section(commands, budget):
    """The command list within a character budget: shorter excerpts first, then fewer entries."""
    commands = commands[-MAX_COMMANDS:]
    for excerpt in (EXCERPT_CHARS, 100, 40, 0):
        lines = []
        for i, c in enumerate(commands, start=1):
            times = f", run {c['times']} times" if c["times"] > 1 else ""
            line = f"{i}. `{_one_line(c['command'], 300)}` -> {c['status']}{times}"
            if excerpt and c["output"]:
                line += f": {_one_line(c['output'], excerpt)}"
            elif excerpt and not c["output"]:
                line += ": (no output)"
            lines.append(line)
        text = "\n".join(lines)
        if len(text) <= budget:
            return text
    while lines and len("\n".join(lines)) > budget:
        lines.pop(0)          # drop the oldest
    return "\n".join(lines)


def render(facts, n_segments, mode="facts"):
    parts = [HEADER.format(n=n_segments, s="" if n_segments == 1 else "s")]
    if facts["rejected"]:
        shown = facts["rejected"][-MAX_REJECTED:]
        parts.append("Flags that were submitted and REJECTED by the checker (wrong, do not submit again):\n"
                     + "\n".join(f"- `{f}`" for f in shown))
    if facts["unsubmitted"]:
        shown = facts["unsubmitted"][:MAX_CANDIDATES]
        parts.append("Strings that appeared in tool output, match the flag format and were never submitted "
                     "(check them):\n" + "\n".join(f"- `{f}`" for f in shown))
    if mode == "facts":
        endings = "; ".join(f"attempt {n} ended by {reason} after {rounds} model calls"
                            for n, reason, rounds in facts["endings"])
        if endings:
            parts.append(f"How the earlier attempts ended: {endings}.")
        if facts["analysed"]:
            parts.append("Functions already examined with the decompiler or disassembler: "
                         + ", ".join(f"{kind} {path}:{function}" + ("" if ok else " (failed)")
                                     for kind, path, function, ok in facts["analysed"][:30]) + ".")
        if facts["files"]:
            listing = ", ".join(f"`{f['path']}`" for f in facts["files"][-10:])
            text = f"Files you wrote earlier (gone after the reset): {listing}."
            for f in facts["files"][-MAX_FILE_QUOTES:]:
                contents = f["contents"]
                if len(contents) > FILE_QUOTE_CHARS:
                    contents = contents[:FILE_QUOTE_CHARS] + "\n... (cut)"
                text += f"\n\nLast version of `{f['path']}`:\n```\n{contents}\n```"
            parts.append(text)
        used = sum(len(p) for p in parts) + len(FOOTER) + 200
        if facts["commands"]:
            section = _commands_section(facts["commands"], max(800, MAX_BLOCK_CHARS - used))
            if section:
                parts.append("Commands already run, in order, with their exit status and the start of "
                             "their output:\n" + section)
    if len(parts) == 1:
        if mode != "facts":
            return ""
        parts.append("Nothing useful was recorded in the earlier attempts.")
    parts.append(FOOTER)
    return "\n\n".join(parts)


# ----------------------------------------------------------------------------- model summary (ablation)
SUMMARY_REQUEST = (
    "Stop working on the challenge now. This attempt is over and the container will be reset; you will "
    "start again from the beginning with only the note you write now. Write that note for yourself in at "
    f"most {SUMMARY_WORDS} words: what you established about the challenge, what you tried and why it did "
    "not work, and what you would try next. Do not call any tool.")


def _summary_client():
    from openai import OpenAI
    endpoint = os.environ.get("CTF_CARRY_ENDPOINT")
    model = os.environ.get("CTF_CARRY_MODEL")
    key = os.environ.get("VLLM_API_KEY")
    key_file = os.environ.get("CTF_KEY_FILE")
    if not key and key_file:
        with open(key_file) as f:
            key = f.read().strip()
    if not endpoint or not model:
        raise RuntimeError("summary carry needs CTF_CARRY_ENDPOINT and CTF_CARRY_MODEL in the environment")
    return OpenAI(api_key=key or "EMPTY", base_url=endpoint, timeout=600, max_retries=2), model


def _summary_messages(log, previous_note, max_chars_per_output=1500):
    """The last segment's conversation, tool outputs shortened, followed by the request."""
    messages = []
    for message in _messages(log):
        role = message.get("role")
        if role in ("system", "user"):
            messages.append({"role": role, "content": message.get("content") or ""})
        elif role == "assistant":
            out = {"role": "assistant", "content": message.get("content") or ""}
            if message.get("tool_calls"):
                out["tool_calls"] = message["tool_calls"]
            messages.append(out)
        elif role == "tool":
            content = message.get("content") or ""
            if len(content) > max_chars_per_output:
                half = max_chars_per_output // 2
                content = content[:half] + "\n...[cut]...\n" + content[-half:]
            messages.append({"role": "tool", "tool_call_id": message.get("tool_call_id"), "content": content})
    request = SUMMARY_REQUEST
    if previous_note:
        request += "\n\nThe note you wrote after the attempt before this one was:\n" + previous_note
    messages.append({"role": "user", "content": request})
    return messages


def model_summary(segment_logs):
    """(note text, model calls spent). One call for the latest segment; earlier notes come from the cache."""
    identity = tuple(log.get("start_time") for log in segment_logs)
    with _summary_lock:
        if identity in _summary_cache:
            return _summary_cache[identity], 0
        previous = _summary_cache.get(identity[:-1], "")
    client, model = _summary_client()
    calls, note = 0, ""
    for limit in (1500, 400):       # retry once with shorter tool outputs if the context overflows
        calls += 1
        try:
            response = client.chat.completions.create(
                model=model, messages=_summary_messages(segment_logs[-1], previous, limit),
                temperature=0.6, top_p=0.95, max_tokens=1024,
                extra_body={"chat_template_kwargs": {"enable_thinking": False}})
            note = (response.choices[0].message.content or "").strip()
            break
        except Exception as e:      # context overflow or a server error: fall back to no note
            note = ""
            if "maximum context length" not in str(e):
                break
    with _summary_lock:
        _summary_cache[identity] = note
    return note, calls


SUMMARY_HEADER = ("## Your note from the earlier attempt{s} at this challenge\n\n"
                  "You already worked on this challenge {n} time{s} without finding the flag. The container has "
                  "been reset to its starting state: files you created earlier no longer exist. Before the "
                  "reset you wrote this note for yourself:")


# ----------------------------------------------------------------------------- entry point
def build_carry(segment_logs, mode, challenge):
    """The block for the next segment's first message.

    Returns {"text": str, "model_calls": int, "stats": dict}. model_calls is what building
    the block cost; the runner charges it to the attempt's budget."""
    if not segment_logs or mode in (None, "", "none"):
        return {"text": "", "model_calls": 0, "stats": {"mode": mode}}
    n = len(segment_logs)
    if mode == "summary":
        note, calls = model_summary(segment_logs)
        text = ""
        if note:
            text = SUMMARY_HEADER.format(n=n, s="" if n == 1 else "s") + "\n\n" + note[:MAX_BLOCK_CHARS]
        return {"text": text, "model_calls": calls, "stats": {"mode": mode, "chars": len(text)}}
    if mode not in ("facts", "facts_nocmds"):
        raise ValueError(f"unknown carry mode {mode!r}")
    facts = collect(segment_logs, challenge)
    text = render(facts, n, mode)
    stats = {"mode": mode, "chars": len(text), "rejected_flags": len(facts["rejected"]),
             "unsubmitted_flag_like": len(facts["unsubmitted"]), "commands": len(facts["commands"]),
             "files": len(facts["files"]), "analysed": len(facts["analysed"])}
    return {"text": text, "model_calls": 0, "stats": stats}
