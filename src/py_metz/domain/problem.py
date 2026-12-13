from dataclasses import dataclass
from enum import StrEnum


class RuleId(StrEnum):
    MAX_COUNTED_LINES = "max-counted-lines"
    MAX_PARAMS = "max-params"
    UNUSED_WAIVER = "unused-waiver"
    UNFORMATTED = "unformatted"
    PARSE_ERROR = "parse-error"
    UNREADABLE = "unreadable"
    DIRECTIVES = "directives"


WAIVABLE_RULES: frozenset[RuleId] = frozenset({RuleId.MAX_COUNTED_LINES, RuleId.MAX_PARAMS})


@dataclass(frozen=True, slots=True, order=True)
class Location:
    line: int
    column: int


@dataclass(frozen=True, slots=True, kw_only=True)
class Problem:
    rule: RuleId
    location: Location
    message: str
