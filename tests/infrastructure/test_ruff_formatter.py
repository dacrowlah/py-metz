import os
from pathlib import Path

import pytest

from py_metz.application.errors import FormatterUnavailableError
from py_metz.application.ports.formatter import Formatted, Unformattable
from py_metz.infrastructure.ruff.formatter import RuffFormatter
from tests.infrastructure.ruff_binary import ruff_binary, ruff_defaults, stub_binary
from tests.support.contracts.formatter_contract import (
    reports_a_syntax_error_as_unformattable,
    returns_formatted_source_unchanged,
)

CALL = "result = compute_totals(argument_0, argument_1, argument_2, argument_3, argument_4, argument_5)\n"
WRAPPED = (
    "result = compute_totals(\n"
    "    argument_0, argument_1, argument_2, argument_3, argument_4, argument_5\n"
    ")\n"
)
SYNTAX_DETAIL = "error: Failed to parse m.py:1:5: Expected an identifier"
CONFIG_DETAIL = (
    "ruff failed Cause: Failed to parse pyproject.toml Cause: TOML parse error at line 2, "
    'column 15 | 2 | line-length = "x" | ^^^ invalid type: string "x", expected i64'
)


def test_contract_returns_formatted_source_unchanged(tmp_path: Path) -> None:
    returns_formatted_source_unchanged(
        lambda: RuffFormatter(ruff_defaults(tmp_path), ruff_binary())
    )


def test_contract_reports_a_syntax_error_as_unformattable(tmp_path: Path) -> None:
    reports_a_syntax_error_as_unformattable(
        lambda: RuffFormatter(ruff_defaults(tmp_path), ruff_binary())
    )


def test_reformats_unformatted_source(tmp_path: Path) -> None:
    formatter = RuffFormatter(ruff_defaults(tmp_path), ruff_binary())
    assert formatter.format("m.py", "x=1\n") == Formatted("x = 1\n")


def test_a_syntax_error_detail_is_the_first_stderr_line(tmp_path: Path) -> None:
    formatter = RuffFormatter(ruff_defaults(tmp_path), ruff_binary())
    assert formatter.format("m.py", "def (:\n") == Unformattable(SYNTAX_DETAIL)


def test_non_ascii_source_survives(tmp_path: Path) -> None:
    formatter = RuffFormatter(ruff_defaults(tmp_path), ruff_binary())
    assert formatter.format("m.py", "x='\u00e9\u4e2d'\n") == Formatted('x = "\u00e9\u4e2d"\n')


def test_uses_the_pyproject_of_its_working_directory(tmp_path: Path) -> None:
    project = tmp_path / "python"
    project.mkdir()
    (project / "pyproject.toml").write_text("[tool.ruff]\nline-length = 100\n")
    assert len(CALL.rstrip("\n")) == 95
    formatter = RuffFormatter(project, ruff_binary())
    assert formatter.format("src/m.py", CALL) == Formatted(CALL)


def test_wraps_the_same_source_with_ruff_defaults(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool.ruff]\n")
    formatter = RuffFormatter(tmp_path, ruff_binary())
    assert formatter.format("src/m.py", CALL) == Formatted(WRAPPED)


def test_a_broken_ruff_configuration_is_unavailable(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text('[tool.ruff]\nline-length = "x"\n')
    formatter = RuffFormatter(tmp_path, ruff_binary())
    with pytest.raises(
        FormatterUnavailableError, match=f"^cannot run the formatter: {CONFIG_DETAIL}$"
    ):
        formatter.format("m.py", "x = 1\n")


def test_a_missing_binary_is_unavailable(tmp_path: Path) -> None:
    formatter = RuffFormatter(tmp_path, tmp_path / "no-ruff")
    with pytest.raises(FormatterUnavailableError, match=r"^cannot run the formatter: "):
        formatter.format("m.py", "x = 1\n")


def test_a_binary_that_is_not_executable_is_unavailable(tmp_path: Path) -> None:
    (tmp_path / "ruff").write_text("")
    formatter = RuffFormatter(tmp_path, tmp_path / "ruff")
    with pytest.raises(FormatterUnavailableError, match=r"^cannot run the formatter: "):
        formatter.format("m.py", "x = 1\n")


def test_an_unexpected_exit_status_is_unavailable(tmp_path: Path) -> None:
    formatter = RuffFormatter(tmp_path, stub_binary(tmp_path, "exit 3"))
    with pytest.raises(FormatterUnavailableError, match=r"^cannot run the formatter: exit 3$"):
        formatter.format("m.py", "x = 1\n")


def test_exit_two_without_a_message_is_unformattable(tmp_path: Path) -> None:
    formatter = RuffFormatter(tmp_path, stub_binary(tmp_path, "exit 2"))
    assert formatter.format("m.py", "x = 1\n") == Unformattable("exit 2")


def test_a_pyproject_above_the_working_directory_applies(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool.ruff]\nline-length = 100\n")
    (tmp_path / "src").mkdir()
    formatter = RuffFormatter(tmp_path / "src", ruff_binary())
    assert formatter.format("m.py", CALL) == Formatted(CALL)


def test_a_configured_exclude_does_not_skip_formatting(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[tool.ruff]\nforce-exclude = true\nextend-exclude = ["gen"]\n'
    )
    formatter = RuffFormatter(tmp_path, ruff_binary())
    assert formatter.format("gen/m.py", "x=1\n") == Formatted("x = 1\n")


def test_a_warning_before_a_configuration_failure_is_unavailable(tmp_path: Path) -> None:
    script = "printf 'warning: w\\nruff failed\\n  Cause: bad\\n' >&2; exit 2"
    formatter = RuffFormatter(tmp_path, stub_binary(tmp_path, script))
    expected = r"^cannot run the formatter: warning: w ruff failed Cause: bad$"
    with pytest.raises(FormatterUnavailableError, match=expected):
        formatter.format("m.py", "x = 1\n")


def test_a_warning_before_a_syntax_error_keeps_the_error_line(tmp_path: Path) -> None:
    script = "printf 'warning: w\\nerror: Failed to parse m.py:1:5: bad\\n' >&2; exit 2"
    formatter = RuffFormatter(tmp_path, stub_binary(tmp_path, script))
    assert formatter.format("m.py", "x = 1\n") == Unformattable(
        "error: Failed to parse m.py:1:5: bad"
    )


def test_a_working_directory_that_is_a_file_is_unavailable(tmp_path: Path) -> None:
    (tmp_path / "f").write_text("")
    formatter = RuffFormatter(tmp_path / "f", ruff_binary())
    with pytest.raises(FormatterUnavailableError, match=r"^cannot run the formatter: "):
        formatter.format("m.py", "x = 1\n")


def test_a_working_directory_reached_through_a_symlink_keeps_the_given_path(tmp_path: Path) -> None:
    (tmp_path / "real").mkdir()
    (tmp_path / "alias").symlink_to(tmp_path / "real")
    formatter = RuffFormatter(ruff_defaults(tmp_path / "alias"), ruff_binary())
    assert formatter.format("m.py", "def (:\n") == Unformattable(SYNTAX_DETAIL)


def test_a_relative_working_directory_finds_its_configuration(tmp_path: Path) -> None:
    project = tmp_path / "python"
    (project / "src").mkdir(parents=True)
    (project / "src" / "ruff.toml").write_text("line-length = 320\n")
    formatter = RuffFormatter(Path(os.path.relpath(project)), ruff_binary())
    assert formatter.format("src/m.py", CALL) == Formatted(CALL)


def test_crlf_output_reaches_the_caller_as_lf(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text('[tool.ruff.format]\nline-ending = "cr-lf"\n')
    formatter = RuffFormatter(tmp_path, ruff_binary())
    assert formatter.format("m.py", "x = 1\ny = 2\n") == Formatted("x = 1\ny = 2\n")


def test_error_inside_a_warning_does_not_become_the_detail(tmp_path: Path) -> None:
    script = "printf 'warning: no error: here\\nerror: bad\\n' >&2; exit 2"
    formatter = RuffFormatter(tmp_path, stub_binary(tmp_path, script))
    assert formatter.format("m.py", "x = 1\n") == Unformattable("error: bad")


def test_a_newline_in_the_file_name_does_not_forge_a_failure(tmp_path: Path) -> None:
    formatter = RuffFormatter(ruff_defaults(tmp_path), ruff_binary())
    found = formatter.format("x\nruff failed.py", "def (:\n")
    assert found == Unformattable(
        "error: Failed to parse x\nruff failed.py:1:5: Expected an identifier"
    )


def test_a_working_directory_symlink_is_not_resolved(tmp_path: Path) -> None:
    (tmp_path / "proj").mkdir()
    (tmp_path / "proj" / "pyproject.toml").write_text("[tool.ruff]\nline-length = 200\n")
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / "proj" / "src").symlink_to(tmp_path / "elsewhere")
    formatter = RuffFormatter(tmp_path / "proj" / "src", ruff_binary())
    assert formatter.format("m.py", CALL) == Formatted(CALL)


def test_a_bare_cr_in_the_file_name_does_not_forge_a_failure(tmp_path: Path) -> None:
    formatter = RuffFormatter(ruff_defaults(tmp_path), ruff_binary())
    found = formatter.format("x\rruff failed.py", "def (:\n")
    assert found == Unformattable(
        "error: Failed to parse x\rruff failed.py:1:5: Expected an identifier"
    )


def test_the_file_name_is_restored_in_an_unavailable_message(tmp_path: Path) -> None:
    script = "printf 'ruff failed: %s\\n' \"$4\" >&2; exit 2"
    formatter = RuffFormatter(tmp_path, stub_binary(tmp_path, script))
    with pytest.raises(
        FormatterUnavailableError, match=r"^cannot run the formatter: ruff failed: m\.py$"
    ):
        formatter.format("m.py", "x = 1\n")


def test_the_first_error_line_is_the_detail(tmp_path: Path) -> None:
    script = "printf 'error: first\\nerror: second\\n' >&2; exit 2"
    formatter = RuffFormatter(tmp_path, stub_binary(tmp_path, script))
    assert formatter.format("m.py", "x = 1\n") == Unformattable("error: first")


def test_ruff_failed_inside_an_error_line_is_a_syntax_error(tmp_path: Path) -> None:
    script = "printf 'error: x ruff failed\\n' >&2; exit 2"
    formatter = RuffFormatter(tmp_path, stub_binary(tmp_path, script))
    assert formatter.format("m.py", "x = 1\n") == Unformattable("error: x ruff failed")


def test_unusual_line_separators_inside_a_string_are_kept(tmp_path: Path) -> None:
    source = 'x = "a\x0cb' + chr(0x2028) + 'c\x1d\x85d"\n'
    formatter = RuffFormatter(ruff_defaults(tmp_path), ruff_binary())
    assert formatter.format("m.py", source) == Formatted(source)


def test_crlf_output_keeps_a_lone_cr_inside_the_text_unchanged(tmp_path: Path) -> None:
    script = "printf 'a\\r\\nb\\rc\\n'"
    formatter = RuffFormatter(tmp_path, stub_binary(tmp_path, script))
    assert formatter.format("m.py", "x = 1\n") == Formatted("a\nb\rc\n")
