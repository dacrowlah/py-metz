import pytest

from py_metz.presentation.request import (
    USAGE,
    DirectivesRequest,
    LintRequest,
    UsageError,
    VersionRequest,
    parse_request,
)


def test_usage_text() -> None:
    assert USAGE == (
        "usage: py-metz lint <path>...",
        "       py-metz directives <path>...",
        "       py-metz --version",
    )


def test_lint_keeps_its_paths_in_order() -> None:
    assert parse_request(["lint", "src", "tests"]) == LintRequest(paths=("src", "tests"))


def test_directives_keeps_its_paths_in_order() -> None:
    assert parse_request(["directives", "b", "a"]) == DirectivesRequest(paths=("b", "a"))


def test_lint_treats_a_double_dash_as_the_end_of_options() -> None:
    assert parse_request(["lint", "--", "a.py"]) == LintRequest(paths=("a.py",))


def test_directives_treats_a_double_dash_as_the_end_of_options() -> None:
    assert parse_request(["directives", "--", "a.py"]) == DirectivesRequest(paths=("a.py",))


def test_a_tuple_argv_drops_the_double_dash_too() -> None:
    assert parse_request(("lint", "--", "a.py")) == LintRequest(paths=("a.py",))


def test_only_one_double_dash_is_dropped() -> None:
    assert parse_request(["lint", "--", "--"]) == LintRequest(paths=("--",))


def test_a_double_dash_without_paths_is_a_usage_error() -> None:
    with pytest.raises(UsageError):
        parse_request(["lint", "--"])


def test_version_takes_no_arguments() -> None:
    assert parse_request(["--version"]) == VersionRequest()


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["lint"],
        ["directives"],
        ["check", "src"],
        ["--version", "x"],
        ["--version", "--version"],
        ["src"],
    ],
)
def test_a_request_without_a_command_or_paths_is_a_usage_error(argv: list[str]) -> None:
    with pytest.raises(UsageError):
        parse_request(argv)
