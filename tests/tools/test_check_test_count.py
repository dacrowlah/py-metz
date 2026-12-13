from pathlib import Path

from tools.check_test_count import (
    SuiteResult,
    count_problems,
    finish,
    problems_at,
    raise_floor,
    read_junit,
)

JUNIT = """<testsuites><testsuite tests="3" failures="0" errors="0" skipped="1">
<testcase classname="tests.a" name="test_one"/><testcase classname="tests.a" name="test_two"/>
<testcase classname="tests.b" name="test_three"><skipped message="x"/></testcase>
</testsuite></testsuites>"""

SKIPPED = SuiteResult(tests=3, failures=0, errors=0, skipped=("tests.b::test_three",))
RAN = SuiteResult(tests=3, failures=0, errors=0, skipped=())
LONG_REASON = "a reason with plenty of letters"
SHORT_REASON = (
    "test count: the reason for tests.b::test_three in tools/test-skips.json needs "
    "at least 20 letters or digits"
)


def test_read_junit_counts_tests_and_names_skips() -> None:
    assert read_junit(JUNIT) == SKIPPED


def test_a_run_below_the_floor_is_a_problem() -> None:
    assert count_problems(RAN, 4, {}) == (
        "test count: 3 tests ran, below the floor of 4 in tools/test-floor.json",
    )


def test_an_unlisted_skip_is_a_problem() -> None:
    assert count_problems(SKIPPED, 3, {}) == (
        "test count: tests.b::test_three is skipped but not listed in tools/test-skips.json",
    )


def test_a_listed_test_that_ran_is_a_problem() -> None:
    assert count_problems(RAN, 3, {"tests.b::test_three": LONG_REASON}) == (
        "test count: tests.b::test_three is listed in tools/test-skips.json but was not skipped",
    )


def test_a_skip_reason_under_twenty_letters_is_a_problem() -> None:
    assert count_problems(SKIPPED, 3, {"tests.b::test_three": "short reason"}) == (SHORT_REASON,)


def test_a_skip_reason_of_twenty_letters_is_allowed() -> None:
    assert count_problems(SKIPPED, 3, {"tests.b::test_three": "a" * 20}) == ()


def test_a_skip_reason_of_nineteen_letters_is_a_problem() -> None:
    assert count_problems(SKIPPED, 3, {"tests.b::test_three": "a" * 19}) == (SHORT_REASON,)


def test_failures_or_errors_are_a_problem() -> None:
    result = SuiteResult(tests=3, failures=1, errors=1, skipped=())
    assert count_problems(result, 3, {}) == ("test count: 2 failures or errors in the run",)


def test_zero_tests_is_below_any_floor() -> None:
    result = SuiteResult(tests=0, failures=0, errors=0, skipped=())
    assert count_problems(result, 1, {}) == (
        "test count: 0 tests ran, below the floor of 1 in tools/test-floor.json",
    )


def test_a_missing_report_is_a_problem(tmp_path: Path) -> None:
    assert problems_at(tmp_path) == (
        "test count: .preflight/pytest.xml is missing; run pytest first",
    )


def _prepare(root: Path, floor: int, tests: int) -> None:
    (root / "tools").mkdir()
    (root / "tools" / "test-floor.json").write_text(f'{{"floor": {floor}}}', encoding="utf-8")
    (root / ".preflight").mkdir()
    suite = f'<testsuites><testsuite tests="{tests}" failures="0" errors="0"/></testsuites>'
    (root / ".preflight" / "pytest.xml").write_text(suite, encoding="utf-8")


def test_raise_floor_writes_a_higher_count(tmp_path: Path) -> None:
    _prepare(tmp_path, 2, 5)
    raise_floor(tmp_path)
    assert (tmp_path / "tools" / "test-floor.json").read_text(encoding="utf-8") == '{"floor": 5}\n'


def test_raise_floor_keeps_a_higher_floor(tmp_path: Path) -> None:
    _prepare(tmp_path, 7, 5)
    raise_floor(tmp_path)
    assert (tmp_path / "tools" / "test-floor.json").read_text(encoding="utf-8") == '{"floor": 7}\n'


def test_finish_with_problems_returns_one_and_keeps_the_floor(tmp_path: Path) -> None:
    _prepare(tmp_path, 2, 5)
    assert finish(tmp_path, ["--raise-floor"], ("x",)) == 1
    assert (tmp_path / "tools" / "test-floor.json").read_text(encoding="utf-8") == '{"floor": 2}'


def test_finish_raises_the_floor_when_asked(tmp_path: Path) -> None:
    _prepare(tmp_path, 2, 5)
    assert finish(tmp_path, ["--raise-floor"], ()) == 0
    assert (tmp_path / "tools" / "test-floor.json").read_text(encoding="utf-8") == '{"floor": 5}\n'


def test_finish_without_the_flag_keeps_the_floor(tmp_path: Path) -> None:
    _prepare(tmp_path, 2, 5)
    assert finish(tmp_path, [], ()) == 0
    assert (tmp_path / "tools" / "test-floor.json").read_text(encoding="utf-8") == '{"floor": 2}'
