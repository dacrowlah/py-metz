import ast
from collections.abc import Callable, Sequence
from pathlib import Path

from tests.support.architecture.files import PACKAGE, ROOT, layer_dir, tree_findings

DOMAIN_ALLOWED = (
    "__future__",
    "ast",
    "tokenize",
    "token",
    "io",
    "re",
    "dataclasses",
    "enum",
    "typing",
    "collections",
    "collections.abc",
    "functools",
    "itertools",
    "warnings",
    "py_metz.domain",
)
APPLICATION_ALLOWED = (*DOMAIN_ALLOWED, "pathlib", "py_metz.application")
ALLOWED = {"domain": DOMAIN_ALLOWED, "application": APPLICATION_ALLOWED}


def _names(node: ast.AST) -> tuple[str, ...]:
    if isinstance(node, ast.Import):
        return tuple(alias.name for alias in node.names)
    if isinstance(node, ast.ImportFrom):
        return ("." * node.level + (node.module or ""),)
    return ()


def module_imports(tree: ast.Module) -> frozenset[str]:
    return frozenset(name for node in ast.walk(tree) for name in _names(node))


def _is_allowed(module: str, allowed: Sequence[str]) -> bool:
    return any(module == name or module.startswith(f"{name}.") for name in allowed)


def _rejected(tree: ast.Module, layer: str) -> list[str]:
    allowed = ALLOWED[layer]
    return sorted(name for name in module_imports(tree) if not _is_allowed(name, allowed))


def import_problems(path: str, layer: str, tree: ast.Module) -> tuple[str, ...]:
    return tuple(f"{path}: {layer} imports {name}" for name in _rejected(tree, layer))


def _layer_check(layer: str) -> Callable[[str, ast.Module], tuple[str, ...]]:
    def check(path: str, tree: ast.Module) -> tuple[str, ...]:
        return import_problems(path, layer, tree)

    return check


def layer_import_findings(
    layer: str, package: Path = PACKAGE, base: Path = ROOT
) -> tuple[str, ...]:
    return tree_findings(layer_dir(layer, package), _layer_check(layer), base)
