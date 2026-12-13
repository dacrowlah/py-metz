import ast
from collections.abc import Iterator

STATIC = "staticmethod"
STATICS = frozenset({STATIC, "abstractstaticmethod"})


def _last_name(node: ast.expr) -> str | None:
    if isinstance(node, ast.Attribute):
        return node.attr
    return node.id if isinstance(node, ast.Name) else None


def _target(target: ast.expr) -> Iterator[str]:
    if isinstance(target, ast.Name):
        yield target.id


def _assigned(node: ast.AST) -> Iterator[str]:
    if isinstance(node, ast.Assign) and _last_name(node.value) == STATIC:
        yield from (target.id for target in node.targets if isinstance(target, ast.Name))
    if isinstance(node, ast.AnnAssign) and node.value and _last_name(node.value) == STATIC:
        yield from _target(node.target)


def _aliases(node: ast.AST) -> Iterator[str]:
    yield from _assigned(node)
    if isinstance(node, ast.ImportFrom):
        yield from (item.asname or item.name for item in node.names if item.name == STATIC)


def static_names(tree: ast.Module) -> frozenset[str]:
    return frozenset({*STATICS, *(name for node in ast.walk(tree) for name in _aliases(node))})


def is_static(node: ast.FunctionDef | ast.AsyncFunctionDef, statics: frozenset[str]) -> bool:
    return any(_last_name(decorator) in statics for decorator in node.decorator_list)
