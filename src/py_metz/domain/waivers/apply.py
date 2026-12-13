from collections.abc import Sequence

from py_metz.domain.problem import Problem, RuleId
from py_metz.domain.waivers.directive import Waiver

UNUSED_MESSAGE = "Unused waiver (no problems were reported from '{rule}')."


def _covers(waiver: Waiver, problem: Problem) -> bool:
    return problem.location.line == waiver.location.line + 1 and problem.rule in waiver.rules


def _unused(waiver: Waiver, problems: Sequence[Problem]) -> list[Problem]:
    idle = sorted(rule for rule in waiver.rules if not _used(waiver, rule, problems))
    return [_report(waiver, rule) for rule in idle]


def _used(waiver: Waiver, rule: RuleId, problems: Sequence[Problem]) -> bool:
    return any(_covers(waiver, problem) and problem.rule == rule for problem in problems)


def _report(waiver: Waiver, rule: RuleId) -> Problem:
    message = UNUSED_MESSAGE.format(rule=rule.value)
    return Problem(rule=RuleId.UNUSED_WAIVER, location=waiver.location, message=message)


def apply_waivers(problems: Sequence[Problem], waivers: Sequence[Waiver]) -> tuple[Problem, ...]:
    kept = [p for p in problems if not any(_covers(w, p) for w in waivers)]
    idle = [report for waiver in waivers for report in _unused(waiver, problems)]
    return tuple(sorted(kept + idle, key=lambda problem: problem.location))
