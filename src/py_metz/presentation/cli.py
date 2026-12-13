from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass

from py_metz.application.errors import PyMetzError
from py_metz.application.finding import Finding
from py_metz.presentation.report import finding_line, printable, summary_line
from py_metz.presentation.request import (
    USAGE,
    DirectivesRequest,
    LintRequest,
    UsageError,
    VersionRequest,
    parse_request,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class Io:
    out: Callable[[str], None]
    err: Callable[[str], None]


@dataclass(frozen=True, slots=True, kw_only=True)
class Commands:
    lint: Callable[[Sequence[str]], tuple[Finding, ...]]
    directives: Callable[[Sequence[str]], tuple[Finding, ...]]
    version: str


def _say(write: Callable[[str], None], lines: Iterable[str]) -> None:
    for line in lines:
        write(printable(line))


def _report(findings: tuple[Finding, ...], noun: str, io: Io) -> int:
    if findings:
        _say(io.out, (*map(finding_line, findings), summary_line(len(findings), noun)))
    return 1 if findings else 0


def _lint(request: LintRequest, io: Io, commands: Commands) -> int:
    return _report(commands.lint(request.paths), "problem", io)


def _directives(request: DirectivesRequest, io: Io, commands: Commands) -> int:
    return _report(commands.directives(request.paths), "forbidden directive", io)


def _version(_request: VersionRequest, io: Io, commands: Commands) -> int:
    _say(io.out, (f"py-metz {commands.version}",))
    return 0


HANDLERS: dict[type, Callable[..., int]] = {
    LintRequest: _lint,
    DirectivesRequest: _directives,
    VersionRequest: _version,
}


def _complaint(error: UsageError | PyMetzError) -> tuple[str, ...]:
    return USAGE if isinstance(error, UsageError) else (f"py-metz: {error}",)


def _run(argv: Sequence[str], io: Io, commands: Commands) -> int:
    request = parse_request(argv)
    return HANDLERS[type(request)](request, io, commands)


def main(argv: Sequence[str], io: Io, commands: Commands) -> int:
    try:
        return _run(argv, io, commands)
    except (UsageError, PyMetzError) as error:
        _say(io.err, _complaint(error))
        return 2
