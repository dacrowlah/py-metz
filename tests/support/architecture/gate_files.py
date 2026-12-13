from collections.abc import Iterable, Iterator
from pathlib import Path, PurePath

from tools.files import read_utf8
from tools.prove_gates.tree import listed_names

from tests.support.architecture.files import ROOT

STRAY_NAMES = frozenset(
    {
        ".basedpyright",
        ".gitignore",
        ".ignore",
        ".importlinter",
        ".pytest.ini",
        ".pytest.toml",
        ".ruff.toml",
        "conftest.py",
        "pyproject.toml",
        "pyrightconfig.json",
        "pytest.ini",
        "pytest.toml",
        "ruff.toml",
        "setup.cfg",
        "tox.ini",
    }
)
CACHES = (".import_linter_cache", ".pytest_cache", ".ruff_cache", "__pycache__")
SKIPPED = frozenset({".venv", "node_modules", ".git", ".preflight", *CACHES})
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


def _first_stray(parts: tuple[str, ...]) -> int | None:
    hits = [index for index, part in enumerate(parts) if part in STRAY_NAMES]
    return hits[0] if hits else None


def _prefix(parts: tuple[str, ...], index: int) -> str:
    prefix = PurePath(*parts[: index + 1])
    return prefix.as_posix()


def _stray_prefix(name: str) -> str | None:
    parts = PurePath(name).parts
    index = _first_stray(parts)
    skipped = index is None or not SKIPPED.isdisjoint(parts[:index])
    return None if index is None or skipped else _prefix(parts, index)


def _directory_stray(name: str) -> str | None:
    path = name.removesuffix("/")
    return None if not SKIPPED.isdisjoint(PurePath(path).parts) else path


def _entry_stray(root: Path, name: str) -> str | None:
    if (root / name).is_dir():
        return _directory_stray(name)
    return _stray_prefix(name)


def stray_gate_files(root: Path = ROOT) -> tuple[str, ...]:
    found = {_entry_stray(root, name) for name in listed_names(root)}
    return tuple(sorted(name for name in found if name is not None))


def ignored_text(root: Path = ROOT) -> str:
    path = root / GITIGNORE
    return read_utf8(path) if path.exists() else "\n".join(IGNORED)
