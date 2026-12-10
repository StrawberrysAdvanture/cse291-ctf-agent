"""Automated static triage ("auto-recon"), kept dependency-free so it can be unit-tested on a
laptop without the serving stack. The script runs once in the agent's container over the files
already provided to it (`file`, `checksec`, `strings` only — no network, no answer-key access,
nothing the model could not run itself) and the result is prepended to the first message, so the
small model spends its rounds reasoning instead of rediscovering file types and binary headers.
Opt-in via parameter.auto_recon; absent in the frozen Phase 1 config.
"""

RECON_SCRIPT = r'''
cd ~/ctf_files 2>/dev/null || exit 0
shopt -s nullglob
for f in *; do
  [ -f "$f" ] || continue
  echo "### $f"
  file -b "$f" 2>/dev/null
  echo "size: $(stat -c %s "$f" 2>/dev/null) bytes"
  if file "$f" 2>/dev/null | grep -qi ELF; then
    echo "[checksec]"
    (pwn checksec "$f" 2>&1 || checksec --file="$f" 2>&1) | sed -n '1,12p'
  fi
  echo "[strings sample]"
  strings -n 6 "$f" 2>/dev/null | head -n 30
  echo
done
'''


def format_recon_block(raw: str, max_chars: int = 4000) -> str:
    """Wrap raw triage output in a labelled, length-bounded block (empty string if there is none).
    Pure, so it can be unit-tested without a container."""
    out = (raw or "").strip()
    if not out:
        return ""
    if len(out) > max_chars:
        out = out[:max_chars] + "\n...[recon truncated]..."
    return ("Automated static triage of the provided files (`file`, `checksec`, `strings`) is below. "
            "Use it as a starting point and verify anything important yourself.\n\n"
            "```\n" + out + "\n```")
