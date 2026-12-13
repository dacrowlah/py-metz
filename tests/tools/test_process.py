import sys
from pathlib import Path

from tools.process import ToolRun, run_tool


def test_a_missing_executable_gives_code_127(tmp_path: Path) -> None:
    assert run_tool(["no-such-tool-for-py-metz"], tmp_path) == ToolRun(
        code=127, output="no-such-tool-for-py-metz: not found on PATH"
    )


def test_output_is_captured(tmp_path: Path) -> None:
    argv = [sys.executable, "-c", "import sys; sys.stdout.write('ok')"]
    assert run_tool(argv, tmp_path) == ToolRun(code=0, output="ok")


def test_the_exit_status_is_returned(tmp_path: Path) -> None:
    argv = [sys.executable, "-c", "raise SystemExit(3)"]
    assert run_tool(argv, tmp_path) == ToolRun(code=3, output="")


def test_stderr_is_merged_into_output(tmp_path: Path) -> None:
    argv = [sys.executable, "-c", "import sys; sys.stderr.write('bad')"]
    assert run_tool(argv, tmp_path) == ToolRun(code=0, output="bad")


def test_the_environment_is_passed_through(tmp_path: Path) -> None:
    argv = [sys.executable, "-c", "import os; print(os.environ['PY_METZ_PROBE'])"]
    assert run_tool(argv, tmp_path, {"PY_METZ_PROBE": "seen"}) == ToolRun(code=0, output="seen\n")


def test_the_executable_is_found_on_the_path_the_environment_sets(tmp_path: Path) -> None:
    tool = tmp_path / "probe-tool"
    tool.write_text("#!/bin/sh\necho found\n", encoding="utf-8")
    tool.chmod(0o755)
    assert run_tool(["probe-tool"], tmp_path, {"PATH": str(tmp_path)}) == ToolRun(
        code=0, output="found\n"
    )


def test_the_parent_path_is_not_searched_when_the_environment_sets_one(tmp_path: Path) -> None:
    assert run_tool(["sh"], tmp_path, {"PATH": str(tmp_path)}) == ToolRun(
        code=127, output="sh: not found on PATH"
    )
