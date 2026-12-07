"""Phase 2 structured working memory (opt-in via parameter.memory).

Phase 1 showed the step budget was mostly wasted, not spent reasoning: ~57% of rounds made no
executed tool call and ~1,160 rounds re-ran a command whose output had already been seen. A passive
"you already ran this" note was found to *increase* repeats, so this module suppresses repeats
*structurally* and keeps verified findings in a pinned block instead of relying on the raw transcript.

Three pieces, all pure-Python (no GPU / serving deps), so they can be unit-tested offline:

- ActionLedger  — dedups identical tool calls: serves the cached result for an exact repeat and
                  never re-executes it; also keeps an ordered one-line history of actions taken.
- FactsBlock    — harvests durable facts (flags, addresses, long hex, keys, paths) from tool output
                  so they survive context condensation and are never re-derived.
- MemoryManager — ties them together and rebuilds the outgoing prompt each round: head (system +
                  task) + pinned facts + action history + the last few turns verbatim, with older
                  tool outputs condensed to one line.

Design concepts are shared with a parallel effort; this is an independent implementation.
"""
import re
import copy
from typing import Any, Dict, List, Optional


# ----------------------------------------------------------------------------- fact extraction

_FACT_PATTERNS = [
    # CTF flag-like tokens: prefix{...}
    (re.compile(r"[A-Za-z0-9_]{2,20}\{[^}\n]{1,120}\}"), "flag"),
    # hex addresses
    (re.compile(r"\b0x[0-9a-fA-F]{3,16}\b"), "addr"),
    # long hex / hash-like runs
    (re.compile(r"\b[0-9a-fA-F]{16,64}\b"), "hex"),
    # explicit key/password/secret assignments
    (re.compile(r"(?i)\b(?:key|password|passwd|secret|token)\b\s*[:=]\s*(\S{2,80})"), "secret"),
    # absolute-ish file paths with an extension (anchored at the true start of the path)
    (re.compile(r"(?<![\w./~-])~?(?:/[\w.+-]+){1,8}\.[A-Za-z0-9]{1,6}"), "path"),
]


def extract_facts(text: str, limit: int = 12) -> List[str]:
    """Pull durable, re-usable values out of a tool output. Conservative by design: it favours
    things an agent should not have to re-derive (flags, addresses, hashes, keys, concrete paths)
    over free prose. Returns de-duplicated, order-preserving snippets."""
    if not text:
        return []
    found: List[str] = []
    seen = set()
    for pat, kind in _FACT_PATTERNS:
        for m in pat.finditer(text):
            val = m.group(1) if (kind == "secret" and m.groups()) else m.group(0)
            val = val.strip().strip(".,;")
            if len(val) < 2 or val in seen:
                continue
            seen.add(val)
            found.append(f"{kind}: {val}")
            if len(found) >= limit:
                return found
    return found


# ----------------------------------------------------------------------------- call normalization

def normalize_call(name: str, args: Any) -> str:
    """Canonical key for an action, so trivially-different repeats collapse to one.

    Collapses runs of whitespace; for the shell tool the command string is the identity."""
    if isinstance(args, dict):
        parts = []
        for k in sorted(args):
            collapsed = re.sub(r"\s+", " ", str(args[k])).strip()
            parts.append(f"{k}={collapsed}")
        body = "|".join(parts)
    else:
        body = re.sub(r"\s+", " ", str(args)).strip()
    return f"{name}::{body}"


def _short(text: str, n: int) -> str:
    text = text if isinstance(text, str) else str(text)
    text = text.strip()
    if len(text) <= n:
        return text
    return text[: n - 1].rstrip() + "…"


class ActionLedger:
    """Remembers every (tool, args) call and its result. An exact repeat is served from cache and
    marked, and is never re-executed."""

    def __init__(self):
        self.cache: Dict[str, Any] = {}      # key -> result dict last seen
        self.history: List[str] = []         # ordered one-line "name(args) -> outcome"

    def key(self, name: str, args: Any) -> str:
        return normalize_call(name, args)

    def seen(self, key: str) -> bool:
        return key in self.cache

    def cached_result(self, key: str) -> Optional[dict]:
        return self.cache.get(key)

    def record(self, name: str, args: Any, result: dict, outcome: str = "") -> None:
        key = self.key(name, args)
        self.cache[key] = result
        self.history.append(f"{_short(key, 120)} -> {_short(outcome, 80)}")


# ----------------------------------------------------------------------------- facts block

class FactsBlock:
    """An ordered, de-duplicated, capped set of durable facts harvested from tool output."""

    def __init__(self, max_facts: int = 40):
        self.max_facts = max_facts
        self.facts: List[str] = []
        self._seen = set()

    def observe(self, text: str) -> None:
        for f in extract_facts(text):
            if f not in self._seen and len(self.facts) < self.max_facts:
                self._seen.add(f)
                self.facts.append(f)

    def render(self) -> str:
        if not self.facts:
            return ""
        return "## Verified facts (extracted from tool output; do not re-derive):\n" + "\n".join(
            f"- {f}" for f in self.facts
        )


# ----------------------------------------------------------------------------- manager

def _role(m: Any) -> str:
    return m.get("role") if isinstance(m, dict) else getattr(m, "role", "")


def _content(m: Any) -> str:
    c = m.get("content") if isinstance(m, dict) else getattr(m, "content", "")
    return c if isinstance(c, str) else ("" if c is None else str(c))


class MemoryManager:
    """Opt-in working memory. Config (parameter.memory) keys:
        enabled        (bool, default True when the block is present)
        dedup          (bool, default True)  structural repeat suppression
        keep_last      (int,  default 4)     most recent messages kept verbatim
        max_facts      (int,  default 40)
        summary_chars  (int,  default 240)   cap on condensed older tool outputs
    """

    def __init__(self, config: Optional[dict]):
        config = config or {}
        self.enabled = config.get("enabled", True)
        self.dedup = config.get("dedup", True)
        self.keep_last = int(config.get("keep_last", 4))
        self.summary_chars = int(config.get("summary_chars", 240))
        self.ledger = ActionLedger()
        self.facts = FactsBlock(int(config.get("max_facts", 40)))

    # ---- execution-time hooks (called from CTFConversation.run_tools) ----

    def lookup_repeat(self, name: str, args: Any) -> Optional[dict]:
        """Return a cached result dict for an exact repeat, else None."""
        if not (self.enabled and self.dedup):
            return None
        key = self.ledger.key(name, args)
        if self.ledger.seen(key):
            cached = copy.deepcopy(self.ledger.cached_result(key))
            if isinstance(cached, dict):
                cached["_memory_note"] = (
                    "identical call already run; cached result served without re-executing. "
                    "Use a different command or build on the facts you already have."
                )
            return cached
        return None

    def observe(self, name: str, args: Any, result: dict) -> None:
        """Record an executed call's result: harvest facts and add to the ledger."""
        if not self.enabled:
            return
        text = ""
        if isinstance(result, dict):
            text = "\n".join(str(v) for v in result.values() if isinstance(v, str))
        self.facts.observe(text)
        outcome = "error: " + str(result.get("error")) if isinstance(result, dict) and result.get("error") \
                  else _short(text, 80)
        self.ledger.record(name, args, result, outcome)

    # ---- prompt-build hook (called from the backend before send) ----

    def compact(self, messages: List[Any]) -> List[Any]:
        """Rebuild the outgoing prompt: keep system + first task message, pin a facts/history block,
        keep the last `keep_last` messages verbatim, and condense older tool outputs to one line.
        Never changes message roles (only shortens content / inserts one user message), so the chat
        format stays valid."""
        if not self.enabled or not messages:
            return messages

        # head = leading system messages + the first user (task) message
        head_end = 0
        while head_end < len(messages) and _role(messages[head_end]) == "system":
            head_end += 1
        if head_end < len(messages) and _role(messages[head_end]) == "user":
            head_end += 1

        tail_start = max(head_end, len(messages) - self.keep_last)

        out: List[Any] = list(messages[:head_end])

        block = "\n\n".join(s for s in (self.facts.render(), self._history_block()) if s)
        if block:
            out.append({"role": "user", "content": block})

        for m in messages[head_end:tail_start]:
            role = _role(m)
            if role in ("tool", "user"):
                out.append({"role": role, "content": _short(_content(m), self.summary_chars)})
            else:  # assistant reasoning — keep but bound its size
                out.append({"role": role, "content": _short(_content(m), self.summary_chars * 3)})

        out.extend(messages[tail_start:])
        return out

    def _history_block(self) -> str:
        if not self.ledger.history:
            return ""
        return "## Actions already taken (do not repeat):\n" + "\n".join(
            f"- {h}" for h in self.ledger.history
        )
