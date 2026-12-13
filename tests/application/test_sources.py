from collections.abc import Sequence

from py_metz.application.finding import Finding
from py_metz.application.ports.source_reader import Unreadable
from py_metz.application.sources import findings_in
from py_metz.domain.problem import Location, Problem, RuleId


class OutOfOrderReader:
    def files_under(self, roots: Sequence[str]) -> tuple[str, ...]:
        return tuple(roots)

    def read(self, path: str) -> str | Unreadable:
        return path


def problem(rule: RuleId, line: int, column: int) -> Problem:
    return Problem(rule=rule, location=Location(line, column), message="m")


def check(_path: str, _source: str) -> tuple[Problem, ...]:
    return (
        problem(RuleId.MAX_PARAMS, 3, 1),
        problem(RuleId.MAX_PARAMS, 2, 5),
        problem(RuleId.MAX_PARAMS, 2, 1),
        problem(RuleId.MAX_COUNTED_LINES, 3, 1),
    )


def test_findings_are_ordered_by_path_then_location_then_rule() -> None:
    found = findings_in(("b.py", "a.py"), OutOfOrderReader(), check)
    assert found == tuple(
        Finding(path=path, problem=problem(rule, line, column))
        for path in ("a.py", "b.py")
        for rule, line, column in (
            (RuleId.MAX_PARAMS, 2, 1),
            (RuleId.MAX_PARAMS, 2, 5),
            (RuleId.MAX_COUNTED_LINES, 3, 1),
            (RuleId.MAX_PARAMS, 3, 1),
        )
    )
