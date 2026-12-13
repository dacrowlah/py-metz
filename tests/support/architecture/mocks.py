import ast

from tests.support.architecture.files import ROOT, tree_findings

MOCK_MODULE = "unittest.mock"
BANNED_PARAMS = ("monkeypatch", "mocker")
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)

type Use = tuple[int, str]


def _is_mock_module(name: str) -> bool:
    return name == MOCK_MODULE or name.startswith(f"{MOCK_MODULE}.")


def _from_mock(module: str, names: list[ast.alias]) -> bool:
    imported = any(alias.name == "mock" for alias in names)
    return _is_mock_module(module) or (module == "unittest" and imported)


def _imports_mock(node: ast.Import | ast.ImportFrom) -> bool:
    if isinstance(node, ast.Import):
        return any(_is_mock_module(alias.name) for alias in node.names)
    return node.level == 0 and node.module is not None and _from_mock(node.module, node.names)


def _banned(node: ast.AST) -> tuple[ast.arg, ...]:
    if not isinstance(node, FUNCTIONS):
        return ()
    spec = node.args
    return tuple(
        a for a in (*spec.posonlyargs, *spec.args, *spec.kwonlyargs) if a.arg in BANNED_PARAMS
    )


def _import_nodes(tree: ast.Module) -> list[ast.Import | ast.ImportFrom]:
    return [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]


def _uses(tree: ast.Module) -> list[Use]:
    imports = [(n.lineno, MOCK_MODULE) for n in _import_nodes(tree) if _imports_mock(n)]
    params = [(a.lineno, a.arg) for node in ast.walk(tree) for a in _banned(node)]
    return sorted(imports + params)


def mock_problems(path: str, tree: ast.Module) -> tuple[str, ...]:
    return tuple(f"{path}:{line} uses {what}" for line, what in _uses(tree))


def mock_findings() -> tuple[str, ...]:
    return tree_findings(ROOT / "tests", mock_problems)
