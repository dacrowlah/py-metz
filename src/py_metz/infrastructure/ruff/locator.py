import os
import shutil
import sysconfig
from collections.abc import Sequence
from pathlib import Path

BINARY = "ruff"


def scripts_directories() -> tuple[Path, ...]:
    user = sysconfig.get_path("scripts", sysconfig.get_preferred_scheme("user"))
    return Path(sysconfig.get_path("scripts")), Path(user)


def _runnable(directory: Path) -> Path | None:
    candidate = directory / BINARY
    return candidate if candidate.is_file() and os.access(candidate, os.X_OK) else None


def locate_ruff(directories: Sequence[Path], path: str | None) -> Path | None:
    found = next(filter(None, map(_runnable, directories)), None)
    return found or _on_path(path)


def _is_absolute(entry: str) -> bool:
    candidate = Path(entry)
    return candidate.is_absolute()


def _absolute_entries(path: str | None) -> str:
    entries = path.split(os.pathsep) if path else ()
    return os.pathsep.join(filter(_is_absolute, entries))


def _on_path(path: str | None) -> Path | None:
    located = shutil.which(BINARY, path=_absolute_entries(path))
    return None if located is None else Path(located)
