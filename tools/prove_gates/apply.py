import shutil
from collections.abc import Callable
from pathlib import Path

from tools.prove_gates.files import ensure_parent
from tools.prove_gates.plant import Mode, Plant


def _create(plant: Plant, path: Path) -> None:
    ensure_parent(path)
    path.write_bytes(plant.encoded(plant.content))


def _append(plant: Plant, path: Path) -> None:
    with path.open("ab") as handle:
        handle.write(plant.encoded(plant.content))


def _replace(plant: Plant, path: Path) -> None:
    text = plant.decoded(path.read_bytes())
    if plant.find not in text:
        raise ValueError(f"plant {plant.name}: {plant.find!r} is not in {plant.target}")
    changed = text.replace(plant.find, plant.content, 1)
    path.write_bytes(plant.encoded(changed))


def _delete(_plant: Plant, path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


APPLIERS: dict[Mode, Callable[[Plant, Path], None]] = {
    "create": _create,
    "append": _append,
    "replace": _replace,
    "delete": _delete,
}


def apply_plant(plant: Plant, root: Path) -> None:
    APPLIERS[plant.mode](plant, root / plant.target)
