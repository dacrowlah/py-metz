import tokenize
from collections.abc import Iterator, Sequence
from dataclasses import dataclass

from py_metz.domain.whitespace import SPACE

CLOSERS: frozenset[str] = frozenset({")", "]", "}", ";", ","})
NEVER_COUNTED = frozenset(
    {
        tokenize.COMMENT,
        tokenize.NL,
        tokenize.NEWLINE,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.ENDMARKER,
        tokenize.ENCODING,
    }
)


@dataclass(frozen=True, slots=True, kw_only=True)
class TokenRange:
    start: tuple[int, int]
    end: tuple[int, int]


def _is_countable(token: tokenize.TokenInfo) -> bool:
    if token.type in NEVER_COUNTED:
        return False
    return not (token.type == tokenize.OP and token.string in CLOSERS)


def _token_lines(token: tokenize.TokenInfo) -> Iterator[int]:
    text = token.string
    segments = enumerate(text.split("\n"))
    return (token.start[0] + index for index, segment in segments if segment.strip(SPACE))


def countable_lines(tokens: Sequence[tokenize.TokenInfo]) -> frozenset[int]:
    countable = (token for token in tokens if _is_countable(token))
    return frozenset(line for token in countable for line in _token_lines(token))


def tokens_in(
    tokens: Sequence[tokenize.TokenInfo], span: TokenRange
) -> tuple[tokenize.TokenInfo, ...]:
    return tuple(token for token in tokens if span.start <= token.start < span.end)
