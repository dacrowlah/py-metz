from collections.abc import Sequence

from py_metz.application.finding import Finding
from py_metz.presentation.cli import Commands, main
from tests.support.fakes import recording_io


class Roots:
    def __init__(self) -> None:
        self.seen: list[list[str]] = []

    def __call__(self, paths: Sequence[str]) -> tuple[Finding, ...]:
        self.seen.append(list(paths))
        return ()


def test_each_command_receives_the_paths_from_the_command_line() -> None:
    lint, directives = Roots(), Roots()
    io, _out, _err = recording_io()
    commands = Commands(lint=lint, directives=directives, version="9.9.9")
    assert (main(["lint", "a", "b"], io, commands), main(["directives", "c"], io, commands)) == (
        0,
        0,
    )
    assert (lint.seen, directives.seen) == ([["a", "b"]], [["c"]])
