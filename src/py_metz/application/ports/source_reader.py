from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Unreadable:
    detail: str


class SourceReader(Protocol):
    """Lists and reads Python sources.

    `files_under` returns sorted, de-duplicated paths relative to the reader's base, with
    POSIX separators and no `./` or `../` prefix, so a glob such as `tests/**/test_*.py`
    matches them. `read` returns text in which every line ending (`\\n`, `\\r\\n`, a bare
    `\\r`) is `\\n`.
    """

    def files_under(self, roots: Sequence[str]) -> tuple[str, ...]: ...

    def read(self, path: str) -> str | Unreadable: ...
