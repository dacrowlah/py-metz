from collections.abc import Callable, Iterable, Sequence

from py_metz.application.errors import NoPythonFilesError
from py_metz.application.finding import Finding, at_start
from py_metz.application.ports.source_reader import SourceReader, Unreadable
from py_metz.domain.problem import Location, Problem, RuleId

UNREADABLE = "Cannot read this file as UTF-8, so it cannot be checked."

type Check = Callable[[str, str], tuple[Problem, ...]]


def _order(finding: Finding) -> tuple[str, Location, RuleId]:
    return (finding.path, finding.problem.location, finding.problem.rule)


def _problems(path: str, reader: SourceReader, check: Check) -> tuple[Problem, ...]:
    source = reader.read(path)
    return (
        at_start(RuleId.UNREADABLE, UNREADABLE)
        if isinstance(source, Unreadable)
        else check(path, source)
    )


def _findings(paths: Iterable[str], reader: SourceReader, check: Check) -> Iterable[Finding]:
    for path in paths:
        yield from (Finding(path=path, problem=p) for p in _problems(path, reader, check))


def findings_in(roots: Sequence[str], reader: SourceReader, check: Check) -> tuple[Finding, ...]:
    paths = reader.files_under(roots)
    if not paths:
        raise NoPythonFilesError(roots)
    return tuple(sorted(_findings(paths, reader, check), key=_order))
