from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Formatted:
    text: str


@dataclass(frozen=True, slots=True)
class Unformattable:
    detail: str


class Formatter(Protocol):
    def format(self, path: str, source: str) -> Formatted | Unformattable: ...
