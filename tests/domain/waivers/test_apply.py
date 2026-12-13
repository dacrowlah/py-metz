from collections.abc import Iterator

from py_metz.domain.limits import PRODUCTION_LIMITS
from py_metz.domain.problem import Location, Problem, RuleId
from py_metz.domain.rules.params import check_params
from py_metz.domain.waivers.apply import apply_waivers
from py_metz.domain.waivers.directive import Waiver, waivers_in
from tests.support.corpus import corpus_module

MISPLACED = (
    "misplaced takes 5 parameters counting option-bag fields (max 4). Introduce a parameter object."
)
PARAMS = frozenset({RuleId.MAX_PARAMS})


class _Reversed(frozenset[RuleId]):
    """A rule set that iterates in descending name order, whatever the hash seed."""

    def __iter__(self) -> Iterator[RuleId]:
        return iter(sorted(super().__iter__(), reverse=True))


_ALL = frozenset({RuleId.MAX_PARAMS, RuleId.MAX_COUNTED_LINES})


def _problem(rule: RuleId, line: int) -> Problem:
    return Problem(rule=rule, location=Location(line, 1), message="m")


def _unused(rule: str, line: int) -> Problem:
    return Problem(
        rule=RuleId.UNUSED_WAIVER,
        location=Location(line, 1),
        message=f"Unused waiver (no problems were reported from '{rule}').",
    )


def test_waivers_fixture_after_application() -> None:
    module = corpus_module("waivers")
    result = apply_waivers(check_params(module, PRODUCTION_LIMITS), waivers_in(module.comments))
    assert result == (
        _unused("max-params", 12),
        Problem(rule=RuleId.MAX_PARAMS, location=Location(14, 1), message=MISPLACED),
        _unused("max-counted-lines", 18),
    )


def test_a_waiver_drops_only_the_named_rule() -> None:
    problems = (_problem(RuleId.MAX_COUNTED_LINES, 4), _problem(RuleId.MAX_PARAMS, 4))
    waiver = Waiver(location=Location(3, 1), rules=PARAMS)
    assert apply_waivers(problems, (waiver,)) == (problems[0],)


def test_a_waiver_drops_only_the_next_line() -> None:
    problems = tuple(_problem(RuleId.MAX_PARAMS, line) for line in (2, 4, 5))
    waiver = Waiver(location=Location(3, 1), rules=PARAMS)
    assert apply_waivers(problems, (waiver,)) == (problems[0], problems[2])


def test_unused_rules_of_one_waiver_are_ordered_by_name() -> None:
    waiver = Waiver(location=Location(3, 1), rules=_Reversed(_ALL))
    assert apply_waivers((), (waiver,)) == (
        _unused("max-counted-lines", 3),
        _unused("max-params", 3),
    )


def test_a_waiver_for_two_rules_reports_each_unused_rule_once() -> None:
    both = _ALL
    waiver = Waiver(location=Location(3, 1), rules=both)
    assert apply_waivers((_problem(RuleId.MAX_PARAMS, 4),), (waiver,)) == (
        _unused("max-counted-lines", 3),
    )


def test_two_waivers_for_one_line_both_count_as_used() -> None:
    first = Waiver(location=Location(3, 1), rules=PARAMS)
    second = Waiver(location=Location(3, 5), rules=PARAMS)
    assert apply_waivers((_problem(RuleId.MAX_PARAMS, 4),), (first, second)) == ()


def test_results_are_sorted_by_location() -> None:
    late = _problem(RuleId.MAX_PARAMS, 9)
    waiver = Waiver(location=Location(1, 1), rules=PARAMS)
    assert apply_waivers((late,), (waiver,)) == (_unused("max-params", 1), late)


def test_a_waiver_does_not_cover_its_own_line() -> None:
    own = _problem(RuleId.MAX_PARAMS, 3)
    waiver = Waiver(location=Location(3, 1), rules=PARAMS)
    assert apply_waivers((own,), (waiver,)) == (own, _unused("max-params", 3))


def test_problems_on_one_line_are_ordered_by_column() -> None:
    right = Problem(rule=RuleId.MAX_PARAMS, location=Location(2, 9), message="m")
    left = Problem(rule=RuleId.MAX_PARAMS, location=Location(2, 3), message="m")
    assert apply_waivers((right, left), ()) == (left, right)
