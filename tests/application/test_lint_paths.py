from collections.abc import Mapping, Sequence

import pytest

from py_metz.application.errors import NoPythonFilesError
from py_metz.application.finding import Finding
from py_metz.application.lint_paths import lint_paths
from py_metz.application.ports.formatter import Formatted, Unformattable
from py_metz.application.settings import DEFAULT_TEST_GLOBS, Settings
from py_metz.domain.problem import Location, Problem, RuleId
from tests.support.fakes import FakeFormatter, InMemorySourceReader

FIVE = "def f(a: int, b: int, c: int, d: int, e: int) -> None:\n    pass\n"
SIX_LINES = "def f() -> None:\n" + "".join(f"    x{i} = {i}\n" for i in range(6))
FIVE_MESSAGE = (
    "f takes 5 parameters counting option-bag fields (max 4). Introduce a parameter object."
)
SIX_MESSAGE = "f has 6 counted lines (max 5). Extract smaller, well-named functions."
WAIVER = "# metz: disable-next-line max-params -- WAIVER: the platform callback takes five values\n"
UNFORMATTED = (
    "File is not `ruff format` output; counted lines are measured on it. Run `ruff format`."
)


class RefusingFormatter:
    def format(self, path: str, source: str) -> Formatted | Unformattable:
        return Unformattable(f"boom {path} {source.strip()}")


class VerbatimFormatter:
    def __init__(self, texts: Mapping[str, str]) -> None:
        self._texts = texts

    def format(self, path: str, source: str) -> Formatted | Unformattable:
        return Formatted(self._texts.get(path, source))


def lint(
    roots: Sequence[str], files: Mapping[str, str | None], reformat: Mapping[str, str] | None = None
) -> tuple[Finding, ...]:
    settings = Settings(test_globs=DEFAULT_TEST_GLOBS)
    return lint_paths(roots, InMemorySourceReader(files), FakeFormatter(reformat), settings)


def one(path: str, rule: RuleId, line: int, message: str) -> tuple[Finding, ...]:
    problem = Problem(rule=rule, location=Location(line, 1), message=message)
    return (Finding(path=path, problem=problem),)


def test_lint_reports_problems_with_their_paths() -> None:
    assert lint(["src"], {"src/a.py": FIVE}) == one("src/a.py", RuleId.MAX_PARAMS, 1, FIVE_MESSAGE)


def test_test_files_get_test_limits() -> None:
    assert lint(["tests"], {"tests/test_a.py": SIX_LINES}) == ()
    assert lint(["src"], {"src/a.py": SIX_LINES}) == one(
        "src/a.py", RuleId.MAX_COUNTED_LINES, 1, SIX_MESSAGE
    )


def test_an_unformatted_file_is_one_finding() -> None:
    assert lint(["src"], {"src/a.py": "x=1\n"}, {"src/a.py": "x = 1\n"}) == one(
        "src/a.py", RuleId.UNFORMATTED, 1, UNFORMATTED
    )


def test_an_unparseable_file_is_a_parse_error() -> None:
    message = "Cannot parse this file, so it cannot be checked: invalid syntax"
    assert lint(["src"], {"src/a.py": "def (:\n"}) == one(
        "src/a.py", RuleId.PARSE_ERROR, 1, message
    )


def test_a_file_the_formatter_accepts_but_the_parser_rejects_is_a_parse_error() -> None:
    reader = InMemorySourceReader({"src/a.py": "x = (1,\n"})
    settings = Settings(test_globs=DEFAULT_TEST_GLOBS)
    found = lint_paths(["src"], reader, VerbatimFormatter({"src/a.py": "x = (1,\n"}), settings)
    message = (
        "Cannot parse this file, so it cannot be checked: '(' was never closed (<unknown>, line 1)"
    )
    assert found == one("src/a.py", RuleId.PARSE_ERROR, 1, message)


def test_an_unreadable_file_is_one_finding() -> None:
    message = "Cannot read this file as UTF-8, so it cannot be checked."
    assert lint(["src"], {"src/a.py": None}) == one("src/a.py", RuleId.UNREADABLE, 1, message)


def test_no_python_files_raises() -> None:
    with pytest.raises(NoPythonFilesError, match=r"^no Python files under: pkg lib$"):
        lint(["pkg", "lib"], {"pkg/readme.txt": "", "lib/readme.txt": ""})


def test_findings_are_sorted_by_path_and_location() -> None:
    two = FIVE + "\n\n" + FIVE.replace("def f", "def g")
    found = lint(["src"], {"src/b.py": FIVE, "src/a.py": two})
    assert found == (
        *one("src/a.py", RuleId.MAX_PARAMS, 1, FIVE_MESSAGE),
        *one("src/a.py", RuleId.MAX_PARAMS, 5, FIVE_MESSAGE.replace("f takes", "g takes")),
        *one("src/b.py", RuleId.MAX_PARAMS, 1, FIVE_MESSAGE),
    )


def test_a_waived_problem_is_dropped() -> None:
    assert lint(["src"], {"src/a.py": WAIVER + FIVE}) == ()


def test_an_unformatted_file_is_not_measured() -> None:
    squeezed = "def f(a: int, b: int, c: int, d: int, e: int) -> None: pass\n"
    assert lint(["src"], {"src/a.py": squeezed}, {"src/a.py": FIVE}) == one(
        "src/a.py", RuleId.UNFORMATTED, 1, UNFORMATTED
    )


def test_the_formatter_detail_is_reported() -> None:
    reader = InMemorySourceReader({"src/a.py": "x = 1\n"})
    settings = Settings(test_globs=DEFAULT_TEST_GLOBS)
    message = "Cannot parse this file, so it cannot be checked: boom src/a.py x = 1"
    assert lint_paths(["src"], reader, RefusingFormatter(), settings) == one(
        "src/a.py", RuleId.PARSE_ERROR, 1, message
    )


def test_configured_test_globs_select_the_limits() -> None:
    reader = InMemorySourceReader({"checks/a.py": SIX_LINES})
    settings = Settings(test_globs=("checks/*.py",))
    assert lint_paths(["checks"], reader, FakeFormatter(), settings) == ()


def test_a_file_too_deep_to_parse_is_a_parse_error() -> None:
    deep = "x = " + "1+" * 10000 + "1\n"
    reader = InMemorySourceReader({"src/a.py": deep})
    settings = Settings(test_globs=DEFAULT_TEST_GLOBS)
    message = "Cannot parse this file, so it cannot be checked: maximum recursion depth exceeded during ast construction"
    found = lint_paths(["src"], reader, VerbatimFormatter({}), settings)
    assert found == one("src/a.py", RuleId.PARSE_ERROR, 1, message)


def test_each_path_reaches_the_formatter() -> None:
    files = {"src/a.py": "x = 1\n", "src/b.py": "y = 2\n"}
    reader = InMemorySourceReader(files)
    found = lint_paths(["src"], reader, RefusingFormatter(), Settings(test_globs=()))
    prefix = "Cannot parse this file, so it cannot be checked: boom "
    assert found == (
        *one("src/a.py", RuleId.PARSE_ERROR, 1, prefix + "src/a.py x = 1"),
        *one("src/b.py", RuleId.PARSE_ERROR, 1, prefix + "src/b.py y = 2"),
    )


def test_a_file_parsed_but_too_deep_to_measure_is_a_parse_error() -> None:
    deep = "x = " + "1+" * 1200 + "1\n"
    reader = InMemorySourceReader({"src/a.py": deep})
    settings = Settings(test_globs=DEFAULT_TEST_GLOBS)
    message = "Cannot parse this file, so it cannot be checked: maximum recursion depth exceeded"
    found = lint_paths(["src"], reader, VerbatimFormatter({}), settings)
    assert found == one("src/a.py", RuleId.PARSE_ERROR, 1, message)


def test_a_file_that_overflows_the_parser_stack_is_a_parse_error() -> None:
    source = "f = " + "lambda: " * 3000 + "1\n"
    reader = InMemorySourceReader({"src/a.py": source})
    settings = Settings(test_globs=DEFAULT_TEST_GLOBS)
    message = "Cannot parse this file, so it cannot be checked: Parser stack overflowed - Python source too complex to parse"
    found = lint_paths(["src"], reader, VerbatimFormatter({}), settings)
    assert found == one("src/a.py", RuleId.PARSE_ERROR, 1, message)
