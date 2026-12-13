import tokenize
from collections.abc import Sequence
from dataclasses import dataclass

from py_metz.domain.exclusions import excluded_lines
from py_metz.domain.functions import FunctionSite, function_sites
from py_metz.domain.lines import countable_lines, tokens_in
from py_metz.domain.syntax import ParsedModule

NOT_CODE = frozenset({tokenize.COMMENT, tokenize.NL, tokenize.ENCODING})


@dataclass(frozen=True, slots=True, kw_only=True)
class FunctionMeasure:
    site: FunctionSite
    lines: int


@dataclass(frozen=True, slots=True, kw_only=True)
class ModuleMeasure:
    file_lines: int
    first_code_line: int
    functions: tuple[FunctionMeasure, ...]


def _first_code_line(tokens: Sequence[tokenize.TokenInfo]) -> int:
    return next(token.start[0] for token in tokens if token.type not in NOT_CODE)


def _measure(site: FunctionSite, module: ParsedModule, excluded: frozenset[int]) -> FunctionMeasure:
    body = countable_lines(tokens_in(module.tokens, site.body))
    return FunctionMeasure(site=site, lines=len(body - excluded))


def measure_module(module: ParsedModule) -> ModuleMeasure:
    excluded = excluded_lines(module)
    functions = tuple(_measure(site, module, excluded) for site in function_sites(module))
    file_lines = len(countable_lines(module.tokens) - excluded)
    return ModuleMeasure(
        file_lines=file_lines, first_code_line=_first_code_line(module.tokens), functions=functions
    )
