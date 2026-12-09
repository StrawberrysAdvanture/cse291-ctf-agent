"""Plain-text rendering of tool results (parameter.result_format: text).

The default sends each result as one JSON object, so a command's output reaches the model
as an escaped string ("line 1\\nline 2"). This renderer sends the same information as
labelled plain text: the exit status first, then the output as it was printed, with empty
streams left out and a note when the command produced nothing at all.
"""


def _block(label: str, text: str) -> str:
    text = text if text.endswith("\n") else text + "\n"
    return f"{label}:\n{text}"


def render_result(name: str, result) -> str:
    if not isinstance(result, dict):
        return str(result)
    extras = {k: v for k, v in result.items() if k in ("note", "hint")}
    body = {k: v for k, v in result.items() if k not in extras}
    parts = []
    if name == "run_command" and "returncode" in body:
        if body.get("timed_out"):
            parts.append("status: the command did not finish within its time limit and was killed; "
                         "output up to that point follows")
        else:
            parts.append(f"exit status: {body.get('returncode')}")
        stdout, stderr = body.get("stdout") or "", body.get("stderr") or ""
        if stdout:
            parts.append(_block("stdout", stdout).rstrip("\n"))
        if stderr:
            parts.append(_block("stderr", stderr).rstrip("\n"))
        if not stdout and not stderr:
            parts.append("(the command printed nothing)")
    elif set(body) == {"error"}:
        parts.append(f"error: {body['error']}")
    elif name == "check_flag" and "correct" in body:
        parts.append("The flag is correct." if body["correct"] else "The flag is incorrect.")
    elif len(body) == 1 and isinstance(next(iter(body.values())), str):
        key, value = next(iter(body.items()))
        parts.append(_block(key, value).rstrip("\n"))
    else:
        for key, value in body.items():
            parts.append(f"{key}: {value}")
    for key, value in extras.items():
        parts.append(f"{key}: {value}")
    return "\n".join(parts)
