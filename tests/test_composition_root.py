import io
import os
from importlib.metadata import version as installed_version
from pathlib import Path

import pytest

from py_metz.application.errors import ConfigError, FormatterUnavailableError, MissingPathError
from py_metz.application.finding import Finding
from py_metz.composition_root import (
    absolute_binary,
    build_commands,
    ruff_binary,
    write_line,
)
from py_metz.domain.problem import Location, Problem, RuleId
from py_metz.infrastructure.ruff.locator import scripts_directories
from tests.infrastructure.ruff_binary import stub_binary

FIVE = "def f(a: int, b: int, c: int, d: int, e: int) -> None:\n    pass\n"
NOQA = Problem(
    rule=RuleId.DIRECTIVES,
    location=Location(1, 8),
    message=(
        "`# noqa` is forbidden; waive a py-metz rule with"
        " `# metz: disable-next-line <rule> -- WAIVER: <reason>`,"
        " and fix any other tool's finding in the code"
    ),
)
FIVE_MESSAGE = (
    "f takes 5 parameters counting option-bag fields (max 4). Introduce a parameter object."
)


def test_the_ruff_binary_is_an_absolute_file() -> None:
    binary = ruff_binary(scripts_directories(), os.environ)
    assert (binary.is_absolute(), binary.is_file(), binary.name) == (True, True, "ruff")


def test_the_binary_is_found_on_the_path_when_the_scripts_directories_lack_it(
    tmp_path: Path,
) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / "bin").mkdir()
    stub_binary(tmp_path / "bin", "exit 0")
    found = ruff_binary((tmp_path / "scripts",), {"PATH": str(tmp_path / "bin")})
    assert found == tmp_path / "bin" / "ruff"


def test_a_missing_binary_is_named_in_the_first_scripts_directory(tmp_path: Path) -> None:
    assert ruff_binary((tmp_path / "a", tmp_path / "b"), {}) == tmp_path / "a" / "ruff"


def test_a_binary_on_a_relative_path_entry_is_not_used(tmp_path: Path) -> None:
    (tmp_path / "bin").mkdir()
    stub_binary(tmp_path / "bin", "exit 0")
    relative = os.path.relpath(tmp_path / "bin")
    assert ruff_binary((tmp_path,), {"PATH": relative}) == tmp_path / "ruff"


def test_an_absolute_binary_passes_through() -> None:
    assert absolute_binary(Path("/usr/bin/ruff")) == Path("/usr/bin/ruff")


def test_a_relative_binary_is_refused() -> None:
    with pytest.raises(FormatterUnavailableError) as raised:
        absolute_binary(Path("bin/ruff"))
    assert str(raised.value) == "cannot run the formatter: ruff path is not absolute: bin/ruff"


def test_lint_command_reports_findings_with_the_cwd_settings(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool.ruff]\n")
    (tmp_path / "a.py").write_text(FIVE)
    commands = build_commands(tmp_path)
    problem = Problem(rule=RuleId.MAX_PARAMS, location=Location(1, 1), message=FIVE_MESSAGE)
    assert commands.lint(["a.py"]) == (Finding(path="a.py", problem=problem),)


def test_a_bad_config_reaches_the_caller_as_a_config_error(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool.py-metz]\nnope = 1\n")
    (tmp_path / "a.py").write_text(FIVE)
    commands = build_commands(tmp_path)
    with pytest.raises(ConfigError) as raised:
        commands.lint(["a.py"])
    assert str(raised.value) == "invalid [tool.py-metz] in pyproject.toml: unknown key `nope`"


def test_directives_command_checks_waivers(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("x = 1  # noqa\n")
    commands = build_commands(tmp_path)
    found = commands.directives(["a.py"])
    assert found == (Finding(path="a.py", problem=NOQA),)


def test_a_missing_root_is_a_py_metz_error(tmp_path: Path) -> None:
    commands = build_commands(tmp_path)
    with pytest.raises(MissingPathError) as raised:
        commands.directives(["nope"])
    assert str(raised.value) == "no such file or directory: nope"


def test_the_command_set_carries_the_installed_version(tmp_path: Path) -> None:
    assert build_commands(tmp_path).version == installed_version("py-metz")


def test_a_stream_that_cannot_encode_a_name_gets_an_escape() -> None:
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="ascii")
    write_line(stream, "caf\u00e9.py")
    stream.flush()
    assert raw.getvalue() == b"caf\\xe9.py\n"


def test_a_utf8_stream_gets_the_name_unchanged() -> None:
    raw = io.BytesIO()
    stream = io.TextIOWrapper(raw, encoding="utf-8")
    write_line(stream, "caf\u00e9.py")
    stream.flush()
    assert raw.getvalue() == b"caf\xc3\xa9.py\n"


def test_the_formatter_runs_in_the_cwd_so_its_ruff_config_applies(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool.ruff]\nline-length = 40\n")
    (tmp_path / "a.py").write_text("result = call(\n    argument_one, argument_two\n)\n")
    commands = build_commands(tmp_path)
    assert commands.lint(["a.py"]) == ()
