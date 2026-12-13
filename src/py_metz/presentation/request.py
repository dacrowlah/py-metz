from collections.abc import Sequence
from dataclasses import dataclass

USAGE: tuple[str, ...] = (
    "usage: py-metz lint <path>...",
    "       py-metz directives <path>...",
    "       py-metz --version",
)


class UsageError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class LintRequest:
    paths: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class DirectivesRequest:
    paths: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class VersionRequest:
    pass


type Request = LintRequest | DirectivesRequest | VersionRequest

PATH_COMMANDS: dict[str, type[LintRequest] | type[DirectivesRequest]] = {
    "lint": LintRequest,
    "directives": DirectivesRequest,
}


def _paths(rest: Sequence[str]) -> tuple[str, ...]:
    return tuple(rest[1:] if tuple(rest[:1]) == ("--",) else rest)


def _path_request(argv: Sequence[str]) -> Request:
    paths = _paths(argv[1:])
    if argv and argv[0] in PATH_COMMANDS and paths:
        return PATH_COMMANDS[argv[0]](paths)
    raise UsageError


def parse_request(argv: Sequence[str]) -> Request:
    if list(argv) == ["--version"]:
        return VersionRequest()
    return _path_request(argv)
