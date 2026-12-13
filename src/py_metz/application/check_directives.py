from collections.abc import Sequence

from py_metz.application.finding import Finding, at_start
from py_metz.application.ports.source_reader import SourceReader
from py_metz.application.sources import findings_in
from py_metz.domain.directives.check import directive_problems
from py_metz.domain.problem import Problem, RuleId
from py_metz.domain.syntax import ParseFailure, read_remarks

PARSE_ERROR = "cannot parse this file, so its directives cannot be checked"


def _directives(_path: str, source: str) -> tuple[Problem, ...]:
    remarks = read_remarks(source)
    if isinstance(remarks, ParseFailure):
        return at_start(RuleId.PARSE_ERROR, PARSE_ERROR)
    return directive_problems(remarks)


def check_directives(roots: Sequence[str], reader: SourceReader) -> tuple[Finding, ...]:
    return findings_in(roots, reader, _directives)
