from py_metz.application.errors import MissingPathError, UnreadablePathError
from py_metz.application.finding import Finding
from py_metz.domain.problem import Location, Problem, RuleId
from py_metz.presentation.cli import main
from py_metz.presentation.request import USAGE
from tests.support.fakes import commands, recording_io

MESSAGE = "f takes 5 parameters counting option-bag fields (max 4). Introduce a parameter object."
LINE = f"src/a.py:2:1 max-params {MESSAGE}"
BAD_NAME_LINE = f"\\udcff.py:2:1 max-params {MESSAGE}"


def _finding(path: str) -> Finding:
    problem = Problem(rule=RuleId.MAX_PARAMS, location=Location(2, 1), message=MESSAGE)
    return Finding(path=path, problem=problem)


def test_lint_prints_findings_and_a_summary() -> None:
    io, out, err = recording_io()
    assert main(["lint", "src"], io, commands(lint=(_finding("src/a.py"),))) == 1
    assert (out, err) == ([LINE, "1 problem(s)"], [])


def test_a_clean_run_prints_nothing() -> None:
    io, out, err = recording_io()
    assert (main(["lint", "src"], io, commands()), out, err) == (0, [], [])


def test_directives_summary_names_forbidden_directives() -> None:
    io, out, err = recording_io()
    found = (_finding("src/a.py"), _finding("src/a.py"))
    assert main(["directives", "src"], io, commands(directives=found)) == 1
    assert (out, err) == ([LINE, LINE, "2 forbidden directive(s)"], [])


def test_lint_and_directives_ask_their_own_command() -> None:
    io, out, _ = recording_io()
    both = commands(lint=(_finding("l.py"),), directives=(_finding("d.py"),))
    assert (main(["directives", "x"], io, both), out) == (
        1,
        [f"d.py:2:1 max-params {MESSAGE}", "1 forbidden directive(s)"],
    )


def test_usage_errors_print_usage() -> None:
    for argv in ([], ["lint"], ["check", "src"], ["--version", "x"]):
        io, out, err = recording_io()
        assert (main(argv, io, commands()), out, err) == (2, [], list(USAGE))


def test_a_py_metz_error_prints_its_message() -> None:
    io, out, err = recording_io()
    assert main(["lint", "src"], io, commands(raises=MissingPathError("nope"))) == 2
    assert (out, err) == ([], ["py-metz: no such file or directory: nope"])


def test_an_unreadable_path_exits_two() -> None:
    io, out, err = recording_io()
    assert main(["lint", "d"], io, commands(raises=UnreadablePathError("d", "denied"))) == 2
    assert (out, err) == ([], ["py-metz: cannot read d: denied"])


def test_version() -> None:
    io, out, err = recording_io()
    assert (main(["--version"], io, commands()), out, err) == (0, ["py-metz 9.9.9"], [])


def test_a_file_name_that_is_not_utf8_prints_as_an_escape() -> None:
    io, out, _ = recording_io()
    assert main(["lint", "."], io, commands(lint=(_finding("\udcff.py"),))) == 1
    assert out == [BAD_NAME_LINE, "1 problem(s)"]


def test_an_error_naming_a_file_that_is_not_utf8_prints_as_an_escape() -> None:
    io, _, err = recording_io()
    assert main(["lint", "."], io, commands(raises=MissingPathError("\udcff"))) == 2
    assert err == ["py-metz: no such file or directory: \\udcff"]
