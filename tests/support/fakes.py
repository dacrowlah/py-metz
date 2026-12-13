import ast
import posixpath
from collections.abc import Mapping, Sequence
from functools import partial

from py_metz.application.errors import MissingPathError, NotPythonFileError, PyMetzError
from py_metz.application.finding import Finding
from py_metz.application.ports.formatter import Formatted, Unformattable
from py_metz.application.ports.source_reader import Unreadable
from py_metz.presentation.cli import Commands, Io

SKIPPED_DIR_NAMES = {"__pycache__", "node_modules"}


def _is_skipped(directory: str) -> bool:
    return directory.startswith(".") or directory in SKIPPED_DIR_NAMES


def _normalized(text: str) -> str:
    unix = text.replace("\r\n", "\n")
    return unix.replace("\r", "\n")


def _prefix(root: str) -> str:
    return "" if root == "." else f"{root}/"


class InMemorySourceReader:
    def __init__(self, files: Mapping[str, str | None]) -> None:
        self._files = {posixpath.normpath(path): text for path, text in files.items()}

    def files_under(self, roots: Sequence[str]) -> tuple[str, ...]:
        found = {path for root in roots for path in self._under(posixpath.normpath(root))}
        return tuple(sorted(found))

    def read(self, path: str) -> str | Unreadable:
        text = self._files[posixpath.normpath(path)]
        return Unreadable("fake: unreadable") if text is None else _normalized(text)

    def _under(self, root: str) -> list[str]:
        if root in self._files:
            return self._named(root)
        return [path for path in self._below(root) if self._listed(root, path)]

    def _below(self, root: str) -> list[str]:
        below = [path for path in self._files if path.startswith(_prefix(root))]
        if not below:
            raise MissingPathError(root)
        return below

    def _listed(self, root: str, path: str) -> bool:
        rest = path.removeprefix(_prefix(root))
        dirs = rest.split("/")[:-1]
        return path.endswith(".py") and not any(_is_skipped(part) for part in dirs)

    @staticmethod
    def _named(path: str) -> list[str]:
        if not path.endswith(".py"):
            raise NotPythonFileError(path)
        return [path]


class FakeFormatter:
    def __init__(self, reformat: Mapping[str, str] | None = None) -> None:
        self._reformat = reformat or {}

    def format(self, path: str, source: str) -> Formatted | Unformattable:
        try:
            ast.parse(source)
        except SyntaxError:
            return Unformattable("invalid syntax")
        return Formatted(self._reformat.get(path, source))


def recording_io() -> tuple[Io, list[str], list[str]]:
    out: list[str] = []
    err: list[str] = []
    return Io(out=out.append, err=err.append), out, err


def _answer(
    found: tuple[Finding, ...], raises: PyMetzError | None, _roots: Sequence[str]
) -> tuple[Finding, ...]:
    if raises is not None:
        raise raises
    return found


def commands(
    lint: tuple[Finding, ...] = (),
    directives: tuple[Finding, ...] = (),
    raises: PyMetzError | None = None,
) -> Commands:
    return Commands(
        lint=partial(_answer, lint, raises),
        directives=partial(_answer, directives, raises),
        version="9.9.9",
    )
