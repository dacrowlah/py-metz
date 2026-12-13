from dataclasses import dataclass

from py_metz.domain.problem import Location, Problem, RuleId


@dataclass(frozen=True, slots=True, kw_only=True)
class Finding:
    path: str
    problem: Problem


def at_start(rule: RuleId, message: str) -> tuple[Problem, ...]:
    return (Problem(rule=rule, location=Location(1, 1), message=message),)
