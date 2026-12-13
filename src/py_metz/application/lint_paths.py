from collections.abc import Sequence

from py_metz.application.finding import Finding
from py_metz.application.lint_file import lint_source
from py_metz.application.ports.formatter import Formatter
from py_metz.application.ports.source_reader import SourceReader
from py_metz.application.settings import Settings, limits_for
from py_metz.application.sources import findings_in
from py_metz.domain.problem import Problem


def lint_paths(
    roots: Sequence[str], reader: SourceReader, formatter: Formatter, settings: Settings
) -> tuple[Finding, ...]:
    def check(path: str, source: str) -> tuple[Problem, ...]:
        return lint_source(path, source, formatter, limits_for(path, settings))

    return findings_in(roots, reader, check)
