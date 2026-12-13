from pathlib import Path


def _make(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)


def ensure_parent(path: Path) -> None:
    _make(path.parent)
