from collections.abc import Sequence
from dataclasses import dataclass

from tools.narrow import dig, is_list

SOURCES_KEYS = ("statistics", "total", "sources")


@dataclass(frozen=True, slots=True)
class Clone:
    tokens: int
    first: str
    second: str


def sources(report: object) -> int | None:
    count = dig(report, SOURCES_KEYS)
    return count if isinstance(count, int) else None


def _place(entry: object, base: str) -> str | None:
    name, start = dig(entry, ("name",)), dig(entry, ("start",))
    if not isinstance(name, str) or not isinstance(start, int):
        return None
    return f"{name.removeprefix(base)}:{start}"


def _clone(raw: object, base: str) -> Clone | None:
    first, second = (_place(dig(raw, (key,)), base) for key in ("firstFile", "secondFile"))
    tokens = dig(raw, ("tokens",))
    if isinstance(tokens, int) and first is not None and second is not None:
        return Clone(tokens, first, second)
    return None


def _complete(parsed: Sequence[Clone | None]) -> tuple[Clone, ...] | None:
    found = tuple(clone for clone in parsed if clone is not None)
    return found if len(found) == len(parsed) else None


def clones(report: object, base: str) -> tuple[Clone, ...] | None:
    raw = dig(report, ("duplicates",))
    if not is_list(raw):
        return None
    return _complete([_clone(item, base) for item in raw])
