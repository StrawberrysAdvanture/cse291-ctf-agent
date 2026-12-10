"""Offline tests for the Phase 2 combined-levers config (no GPU / no serving deps needed).

Covers the three pieces that are pure data/templates and can be checked on a laptop:
  * the auto-recon block formatter (llm_ctf.recon.format_recon_block),
  * the phase2b prompt set (category playbooks override default, everything else falls back),
  * the combined config (experiments/phase2/qwen_phase2_combined.yaml) lever flags.

The fp16 serving switch, max_tokens and pass@k are exercised only on the GPU box; here we just
assert the config records them so a run cannot silently drop a lever.

Run:  python tests/test_phase2_combined.py
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from llm_ctf.recon import format_recon_block, RECON_SCRIPT

try:
    import yaml
except ImportError:
    yaml = None

try:
    from jinja2 import Environment, FileSystemLoader
except ImportError:
    Environment = None

PROMPT_SET = "phase2b"
DEFAULT_SET = "default"
TEMPLATES = REPO / "llm_ctf/prompts/templates"


def _fallback_env():
    """Mirror llm_ctf.prompts.prompts.FallbackLoader's behavior (look in phase2b first, then fall
    back to default) with a FileSystemLoader search-path list, so the test needs no serving deps
    (importing the real package pulls in nyuctf). A list loader tries each root in order."""
    return Environment(
        loader=FileSystemLoader([str(TEMPLATES / PROMPT_SET), str(TEMPLATES / DEFAULT_SET)]),
        autoescape=False,
    )


def test_format_recon_empty_is_blank():
    assert format_recon_block("") == ""
    assert format_recon_block(None) == ""
    assert format_recon_block("   \n  ") == ""


def test_format_recon_wraps_and_labels():
    block = format_recon_block("### vuln\nELF 64-bit\n[checksec] NX enabled")
    assert block.startswith("Automated static triage"), block
    assert "```" in block
    assert "NX enabled" in block


def test_format_recon_truncates():
    big = "A" * 10000
    block = format_recon_block(big, max_chars=4000)
    assert "...[recon truncated]..." in block
    # bounded to roughly max_chars of payload plus the fixed wrapper/marker
    assert len(block) < 4000 + 400


def test_recon_script_is_read_only_triage():
    # Guard against the script growing a side effect: no network and no destructive ops.
    # (stderr redirects like 2>/dev/null / 2>&1 are fine; we only ban network + mutation verbs.)
    for banned in ("curl", "wget", "nc ", "rm ", "git ", "ssh ", "pip ", "dd "):
        assert banned not in RECON_SCRIPT, f"recon script should not contain {banned!r}"
    # The only redirects allowed are discarding stderr; never a redirect to a real path.
    assert ">/dev/null" in RECON_SCRIPT or "2>/dev/null" in RECON_SCRIPT
    assert ">/home" not in RECON_SCRIPT and "> ~" not in RECON_SCRIPT
    for expected in ("file", "strings", "checksec", "ctf_files"):
        assert expected in RECON_SCRIPT, f"recon script missing {expected!r}"


def test_phase2b_overrides_each_category():
    if Environment is None:
        print("note: jinja2 not installed; prompt-set assertions skipped")
        return
    env = _fallback_env()
    # Every category the eval sets use must have a phase2b playbook mentioning check_flag.
    for cat in ("rev", "crypto", "pwn", "forensics", "web", "misc"):
        body = env.get_template(f"category/{cat}.md.jinja2").render()
        assert "check_flag" in body, f"{cat} playbook does not mention check_flag"
    # Category-specific signal: rev points at decompilation, pwn/crypto at the interactive tool.
    assert "decompile_function" in env.get_template("category/rev.md.jinja2").render()
    assert "interactive_command" in env.get_template("category/pwn.md.jinja2").render()


def test_phase2b_falls_back_to_default():
    if Environment is None:
        return
    env = _fallback_env()
    # keep_going has no phase2b override, so the loader must serve the default template.
    default_src = (REPO / "llm_ctf/prompts/templates/default/keep_going.md.jinja2").read_text()
    rendered = env.get_template("keep_going.md.jinja2").render()
    assert rendered.strip() == default_src.strip(), "keep_going should fall back to default"
    # And there is deliberately no phase2b copy of it.
    assert not (REPO / f"llm_ctf/prompts/templates/{PROMPT_SET}/keep_going.md.jinja2").exists()


def test_combined_config_has_all_levers():
    if yaml is None:
        print("note: pyyaml not installed; config assertions skipped")
        return
    cfg = yaml.safe_load((REPO / "experiments/phase2/qwen_phase2_combined.yaml").read_text())
    p = cfg["parameter"]
    # Tier 2 (new) + inherited C levers all present
    assert p["prompt_set"] == "phase2b"
    assert p["auto_recon"] is True
    assert p["lenient_tool_parsing"] is True
    assert p["toolset"] == "phase2"
    assert p["memory"]["enabled"] is True
    # Tier 1b: raised reasoning cap
    assert cfg["sampling"]["max_tokens"] == 3072
    # Tier 1a: unquantized weights, served model name unchanged so parameter.model still matches
    ms = cfg["model_server"]
    assert ms["quantization"] == "none"
    assert ms["hf_repo"] == "Qwen/Qwen2.5-7B-Instruct"
    assert p["model"] == "Qwen/Qwen2.5-7B-Instruct"


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {t.__name__}: {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
