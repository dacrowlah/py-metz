import pytest

from py_metz.application.check_directives import check_directives
from py_metz.application.errors import NoPythonFilesError
from py_metz.application.finding import Finding
from py_metz.domain.problem import Location, Problem, RuleId
from tests.support.fakes import InMemorySourceReader

NOQA = (
    "`# noqa` is forbidden; waive a py-metz rule with "
    "`# metz: disable-next-line <rule> -- WAIVER: <reason>`, "
    "and fix any other tool's finding in the code"
)


def finding(path: str, rule: RuleId, at: Location, message: str) -> Finding:
    return Finding(path=path, problem=Problem(rule=rule, location=at, message=message))


def test_a_forbidden_form_after_other_comment_text_is_reported() -> None:
    reader = InMemorySourceReader({"src/a.py": "x = 1  # why  # noqa\n"})
    assert check_directives(["src"], reader) == (
        finding("src/a.py", RuleId.DIRECTIVES, Location(1, 8), NOQA),
    )


def test_an_unparseable_file_is_one_parse_error() -> None:
    reader = InMemorySourceReader({"src/a.py": 'x = "unterminated\n'})
    assert check_directives(["src"], reader) == (
        finding(
            "src/a.py",
            RuleId.PARSE_ERROR,
            Location(1, 1),
            "cannot parse this file, so its directives cannot be checked",
        ),
    )


def test_an_unreadable_file_is_one_finding() -> None:
    reader = InMemorySourceReader({"src/a.py": None})
    assert check_directives(["src"], reader) == (
        finding(
            "src/a.py",
            RuleId.UNREADABLE,
            Location(1, 1),
            "Cannot read this file as UTF-8, so it cannot be checked.",
        ),
    )


def test_a_clean_file_has_no_findings() -> None:
    assert check_directives(["src"], InMemorySourceReader({"src/a.py": "x = 1\n"})) == ()


def test_findings_are_sorted_by_path() -> None:
    files = {"src/b.py": "x = 1  # noqa\n", "src/a.py": "y = 2  # noqa\n"}
    found = check_directives(["src"], InMemorySourceReader(files))
    assert found == (
        finding("src/a.py", RuleId.DIRECTIVES, Location(1, 8), NOQA),
        finding("src/b.py", RuleId.DIRECTIVES, Location(1, 8), NOQA),
    )


def test_no_python_files_raises() -> None:
    reader = InMemorySourceReader({"pkg/readme.txt": ""})
    with pytest.raises(NoPythonFilesError, match=r"^no Python files under: pkg$"):
        check_directives(["pkg"], reader)
