import os
from collections.abc import Iterable, Iterator
from pathlib import Path

from tools.files import read_utf8

from tests.support.architecture.files import ROOT, relative

STRAY_NAMES = frozenset(
    {
        ".basedpyright",
        ".gitignore",
        ".importlinter",
        ".ruff.toml",
        "conftest.py",
        "pyproject.toml",
        "pyrightconfig.json",
        "pytest.ini",
        "ruff.toml",
        "setup.cfg",
        "tox.ini",
    }
)
CACHES = (".import_linter_cache", ".pytest_cache", ".ruff_cache", "__pycache__")
SKIPPED = frozenset({".venv", "node_modules", ".git", ".preflight", "mutants", *CACHES})
GITIGNORE = ".gitignore"
ROOT_ONLY = frozenset({GITIGNORE, "pyproject.toml"})
IGNORED = (".env", ".venv/", ".preflight/", "dist/", "mutants/", "__pycache__/", ".ruff_cache/")
PY_METZ = {"test-files": ["tests/**/test_*.py"]}


def _strays(paths: Iterable[str]) -> Iterator[str]:
    strays = sorted(path for path in paths if path not in ROOT_ONLY)
    return (f"{path} is not allowed: gate configuration lives in pyproject.toml" for path in strays)


def gate_file_problems(paths: Iterable[str], ignored: str, py_metz: object) -> tuple[str, ...]:
    stray = _strays(paths)
    edited = () if tuple(ignored.splitlines()) == IGNORED else (f"{GITIGNORE} changed",)
    widened = () if py_metz == PY_METZ else ("[tool.py-metz] changed",)
    return (*stray, *edited, *widened)


def _found(root: Path) -> Iterator[Path]:
    for folder, folders, files in os.walk(root):
        folders[:] = [name for name in folders if name not in SKIPPED]
        yield from (Path(folder, name) for name in (*folders, *files) if name in STRAY_NAMES)


def stray_gate_files(root: Path = ROOT) -> tuple[str, ...]:
    return tuple(relative(path, root) for path in _found(root))


def ignored_text(root: Path = ROOT) -> str:
    path = root / GITIGNORE
    return read_utf8(path) if path.exists() else "\n".join(IGNORED)
