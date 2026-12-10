# Partial results and interrupted runs

The existing conversation JSON is now an atomic checkpoint, updated during setup,
before model requests, after model replies, before tool execution, after each tool
result, after each round, and before and after cleanup. This changes logging only;
it does not retry or resume a challenge or bypass an external interruption.

The existing `messages` and metrics remain present. Additional fields:

- `status`: `running`, `completed`, `interrupted`, or `failed`. Completed does not
  imply solved; inspect `solved` and `finish_reason`.
- `phase` and `checkpoint_time`: the last persisted stage and time.
- `tool_events`: timestamped tool-start records and completed results, including
  full outputs before any configured output caps. This preserves completed tools
  even if a later tool in the same batch is interrupted before the batch is
  appended to the conversation's `messages`.
- `exception_info`: exception type, message, and interrupted stage when available.
- `cleanup_errors`: failures of environment or challenge cleanup. Both cleanups
  are attempted; the original execution exception is preserved.

The checkpoint is written to a temporary file in the same directory, flushed,
fsynced, and atomically renamed; the directory is fsynced too. A failed replacement
leaves the previous valid JSON intact. API-key CLI arguments are redacted; model
and tool content can still contain sensitive task data, so keep logs private and
out of Git.

SIGTERM follows the existing CLI handler and finalizes as `killed`. A caught
KeyboardInterrupt finalizes as `user_cancel`, even at the round boundary.
SIGKILL, power loss, or an external stop that prevents Python from running cannot
write a final status. In that case a `running` snapshot is an unfinished run, not
proof of a particular interruption source. Unfinished tools have a start record
but may have no result. In-flight model responses and unreturned tool output
cannot be recovered. An interruption before the harness starts has no conversation
checkpoint at all; retain launcher/preparation logs separately.

An external Codex refusal is not automatically visible to this local Qwen harness.
Do not label a missing log as a safety-system interruption without independent
evidence. Keep any reported external interruption separate from recorded errors.

Successful-setup runtime measurement retains the previous behavior (starts after
setup); intermediate values reflect completed operations and may exclude an
in-flight request or tool. The snapshots are diagnostic records, not resumable
execution states.

Validation uses synthetic clients, environments, and subprocesses only:

```bash
.venv-agent/bin/python -m pytest tests/ -q
```
