import ast
from pathlib import PurePosixPath

from tests.support.architecture.files import layer_dir, tree_findings

VENDOR_WORDS = ("ruff", "toml", "pyproject", "subprocess")
LAYERS = ("domain", "application", "presentation")
DEFINITIONS = (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)


def _defined_names(tree: ast.Module) -> tuple[str, ...]:
    return tuple(node.name for node in ast.walk(tree) if isinstance(node, DEFINITIONS))


def _below_layer(parts: tuple[str, ...]) -> tuple[str, ...]:
    layers = [index for index, part in enumerate(parts) if part in LAYERS]
    below = parts[layers[0] + 1 :] if layers else ()
    return below or parts[-1:]


def _names(path: str, tree: ast.Module) -> tuple[str, ...]:
    below = _below_layer(PurePosixPath(path).parts)
    return (*below[:-1], below[-1], *_defined_names(tree))


def _words_in(name: str) -> tuple[str, ...]:
    return tuple(word for word in VENDOR_WORDS if word in name.lower())


def vendor_problems(path: str, tree: ast.Module) -> tuple[str, ...]:
    words = (word for name in _names(path, tree) for word in _words_in(name))
    return tuple(f"vendor word {word} in {path}" for word in words)


def vendor_findings() -> tuple[str, ...]:
    return tuple(
        problem for layer in LAYERS for problem in tree_findings(layer_dir(layer), vendor_problems)
    )
