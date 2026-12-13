import contextlib
import io
from collections.abc import Callable
from functools import partial
from pathlib import Path

import pytest
from tools.check_duplicates import run_here as duplicates_run
from tools.check_test_count import SuiteResult, read_junit
from tools.check_test_count import main as count_main
from tools.check_toolchain import main as toolchain_main
from tools.files import read_utf8
from tools.preflight import main as preflight_main
from tools.preflight import run_here as preflight_run
from tools.process import ToolRun
from tools.prove_gates.runner import plant_env

from tests.support.architecture.files import ROOT

JUNIT = (
    '<testsuites><testsuite tests="4" failures="0" errors="0">'
    '<testcase classname="t" name="a"/></testsuite></testsuites>'
)
BELOW = "test count: 4 tests ran, below the floor of 9 in tools/test-floor.json\n"


def _called(main: Callable[[], int], cwd: Path) -> tuple[int, str]:
    out = io.StringIO()
    with contextlib.chdir(cwd), contextlib.redirect_stdout(out):
        code = main()
    return code, out.getvalue()


def _counted(tmp_path: Path, floor: int) -> Path:
    (tmp_path / ".preflight").mkdir()
    (tmp_path / "tools").mkdir()
    (tmp_path / ".preflight" / "pytest.xml").write_text(JUNIT, encoding="utf-8")
    (tmp_path / "tools" / "test-floor.json").write_text(f'{{"floor": {floor}}}\n', encoding="utf-8")
    (tmp_path / "tools" / "test-skips.json").write_text("{}\n", encoding="utf-8")
    return tmp_path


def _toolchain(tmp_path: Path, pyproject: str) -> Path:
    (tmp_path / ".python-version").write_text("3.13\n", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    (tmp_path / "uv.lock").write_bytes((ROOT / "uv.lock").read_bytes())
    return tmp_path


def test_read_utf8_decodes_non_ascii_text(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_bytes(b"caf\xc3\xa9 \xe2\x82\xac")
    assert read_utf8(tmp_path / "a.txt") == "caf\u00e9 \u20ac"


def test_the_count_check_prints_each_problem_and_exits_one(tmp_path: Path) -> None:
    assert _called(partial(count_main, []), _counted(tmp_path, 9)) == (1, BELOW)


def test_the_count_check_is_silent_when_the_floor_holds(tmp_path: Path) -> None:
    assert _called(partial(count_main, []), _counted(tmp_path, 4)) == (0, "")


def test_the_count_check_raises_the_floor_on_request(tmp_path: Path) -> None:
    _counted(tmp_path, 2)
    assert _called(partial(count_main, ["--raise-floor"]), tmp_path) == (0, "")
    assert (tmp_path / "tools" / "test-floor.json").read_text(encoding="utf-8") == '{"floor": 4}\n'


def test_the_count_check_reads_the_skip_list(tmp_path: Path) -> None:
    _counted(tmp_path, 4)
    (tmp_path / "tools" / "test-skips.json").write_text('{"t::gone": "short"}\n', encoding="utf-8")
    assert _called(partial(count_main, []), tmp_path) == (
        1,
        (
            "test count: t::gone is listed in tools/test-skips.json but was not skipped\n"
            "test count: the reason for t::gone in tools/test-skips.json needs "
            "at least 20 letters or digits\n"
        ),
    )


def test_a_current_toolchain_prints_nothing(tmp_path: Path) -> None:
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert _called(toolchain_main, _toolchain(tmp_path, pyproject)) == (0, "")


def test_a_stale_lock_is_printed_and_exits_one(tmp_path: Path) -> None:
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    stale = pyproject.replace('"pytest==9.2.0"', '"pytest==9.1.0"')
    assert _called(toolchain_main, _toolchain(tmp_path, stale)) == (
        1,
        "toolchain: uv.lock is out of date; run uv lock\n",
    )


def test_the_preflight_runs_the_chosen_stage_in_the_working_directory(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text("[tool.ruff]\n", encoding="utf-8")
    assert _called(partial(preflight_main, ["--stage", "format"]), tmp_path) == (
        0,
        "1 file already formatted\npreflight: all stages passed\n",
    )


def test_the_preflight_run_hook_starts_the_command_in_the_working_directory(tmp_path: Path) -> None:
    with contextlib.chdir(tmp_path):
        assert preflight_run(("pwd",)) == ToolRun(code=0, output=f"{tmp_path.resolve()}\n")


def test_the_duplicates_run_hook_starts_the_command(tmp_path: Path) -> None:
    with contextlib.chdir(tmp_path):
        assert duplicates_run(("echo", "ok")) == ToolRun(code=0, output="ok\n")


def test_read_junit_sums_suite_attributes_and_ignores_other_elements() -> None:
    xml = (
        '<testsuites><testsuite tests="3" failures="2" errors="1"><skipped/>'
        '<testcase classname="t" name="a" tests="9" failures="9"/></testsuite></testsuites>'
    )
    assert read_junit(xml) == SuiteResult(tests=3, failures=2, errors=1, skipped=())


def test_read_junit_counts_a_suite_without_failure_attributes_as_zero() -> None:
    assert read_junit('<testsuite tests="3"/>') == SuiteResult(3, 0, 0, ())


def test_every_toolchain_problem_is_printed_on_its_own_line(tmp_path: Path) -> None:
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    _toolchain(tmp_path, pyproject.replace('"pytest==9.2.0"', '"pytest==9.1.0"'))
    (tmp_path / ".python-version").write_text("3.12\n", encoding="utf-8")
    assert _called(toolchain_main, tmp_path) == (
        1,
        (
            "toolchain: .python-version pins 3.12, expected 3.13\n"
            "toolchain: uv.lock is out of date; run uv lock\n"
        ),
    )


def test_read_utf8_turns_every_line_ending_into_a_line_feed(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_bytes(b"a\r\nb\rc\n")
    assert read_utf8(tmp_path / "a.txt") == "a\nb\nc\n"


def test_the_plant_path_falls_back_to_the_default_search_path() -> None:
    assert plant_env(Path("/c"), {}) == {
        "PATH": "/c/.venv/bin:/bin:/usr/bin",
        "PYTHONPATH": "/c/src:/c",
    }


def test_the_plant_path_extends_the_given_search_path() -> None:
    env = plant_env(Path("/c"), {"PATH": "/x", "HOME": "/h"})
    assert (env["PATH"], env["HOME"]) == ("/c/.venv/bin:/x", "/h")


def test_read_utf8_refuses_bytes_that_are_not_utf_8(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_bytes(b"\xff")
    with pytest.raises(UnicodeDecodeError):
        read_utf8(tmp_path / "a.txt")
