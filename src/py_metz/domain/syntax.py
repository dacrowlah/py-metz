import ast
import io
import tokenize
import warnings
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Comment:
    line: int
    column: int
    text: str


@dataclass(frozen=True, slots=True)
class ParsedModule:
    tree: ast.Module
    tokens: tuple[tokenize.TokenInfo, ...]
    comments: tuple[Comment, ...]
    lines: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ParseFailure:
    detail: str


@dataclass(frozen=True, slots=True)
class Remarks:
    comments: tuple[Comment, ...]
    strings: tuple[Comment, ...]


type Node = ast.stmt | ast.expr

STRINGS = frozenset({tokenize.STRING, tokenize.FSTRING_MIDDLE})


def _tokens(source: str) -> tuple[tokenize.TokenInfo, ...]:
    return tuple(tokenize.generate_tokens(io.StringIO(source).readline))


def _of_kind(tokens: tuple[tokenize.TokenInfo, ...], kinds: frozenset[int]) -> tuple[Comment, ...]:
    found = (token for token in tokens if token.type in kinds)
    return tuple(Comment(token.start[0], token.start[1] + 1, token.string) for token in found)


def _comments(tokens: tuple[tokenize.TokenInfo, ...]) -> tuple[Comment, ...]:
    return _of_kind(tokens, frozenset({tokenize.COMMENT}))


def _tree(source: str) -> ast.Module:
    with warnings.catch_warnings(action="ignore"):
        return ast.parse(source)


def _parsed(source: str) -> ParsedModule:
    tree = _tree(source)
    tokens = _tokens(source)
    return ParsedModule(tree, tokens, _comments(tokens), tuple(source.split("\n")))


def _source_remarks(source: str) -> Remarks:
    tokens = _tokens(source)
    return Remarks(_comments(tokens), _of_kind(tokens, STRINGS))


def _guarded[T](read: Callable[[str], T], source: str) -> T | ParseFailure:
    try:
        return read(source)
    except (SyntaxError, tokenize.TokenError, RecursionError, MemoryError) as error:
        return ParseFailure(str(error))


def parse_module(source: str) -> ParsedModule | ParseFailure:
    return _guarded(_parsed, source)


def read_remarks(source: str) -> Remarks | ParseFailure:
    return _guarded(_source_remarks, source)


def last_line(node: Node) -> int:
    return node.end_lineno or node.lineno


def _character_column(module: ParsedModule, line: int, byte_offset: int) -> int:
    encoded = module.lines[line - 1].encode()
    return len(encoded[:byte_offset].decode())


def start_of(module: ParsedModule, node: Node) -> tuple[int, int]:
    return node.lineno, _character_column(module, node.lineno, node.col_offset)


def end_of(module: ParsedModule, node: Node) -> tuple[int, int]:
    line = last_line(node)
    return line, _character_column(module, line, node.end_col_offset or 0)
