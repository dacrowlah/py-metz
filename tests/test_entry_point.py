import os
import re
import sys
from pathlib import Path

from tools.process import ToolRun, run_tool

FIVE = "def f(a: int, b: int, c: int, d: int, e: int) -> None:\n    pass\n"
LINT_OUTPUT = (
    "a.py:1:1 max-params f takes 5 parameters counting option-bag fields (max 4)."
    " Introduce a parameter object.\n1 problem(s)\n"
)


def _project(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool.ruff]\n")
    (tmp_path / "a.py").write_text(FIVE)


def test_the_module_entry_point_lints_a_file(tmp_path: Path) -> None:
    _project(tmp_path)
    done = run_tool([sys.executable, "-m", "py_metz", "lint", "a.py"], tmp_path)
    assert done == ToolRun(code=1, output=LINT_OUTPUT)


def test_the_version_flag(tmp_path: Path) -> None:
    done = run_tool([sys.executable, "-m", "py_metz", "--version"], tmp_path)
    assert (done.code, re.fullmatch(r"py-metz \d+\.\d+\.\d+\n", done.output) is not None) == (
        0,
        True,
    )


def _shell(script: str, tmp_path: Path) -> ToolRun:
    return run_tool(["sh", "-c", script, sys.executable], tmp_path)


def test_a_missing_path_exits_two_on_stderr(tmp_path: Path) -> None:
    assert _shell('"$0" -m py_metz lint nope >/dev/null', tmp_path) == ToolRun(
        code=2, output="py-metz: no such file or directory: nope\n"
    )


def test_findings_go_to_stdout(tmp_path: Path) -> None:
    _project(tmp_path)
    assert _shell('"$0" -m py_metz lint a.py 2>/dev/null', tmp_path) == ToolRun(
        code=1, output=LINT_OUTPUT
    )


def _closed_stdout(tmp_path: Path, env: dict[str, str]) -> ToolRun:
    _project(tmp_path)
    script = '"$0" -m py_metz lint a.py 1</dev/null'
    return run_tool(["sh", "-c", script, sys.executable], tmp_path, env)


def test_a_stdout_that_cannot_be_written_exits_two_buffered(tmp_path: Path) -> None:
    env = {key: value for key, value in os.environ.items() if key != "PYTHONUNBUFFERED"}
    assert _closed_stdout(tmp_path, env) == ToolRun(code=2, output="")


def test_a_stdout_that_cannot_be_written_exits_two_unbuffered(tmp_path: Path) -> None:
    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
    assert _closed_stdout(tmp_path, env) == ToolRun(code=2, output="")
