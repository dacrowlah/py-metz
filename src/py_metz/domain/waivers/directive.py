import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum

from py_metz.domain.limits import MIN_REASON_LENGTH, WAIVER_MARKER
from py_metz.domain.problem import WAIVABLE_RULES, Location, RuleId
from py_metz.domain.syntax import Comment
from py_metz.domain.whitespace import SPACE

MARKER = re.compile(r"#\s*metz\s*:", re.IGNORECASE)
SEPARATOR = re.compile(f"[{SPACE}]--(?:[{SPACE}]|$)")
PREFIX = "# metz: disable-next-line"
KNOWN = {rule.value: rule for rule in WAIVABLE_RULES}


class DirectiveReason(StrEnum):
    MALFORMED = "malformed"
    BLANKET = "blanket"
    UNKNOWN_RULE = "unknown-rule"
    MISSING_DESCRIPTION = "missing-description"
    MISSING_WAIVER = "missing-waiver"


@dataclass(frozen=True, slots=True, kw_only=True)
class Waiver:
    location: Location
    rules: frozenset[RuleId]


@dataclass(frozen=True, slots=True, kw_only=True)
class Malformed:
    location: Location
    reason: DirectiveReason
    rule: str = ""


@dataclass(frozen=True, slots=True, kw_only=True)
class _Parts:
    location: Location
    text: str
    names: tuple[str, ...]
    description: str


def _rest(text: str) -> str:
    return text.removeprefix(PREFIX)


def _names(head: str) -> tuple[str, ...]:
    return tuple(name for name in (part.strip(SPACE) for part in head.split(",")) if name)


def _sides(rest: str) -> tuple[str, str]:
    found = SEPARATOR.search(rest)
    return (
        (rest, "") if found is None else (rest[: found.start()], rest[found.end() :].strip(SPACE))
    )


def _split(comment: Comment) -> _Parts:
    head, description = _sides(_rest(comment.text))
    location = Location(comment.line, comment.column)
    return _Parts(location=location, text=comment.text, names=_names(head), description=description)


def _bad(parts: _Parts, reason: DirectiveReason, rule: str = "") -> Malformed:
    return Malformed(location=parts.location, reason=reason, rule=rule)


def _starts(text: str) -> bool:
    return text.startswith(PREFIX)


def _shape(parts: _Parts) -> Malformed | None:
    glued = any("--" in name for name in parts.names)
    spaced = _starts(parts.text) and _rest(parts.text)[:1] in ("", " ")
    return None if spaced and not glued else _bad(parts, DirectiveReason.MALFORMED)


def _named(parts: _Parts) -> Malformed | None:
    return None if parts.names else _bad(parts, DirectiveReason.BLANKET)


def _known(parts: _Parts) -> Malformed | None:
    unknown = next((name for name in parts.names if name not in KNOWN), None)
    return None if unknown is None else _bad(parts, DirectiveReason.UNKNOWN_RULE, unknown)


def _described(parts: _Parts) -> Malformed | None:
    return None if parts.description else _bad(parts, DirectiveReason.MISSING_DESCRIPTION)


def _reasoned(parts: _Parts) -> Malformed | None:
    description = parts.description
    marked = description.startswith(WAIVER_MARKER)
    enough = (
        sum(char.isalnum() for char in description.removeprefix(WAIVER_MARKER)) >= MIN_REASON_LENGTH
    )
    return None if marked and enough else _bad(parts, DirectiveReason.MISSING_WAIVER)


CHECKS: tuple[Callable[[_Parts], Malformed | None], ...] = (
    _shape,
    _named,
    _known,
    _described,
    _reasoned,
)


def _waiver(parts: _Parts) -> Waiver:
    return Waiver(location=parts.location, rules=frozenset(KNOWN[name] for name in parts.names))


def parse_directive(comment: Comment) -> Waiver | Malformed | None:
    if not MARKER.search(comment.text):
        return None
    parts = _split(comment)
    failed = next((found for check in CHECKS if (found := check(parts))), None)
    return failed or _waiver(parts)


def waivers_in(comments: Sequence[Comment]) -> tuple[Waiver, ...]:
    parsed = (parse_directive(comment) for comment in comments)
    return tuple(found for found in parsed if isinstance(found, Waiver))
