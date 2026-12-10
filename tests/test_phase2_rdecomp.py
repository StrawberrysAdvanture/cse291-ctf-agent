"""Offline tests for the Phase 2 robust-decompile fallback (parameter.robust_decompile).

tools.py has box-only import side effects (tool_def_generator, docker, etc.), so we
extract just the two pure helpers via AST and exercise them in isolation.
"""
import ast
import json
import re
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "llm_ctf" / "tools" / "tools.py"


def _load(*names):
    tree = ast.parse(TOOLS.read_text())
    ns = {"re": re, "json": json}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(compile(ast.Module(body=[node], type_ignores=[]), str(TOOLS), "exec"), ns)
    return tuple(ns[n] for n in names)


find_function, available_functions_fallback = _load("find_function", "available_functions_fallback")

# Synthetic Ghidra JSON for a stripped binary: no `main` symbol, auto-named FUN_<addr>.
DIS = {
    "functions": {
        "entry": "void entry(void){...}",
        "FUN_00101189": "undefined8 FUN_00101189(void){...}",
        "FUN_001012aa": "void FUN_001012aa(void){...}",
        "printf": "<thunk>",
    },
    "addresses": {
        "00101060": "entry",
        "00101189": "FUN_00101189",
        "001012aa": "FUN_001012aa",
    },
}


def test_exact_name_match():
    assert find_function(DIS, "FUN_00101189").startswith("undefined8")


def test_main_falls_back_to_entry_when_stripped():
    # No `main`/`_start`/`invoke_main` symbol -> resolve to Ghidra's `entry`.
    assert find_function(DIS, "main") == DIS["functions"]["entry"]


def test_resolve_by_bare_address():
    assert find_function(DIS, "00101189") == DIS["functions"]["FUN_00101189"]


def test_resolve_by_0x_address_with_stripped_zeros():
    assert find_function(DIS, "0x101189") == DIS["functions"]["FUN_00101189"]


def test_resolve_radare2_fcn_name():
    assert find_function(DIS, "fcn.001012aa") == DIS["functions"]["FUN_001012aa"]


def test_absent_function_returns_none():
    assert find_function(DIS, "totally_absent") is None


def test_fallback_lists_functions_with_addresses():
    out = available_functions_fallback(DIS, "main", "decompile")
    assert out["available_count"] == 4
    joined = "\n".join(out["available_functions"])
    assert "FUN_00101189 @ 00101189" in joined
    assert "entry @ 00101060" in joined
    assert "decompile_function" in out["hint"]
    assert "stripped" in out["reason"].lower()
    # it's an error payload, not a decompilation
    assert "decompilation" not in out and out["error"].startswith("Function 'main'")


def test_fallback_truncates_long_lists():
    big = {"functions": {f"FUN_{i:08x}": "x" for i in range(200)}, "addresses": {}}
    out = available_functions_fallback(big, "main", "disassemble", limit=80)
    assert len(out["available_functions"]) == 80
    assert out["available_count"] == 200
    assert "+120 more" in out["hint"]
    assert "disassemble_function" in out["hint"]
