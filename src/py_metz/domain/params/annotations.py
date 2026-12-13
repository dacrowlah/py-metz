import ast
from functools import singledispatch

from py_metz.domain.limits import BAG_SUFFIX

LEADING = {"Optional": 1, "Annotated": 1, "Union": None}


def dotted_name(node: ast.expr) -> str | None:
    if isinstance(node, ast.Attribute):
        base = dotted_name(node.value)
        return None if base is None else f"{base}.{node.attr}"
    return node.id if isinstance(node, ast.Name) else None


def last_part(node: ast.expr) -> str | None:
    name = dotted_name(node)
    return None if name is None else name.split(".")[-1]


def _flat(nodes: tuple[ast.expr, ...] | list[ast.expr]) -> tuple[str, ...]:
    return tuple(name for node in nodes for name in type_names(node))


def _parsed(text: str) -> tuple[str, ...]:
    try:
        return type_names(ast.parse(text, mode="eval").body)
    except (SyntaxError, RecursionError):
        return ()


def subscript_members(node: ast.Subscript) -> list[ast.expr]:
    inner = node.slice
    return inner.elts if isinstance(inner, ast.Tuple) else [inner]


@singledispatch
def type_names(_annotation: ast.expr | None) -> tuple[str, ...]:
    return ()


@type_names.register
def _name(annotation: ast.Name) -> tuple[str, ...]:
    return (annotation.id,)


@type_names.register
def _attribute(annotation: ast.Attribute) -> tuple[str, ...]:
    dotted = dotted_name(annotation)
    return () if dotted is None else (dotted,)


@type_names.register
def _constant(annotation: ast.Constant) -> tuple[str, ...]:
    text = annotation.value
    return _parsed(text) if isinstance(text, str) else ()


@type_names.register
def _tuple(annotation: ast.Tuple) -> tuple[str, ...]:
    return _flat(annotation.elts)


def _operands(node: ast.expr) -> list[ast.expr]:
    found: list[ast.expr] = []
    while isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        found.append(node.right)
        node = node.left
    return [node, *reversed(found)]


@type_names.register
def _union(annotation: ast.BinOp) -> tuple[str, ...]:
    if not isinstance(annotation.op, ast.BitOr):
        return ()
    return _flat(_operands(annotation))


@type_names.register
def _subscript(annotation: ast.Subscript) -> tuple[str, ...]:
    wrapper = last_part(annotation.value)
    if wrapper in LEADING:
        return _flat(subscript_members(annotation)[: LEADING[wrapper]])
    return type_names(annotation.value) if wrapper and BAG_SUFFIX.search(wrapper) else ()
