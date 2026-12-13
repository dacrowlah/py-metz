from py_metz.domain.limits import PRODUCTION_LIMITS, TEST_LIMITS, Limits
from py_metz.domain.measure import measure_module
from py_metz.domain.problem import Location, Problem, RuleId
from py_metz.domain.rules.counted_lines import check_counted_lines
from tests.support.corpus import corpus_module, parse

SIX_LINES = "six_lines has 6 counted lines (max 5). Extract smaller, well-named functions."
FILE_101 = "Module has 101 counted lines (max 100). Extract a collaborator module."
FILE_151 = "Module has 151 counted lines (max 150). Extract a collaborator module."
FILE_108 = "Module has 108 counted lines (max 100). Extract a collaborator module."
F_SIX = "f has 6 counted lines (max 5). Extract smaller, well-named functions."
HINT = " Extract smaller, well-named functions."
ELEVEN_LINES = "test_over_the_limit has 11 counted lines (max {max})." + HINT
TEN_LINES = "test_at_the_limit has 10 counted lines (max 5)." + HINT


def _problem(line: int, column: int, message: str) -> Problem:
    return Problem(rule=RuleId.MAX_COUNTED_LINES, location=Location(line, column), message=message)


def _assignments_source(count: int) -> str:
    return "# header\n" + "".join(f"value_{i:03} = {i}\n" for i in range(count))


def _assignments(count: int, limits: Limits) -> tuple[Problem, ...]:
    return check_counted_lines(measure_module(parse(_assignments_source(count))), limits)


def test_test_limits_report_only_the_eleven_line_test() -> None:
    measure = measure_module(corpus_module("suite_containers"))
    assert check_counted_lines(measure, TEST_LIMITS) == (
        _problem(15, 1, ELEVEN_LINES.format(max=10)),
    )


def test_production_limits_report_both_tests() -> None:
    measure = measure_module(corpus_module("suite_containers"))
    assert check_counted_lines(measure, PRODUCTION_LIMITS) == (
        _problem(2, 5, TEN_LINES),
        _problem(15, 1, ELEVEN_LINES.format(max=5)),
    )


def test_a_101_line_module_is_reported_at_its_first_code_line() -> None:
    assert _assignments(101, PRODUCTION_LIMITS) == (_problem(2, 1, FILE_101),)


def test_a_five_line_function_passes_and_a_six_line_function_fails() -> None:
    measure = measure_module(corpus_module("five_and_six"))
    assert check_counted_lines(measure, PRODUCTION_LIMITS) == (_problem(9, 1, SIX_LINES),)


def test_a_100_line_module_passes() -> None:
    assert _assignments(100, PRODUCTION_LIMITS) == ()


def test_a_151_line_test_module_fails_and_150_passes() -> None:
    assert _assignments(150, TEST_LIMITS) == ()
    assert _assignments(151, TEST_LIMITS) == (_problem(2, 1, FILE_151),)


def test_the_file_problem_comes_before_the_function_problems() -> None:
    source = _assignments_source(101) + "def f():\n" + "    x = 1\n" * 6
    measure = measure_module(parse(source))
    assert check_counted_lines(measure, PRODUCTION_LIMITS) == (
        _problem(2, 1, FILE_108),
        _problem(103, 1, F_SIX),
    )


def test_function_problems_follow_source_order_not_name_order() -> None:
    body = "    x = 1\n" * 6
    measure = measure_module(parse(f"def zeta():\n{body}\n\ndef alpha():\n{body}"))
    assert check_counted_lines(measure, PRODUCTION_LIMITS) == (
        _problem(1, 1, "zeta has 6 counted lines (max 5)." + HINT),
        _problem(10, 1, "alpha has 6 counted lines (max 5)." + HINT),
    )
