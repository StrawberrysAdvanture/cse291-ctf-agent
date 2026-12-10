"""Offline tests for the Phase 2 scripting / symbolic levers.

tools.py and environment.py have box-only import side effects (tool_def_generator, docker, nyuctf),
so we extract the pure pieces via AST and exercise them in isolation:
  * the cumulative PHASE2_TOOLSETS map (environment.py)
  * RunScript._INTERP language mapping (tools.py)
  * SymbolicSolve._spec target parsing (tools.py)
  * the angr harness template -> that it compiles to valid Python after substitution, for every
    combination of (address|string) target and (stdin|argv) input, with and without an avoid target.
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "llm_ctf" / "tools" / "tools.py"
ENV = ROOT / "llm_ctf" / "environment.py"


def _module_const(path, name):
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def _class_const(path, cls, name):
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.ClassDef) and node.name == cls:
            for item in node.body:
                if isinstance(item, ast.Assign) and any(
                        isinstance(t, ast.Name) and t.id == name for t in item.targets):
                    return ast.literal_eval(item.value)
    raise KeyError(f"{cls}.{name}")


def _class_staticmethod(path, cls, name):
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.ClassDef) and node.name == cls:
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name == name:
                    item.decorator_list = []  # drop @staticmethod
                    ns = {"re": re}
                    exec(compile(ast.Module(body=[item], type_ignores=[]), str(path), "exec"), ns)
                    return ns[name]
    raise KeyError(f"{cls}.{name}")


PHASE2_TOOLSETS = _module_const(ENV, "PHASE2_TOOLSETS")
INTERP = _class_const(TOOLS, "RunScript", "_INTERP")
HARNESS = _module_const(TOOLS, "_ANGR_HARNESS")
spec = _class_staticmethod(TOOLS, "SymbolicSolve", "_spec")


# --- cumulative toolset gating -------------------------------------------------------------------

def test_phase2_toolset_unchanged():
    # The combined_awq baseline uses "phase2": must stay interactive_command-only.
    assert PHASE2_TOOLSETS["phase2"] == {"interactive_command"}


def test_toolsets_are_cumulative():
    assert PHASE2_TOOLSETS["phase2"] < PHASE2_TOOLSETS["phase2script"] < PHASE2_TOOLSETS["phase2symbolic"]
    assert "run_script" in PHASE2_TOOLSETS["phase2script"]
    assert "run_script" not in PHASE2_TOOLSETS["phase2"]
    assert "symbolic_solve" in PHASE2_TOOLSETS["phase2symbolic"]
    assert "symbolic_solve" not in PHASE2_TOOLSETS["phase2script"]


# --- run_script language mapping ----------------------------------------------------------------

def test_interp_mapping():
    assert INTERP["python3"] == ("python3", "py")
    assert INTERP["python"] == ("python3", "py")
    assert INTERP["bash"] == ("bash", "sh")
    assert INTERP["sh"] == ("sh", "sh")


# --- symbolic_solve target parsing --------------------------------------------------------------

def test_spec_hex_address_to_int():
    assert spec("0x4011ff") == 0x4011ff
    assert spec("0x401000") == 4198400


def test_spec_substring_kept_as_string():
    assert spec("Correct") == "Correct"
    assert spec("flag{") == "flag{"


def test_spec_none_passthrough():
    assert spec(None) is None


def test_spec_decimalish_is_not_an_address():
    # No 0x prefix -> treated as a stdout substring, not an address.
    assert spec("1234") == "1234"


# --- angr harness compiles after substitution ---------------------------------------------------

def _build(path="ctf_files/chal", stdin_len=0, argv_len=0, find="Correct", avoid=None):
    return (HARNESS
            .replace("__RAW__", repr(str(path)))
            .replace("__STDIN_LEN__", repr(int(stdin_len)))
            .replace("__ARGV_LEN__", repr(int(argv_len)))
            .replace("__FIND__", repr(spec(find)))
            .replace("__AVOID__", repr(spec(avoid))))


def test_harness_has_no_unsubstituted_placeholders():
    src = _build(stdin_len=32, find="0x4011ff", avoid="Wrong")
    assert "__RAW__" not in src and "__FIND__" not in src and "__AVOID__" not in src
    assert "__STDIN_LEN__" not in src and "__ARGV_LEN__" not in src


def test_harness_compiles_for_all_combos():
    combos = [
        dict(stdin_len=32, find="Correct", avoid=None),
        dict(stdin_len=16, find="0x4011ff", avoid="Wrong"),
        dict(argv_len=20, find="flag{", avoid=None),
        dict(argv_len=8, find="0x401337", avoid="0x401000"),
    ]
    for c in combos:
        src = _build(**c)
        compile(src, "<harness>", "exec")  # raises SyntaxError if the template is malformed


def test_harness_injects_expected_literals():
    src = _build(stdin_len=32, find="0x4011ff", avoid="Wrong")
    assert "4198911" in src          # 0x4011ff as an int literal
    assert "'Wrong'" in src          # avoid substring as a quoted string
    assert "'ctf_files/chal'" in src
    assert "__ANGR_RESULT__" in src  # sentinel the tool parses back out
