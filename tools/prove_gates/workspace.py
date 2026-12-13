import shutil
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.prove_gates.files import ensure_parent
from tools.prove_gates.plant import VENV
from tools.prove_gates.tree import listed_files


def _copy_file(root: Path, copy: Path, name: str) -> None:
    target = copy / name
    ensure_parent(target)
    shutil.copy2(root / name, target)


def _copy_tree(root: Path, copy: Path) -> None:
    for name in listed_files(root):
        _copy_file(root, copy, name)
    (copy / VENV).symlink_to(root.resolve() / VENV)


@contextmanager
def workspace(root: Path) -> Generator[Path]:
    with TemporaryDirectory(prefix="py-metz-plant-") as name:
        copy = Path(name)
        _copy_tree(root, copy)
        yield copy
