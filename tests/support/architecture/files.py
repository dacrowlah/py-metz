import ast
from collections.abc import Callable
from pathlib import Path

from tools.files import read_utf8

HERE = Path(__file__)
ROOT = HERE.resolve().parents[3]
PACKAGE = ROOT / "src" / "py_metz"
FIXTURES = ROOT / "tests" / "architecture" / "fixtures"


def python_files(root: Path) -> tuple[Path, ...]:
    found = tuple(sorted(root.rglob("*.py")))
    assert found, f"no Python files under {root}"
    return found


def parse_file(path: Path) -> ast.Module:
    return ast.parse(read_utf8(path), filename=str(path))


def fixture_tree(name: str) -> ast.Module:
    return parse_file(FIXTURES / f"{name}.pyfixture")


def relative(path: Path, base: Path = ROOT) -> str:
    inside = path.relative_to(base)
    return inside.as_posix()


def layer_dir(layer: str, package: Path = PACKAGE) -> Path:
    return package / layer


def tree_findings(
    root: Path, check: Callable[[str, ast.Module], tuple[str, ...]], base: Path = ROOT
) -> tuple[str, ...]:
    return tuple(
        problem
        for file in python_files(root)
        for problem in check(relative(file, base), parse_file(file))
    )
