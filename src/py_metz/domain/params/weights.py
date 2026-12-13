import ast
from collections.abc import Iterable
from dataclasses import dataclass
from typing import TypeGuard

from py_metz.domain.functions import FunctionSite
from py_metz.domain.limits import BAG_SUFFIX
from py_metz.domain.params.annotations import last_part, subscript_members, type_names
from py_metz.domain.params.bags import BagShape, Fields, TypeCatalog

FREE_FIRST = ("self", "cls")
TUPLES = ("tuple", "Tuple")


@dataclass(frozen=True, slots=True, kw_only=True)
class ParamWeight:
    count: int
    uncountable: tuple[str, ...]


def _counted(count: int) -> ParamWeight:
    return ParamWeight(count=count, uncountable=())


def _cannot(name: str) -> ParamWeight:
    return ParamWeight(count=1, uncountable=(name,))


def _shaped(shape: BagShape | None, name: str) -> ParamWeight:
    return _counted(shape.count) if isinstance(shape, Fields) else _cannot(name)


def _uncountable(items: tuple[ParamWeight, ...]) -> tuple[str, ...]:
    return tuple(name for item in items for name in item.uncountable)


def _widest(items: Iterable[ParamWeight]) -> ParamWeight:
    found = tuple(items)
    unknown = _uncountable(found)
    counts = (item.count for item in found)
    return ParamWeight(count=1 if unknown else max(counts, default=1), uncountable=unknown)


def _total(items: Iterable[ParamWeight]) -> ParamWeight:
    found = tuple(items)
    return ParamWeight(count=sum(item.count for item in found), uncountable=_uncountable(found))


def _quoted(text: str) -> ast.expr | None:
    try:
        wrapped = ast.parse(f"({text}\n,)", mode="eval").body
    except (SyntaxError, RecursionError, MemoryError, ValueError):
        return None
    return wrapped.elts[0] if isinstance(wrapped, ast.Tuple) and len(wrapped.elts) == 1 else None


def _unquoted(annotation: ast.expr | None) -> ast.expr | None:
    if isinstance(annotation, ast.Constant) and isinstance(annotation.value, str):
        return _quoted(annotation.value) or annotation
    return annotation


def _annotated(written: ast.expr | None) -> ast.expr | None:
    annotation = _unquoted(written)
    if isinstance(annotation, ast.Subscript) and last_part(annotation.value) == "Annotated":
        members = subscript_members(annotation)
        return _annotated(members[0]) if members else annotation
    return annotation


def _single(node: ast.expr) -> ast.expr:
    return node.elts[0] if isinstance(node, ast.Tuple) and len(node.elts) == 1 else node


def _is_unpack(node: ast.expr | None) -> TypeGuard[ast.Subscript]:
    return isinstance(node, ast.Subscript) and last_part(node.value) == "Unpack"


def _unpacked_value(annotation: ast.expr | None) -> ast.expr | None:
    target = _annotated(annotation)
    if isinstance(target, ast.Starred):
        return _annotated(target.value)
    return _annotated(_single(target.slice)) if _is_unpack(target) else None


def _tuple_subscript(annotation: ast.expr | None) -> ast.Subscript | None:
    value = _unpacked_value(annotation)
    if isinstance(value, ast.Subscript) and last_part(value.value) in TUPLES:
        return value
    return None


def _is_open(member: ast.expr) -> bool:
    return isinstance(member, ast.Constant) and member.value is Ellipsis


def _elements(annotation: ast.expr | None) -> ParamWeight:
    subscript = _tuple_subscript(annotation)
    members = [] if subscript is None else subscript_members(subscript)
    return _counted(1 if subscript is None or any(map(_is_open, members)) else len(members))


def _written(target: ast.expr) -> str:
    base = target.value if isinstance(target, ast.Subscript) else target
    return (type_names(base) or (ast.unparse(base),))[0]


def _typed(target: ast.expr, catalog: TypeCatalog) -> ParamWeight:
    written = _written(_annotated(target) or target)
    shapes = catalog.typed_dicts
    return _shaped(shapes.get(written), written)


def _unpacked(annotation: ast.expr | None, catalog: TypeCatalog) -> ParamWeight:
    target = _annotated(annotation)
    return _typed(target.slice, catalog) if _is_unpack(target) else _counted(1)


class _Weigher:
    def __init__(self, site: FunctionSite, catalog: TypeCatalog) -> None:
        self._catalog = catalog
        self._scope = {**catalog.type_vars, **site.bounds}

    def annotated(self, annotation: ast.expr | None, seen: frozenset[str]) -> ParamWeight:
        return _widest(self._name(name, seen) for name in type_names(annotation))

    def _name(self, name: str, seen: frozenset[str]) -> ParamWeight:
        if name in seen:
            return _cannot(name)
        if name in self._scope:
            return _widest(self.annotated(b, seen | {name}) for b in self._scope[name])
        return self._bag(name)

    def _bag(self, name: str) -> ParamWeight:
        if not BAG_SUFFIX.search(name):
            return _counted(1)
        return _shaped(self._catalog.bags.get(name), name)


def _is_free(site: FunctionSite, positional: tuple[ast.arg, ...]) -> bool:
    return site.method and bool(positional) and positional[0].arg in FREE_FIRST


def _declared(site: FunctionSite) -> tuple[ast.arg, ...]:
    arguments = site.arguments
    positional = (*arguments.posonlyargs, *arguments.args)
    skip = 1 if _is_free(site, positional) else 0
    return (*positional[skip:], *arguments.kwonlyargs)


def _rest(arguments: ast.arguments, catalog: TypeCatalog) -> tuple[ParamWeight, ...]:
    star = [_elements(arguments.vararg.annotation)] if arguments.vararg else []
    double = [_unpacked(arguments.kwarg.annotation, catalog)] if arguments.kwarg else []
    return (*star, *double)


def weigh_parameters(site: FunctionSite, catalog: TypeCatalog) -> ParamWeight:
    weigher = _Weigher(site, catalog)
    named = (weigher.annotated(arg.annotation, frozenset()) for arg in _declared(site))
    return _total((*named, *_rest(site.arguments, catalog)))
