import ast
import itertools
import tokenize
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass

from py_metz.domain.lines import TokenRange
from py_metz.domain.problem import Location
from py_metz.domain.statics import is_static, static_names
from py_metz.domain.syntax import ParsedModule, end_of, start_of

type Bounds = Mapping[str, tuple[ast.expr, ...]]
type Measured = ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda

LAMBDA_NAME = "(lambda)"
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
MEASURED = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
SCOPES = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
NAMED_PARAMS = (ast.TypeVar, ast.ParamSpec, ast.TypeVarTuple)
DEPTH = {"(": 1, "[": 1, "{": 1, ")": -1, "]": -1, "}": -1}


@dataclass(frozen=True, slots=True, kw_only=True)
class FunctionSite:
    name: str
    location: Location
    body: TokenRange
    arguments: ast.arguments
    method: bool
    bounds: Mapping[str, tuple[ast.expr, ...]]


def _bound(param: ast.type_param) -> tuple[ast.expr, ...]:
    bound = param.bound if isinstance(param, ast.TypeVar) else None
    if bound is None:
        return ()
    return tuple(bound.elts) if isinstance(bound, ast.Tuple) else (bound,)


def _scope_bounds(node: ast.AST, outer: Bounds) -> Bounds:
    if not isinstance(node, SCOPES):
        return outer
    own = {
        param.name: _bound(param) for param in node.type_params if isinstance(param, NAMED_PARAMS)
    }
    return {**outer, **own}


def _defaults(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[ast.expr, ...]:
    keyword = (default for default in node.args.kw_defaults if default is not None)
    return (*node.args.defaults, *keyword)


def _outside_nodes(node: ast.AST) -> tuple[ast.expr, ...]:
    if isinstance(node, FUNCTIONS):
        return (*node.decorator_list, *_defaults(node))
    return tuple(node.decorator_list) if isinstance(node, ast.ClassDef) else ()


def _is_method(node: Measured, parent: ast.AST, statics: frozenset[str]) -> bool:
    is_def = isinstance(node, FUNCTIONS)
    return is_def and isinstance(parent, ast.ClassDef) and not is_static(node, statics)


def _name(node: Measured) -> str:
    return node.name if isinstance(node, FUNCTIONS) else LAMBDA_NAME


def _depth_change(token: tokenize.TokenInfo) -> int:
    return DEPTH.get(token.string, 0) if token.type == tokenize.OP else 0


def _is_header_colon(token: tokenize.TokenInfo, depth: int) -> bool:
    return depth == 0 and token.type == tokenize.OP and token.string == ":"


def _colon_end(token: tokenize.TokenInfo, depth: int) -> tuple[int, int] | None:
    return token.end if _is_header_colon(token, depth) else None


def _header_end(tokens: Sequence[tokenize.TokenInfo]) -> tuple[int, int]:
    depths = itertools.accumulate(map(_depth_change, tokens))
    return next(end for end in map(_colon_end, tokens, depths) if end)


def _by_location(site: FunctionSite) -> Location:
    return site.location


class _Sites:
    def __init__(self, module: ParsedModule) -> None:
        self._module = module
        self._outside: dict[int, Bounds] = {}
        self._statics = static_names(module.tree)
        names = (pair for pair in enumerate(module.tokens) if pair[1].type == tokenize.NAME)
        self._index = {token.start: index for index, token in names}

    def walk(self, node: ast.AST, bounds: Bounds) -> Iterator[FunctionSite]:
        for child in ast.iter_child_nodes(node):
            self._outside.update(dict.fromkeys(map(id, _outside_nodes(child)), bounds))
            here = self._outside.get(id(child), _scope_bounds(child, bounds))
            yield from self._sites(child, node, here)
            yield from self.walk(child, here)

    def _sites(self, node: ast.AST, parent: ast.AST, bounds: Bounds) -> tuple[FunctionSite, ...]:
        if not isinstance(node, MEASURED):
            return ()
        return (self._build(node, self._body(node), parent, bounds),)

    def _build(
        self, node: Measured, body: TokenRange, parent: ast.AST, bounds: Bounds
    ) -> FunctionSite:
        name, at = _name(node), self._location(node)
        method = _is_method(node, parent, self._statics)
        return FunctionSite(
            name=name, location=at, body=body, arguments=node.args, method=method, bounds=bounds
        )

    def _keyword(self, node: Measured) -> int:
        return self._index[start_of(self._module, node)]

    def _location(self, node: Measured) -> Location:
        token = self._module.tokens[self._keyword(node)]
        return Location(token.start[0], token.start[1] + 1)

    def _body(self, node: Measured) -> TokenRange:
        if isinstance(node, ast.Lambda):
            return self._span(node.body)
        start = _header_end(self._module.tokens[self._keyword(node) :])
        return TokenRange(start=start, end=end_of(self._module, node))

    def _span(self, node: ast.expr) -> TokenRange:
        return TokenRange(start=start_of(self._module, node), end=end_of(self._module, node))


def function_sites(module: ParsedModule) -> tuple[FunctionSite, ...]:
    sites = _Sites(module)
    return tuple(sorted(sites.walk(module.tree, {}), key=_by_location))
