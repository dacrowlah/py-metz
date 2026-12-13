import os
from collections.abc import Iterator, Sequence
from pathlib import Path

from py_metz.application.errors import MissingPathError, NotPythonFileError, UnreadablePathError
from py_metz.application.ports.source_reader import Unreadable

ENCODING = "utf-8-sig"
SKIPPED_DIR_NAMES = {"__pycache__", "node_modules"}


def _is_skipped(directory: str) -> bool:
    return directory.startswith(".") or directory in SKIPPED_DIR_NAMES


def _posix(path: str) -> str:
    return path.replace(os.sep, "/")


def _relative(target: str | Path, base: str | Path) -> str:
    return _posix(os.path.relpath(target, base))


def _escapes(spelled: str) -> bool:
    return spelled == ".." or spelled.startswith("../")


def _same_file(first: Path, second: Path) -> bool:
    try:
        return first.samefile(second)
    except OSError:
        return False


def _describe(error: UnicodeDecodeError | OSError, path: str) -> str:
    if isinstance(error, OSError):
        return f"{error.strerror}: {path}"
    return str(error)


def _is_directory(target: Path, root: str) -> bool:
    try:
        return target.is_dir()
    except OSError as error:
        raise UnreadablePathError(root, str(error.strerror)) from error


class FileSystemSourceReader:
    """Reads Python sources under `base`.

    Listed paths are relative to `base`, with POSIX separators and no `./` or `../`
    prefix, so a configured glob such as `tests/**/test_*.py` matches them. A root that
    leaves `base` is a missing path. Text is decoded as UTF-8 with an optional byte-order
    mark, and every line ending (`\\n`, `\\r\\n`, a bare `\\r`) reaches the caller as `\\n`.
    """

    def __init__(self, base: Path) -> None:
        self._base = base

    def files_under(self, roots: Sequence[str]) -> tuple[str, ...]:
        found = {path for root in roots for path in self._under(self._spell(root))}
        return tuple(sorted(found))

    def read(self, path: str) -> str | Unreadable:
        try:
            return self._text(path)
        except (UnicodeDecodeError, OSError) as error:
            return Unreadable(_describe(error, path))

    def _text(self, path: str) -> str | Unreadable:
        target = self._base / path
        if not target.is_file():
            return Unreadable(f"not a regular file: {path}")
        with target.open(encoding=ENCODING) as handle:
            return handle.read()

    def _spelling(self, root: str) -> str:
        lexical = _relative(self._base / root, self._base)
        if not _escapes(lexical):
            return lexical
        return self._alias_spelling(os.path.normpath(Path.cwd() / self._base / root), lexical)

    def _alias_spelling(self, absolute: str, lexical: str) -> str:
        for ancestor in (Path(absolute), *Path(absolute).parents):
            if _same_file(ancestor, self._base):
                return _relative(absolute, ancestor)
        return lexical

    def _spell(self, root: str) -> str:
        spelled = self._spelling(root)
        if _escapes(spelled):
            raise MissingPathError(spelled)
        return spelled

    def _under(self, root: str) -> list[str]:
        target = self._base / root
        if _is_directory(target, root):
            return list(self._walk(target))
        return self._named(root, target)

    def _walk(self, top: Path) -> Iterator[str]:
        for directory, names, files in os.walk(top, onerror=self._fail):
            names[:] = [name for name in names if not _is_skipped(name)]
            yield from (self._listed(directory, name) for name in files if name.endswith(".py"))

    def _fail(self, error: OSError) -> None:
        raise UnreadablePathError(_relative(str(error.filename), self._base), str(error.strerror))

    def _listed(self, directory: str, name: str) -> str:
        return _relative(Path(directory, name), self._base)

    @staticmethod
    def _named(root: str, target: Path) -> list[str]:
        if not os.path.lexists(target):
            raise MissingPathError(root)
        if not root.endswith(".py"):
            raise NotPythonFileError(root)
        return [root]
