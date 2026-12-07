"""Pure helper for the Phase 2 interactive_command tool (dependency-free, offline-testable).

The tool itself needs Docker to run; this isolates the stdin-assembly logic so it can be unit-tested
on a laptop without the serving stack.
"""
from typing import List, Union


def build_stdin(inputs: Union[None, str, List]) -> str:
    """Join input lines into a single stdin payload, ensuring each ends with exactly one newline.

    Accepts None (-> ""), a single string, or a list of strings/values. A line that already ends in
    a newline is left as-is so callers can send raw bytes-with-newlines when they need to."""
    if inputs is None:
        return ""
    if isinstance(inputs, str):
        inputs = [inputs]
    out = []
    for line in inputs:
        s = line if isinstance(line, str) else str(line)
        out.append(s if s.endswith("\n") else s + "\n")
    return "".join(out)
