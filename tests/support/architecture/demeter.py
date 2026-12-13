import ast
from collections.abc import Sequence

from tests.support.architecture.files import ROOT, tree_findings

VALUE_METHODS = frozenset(
    {
        "strip",
        "lstrip",
        "rstrip",
        "split",
        "splitlines",
        "join",
        "encode",
        "decode",
        "startswith",
        "endswith",
        "replace",
        "lower",
        "upper",
        "casefold",
        "format",
        "partition",
        "find",
        "count",
        "isalnum",
        "isidentifier",
        "items",
        "keys",
        "values",
        "get",
    }
)
VALUE_CALLS = frozenset({"str", "sorted", "list", "tuple", "dict"})
FREE_ROOTS = frozenset({"self", "cls"})
VALUE_NODES = (
    ast.Constant,
    ast.JoinedStr,
    ast.ListComp,
    ast.SetComp,
    ast.DictComp,
    ast.GeneratorExp,
)


def _imported_modules(tree: ast.Module) -> frozenset[str]:
    names = (
        alias for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names
    )
    return frozenset((alias.asname or alias.name).split(".")[0] for alias in names)


def _root(node: ast.expr) -> ast.expr:
    return _root(node.value) if isinstance(node, ast.Attribute) else node


def _is_value_call(node: ast.expr) -> bool:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id in VALUE_CALLS
    )


def _is_value(receiver: ast.expr) -> bool:
    return isinstance(receiver, VALUE_NODES) or _is_value_call(receiver)


def _foreign_chain(receiver: ast.expr, free: frozenset[str]) -> bool:
    root = _root(receiver)
    return isinstance(receiver, ast.Attribute) and not (
        isinstance(root, ast.Name) and root.id in free
    )


def _is_super_call(node: ast.expr) -> bool:
    return (
        isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "super"
    )


def _exempt(func: ast.Attribute) -> bool:
    return _is_super_call(func.value) or (_is_value(func.value) and func.attr in VALUE_METHODS)


def _violates(call: ast.Call, free: frozenset[str]) -> bool:
    func = call.func
    if not isinstance(func, ast.Attribute) or _exempt(func):
        return False
    return isinstance(func.value, ast.Call) or _foreign_chain(func.value, free)


def demeter_violations(tree: ast.Module) -> tuple[int, ...]:
    free = FREE_ROOTS | _imported_modules(tree)
    calls = (node for node in ast.walk(tree) if isinstance(node, ast.Call))
    return tuple(sorted(call.lineno for call in calls if _violates(call, free)))


def _check(path: str, tree: ast.Module) -> tuple[str, ...]:
    return tuple(f"Law of Demeter: {path}:{line}" for line in demeter_violations(tree))


def demeter_findings(roots: Sequence[str]) -> tuple[str, ...]:
    found = (finding for root in roots for finding in tree_findings(ROOT / root, _check))
    return tuple(sorted(found))
