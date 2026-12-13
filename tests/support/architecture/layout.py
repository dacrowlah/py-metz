from collections.abc import Iterable
from pathlib import Path

LAYERS = ("domain", "application", "infrastructure", "presentation")
ENTRY_MODULES = ("__init__.py", "__main__.py", "composition_root.py")
ALLOWED = frozenset((*LAYERS, *ENTRY_MODULES, "__pycache__"))


def layout_problems(entries: Iterable[str]) -> tuple[str, ...]:
    return tuple(
        f"src/py_metz/{name} is not a layer or an entry module"
        for name in sorted(entries)
        if name not in ALLOWED
    )


def source_entries(package: Path) -> tuple[str, ...]:
    entries = tuple(entry.name for entry in package.iterdir())
    assert entries, f"no entries under {package}"
    return entries
