import json
from collections.abc import Mapping
from operator import attrgetter
from pathlib import Path

from tools.files import read_utf8
from tools.narrow import is_list, is_table
from tools.prove_gates.plant import Plant, load_plant

PLANTS = "tools/plants"
GATE_INPUTS = "tools/gate-inputs.json"


def _document(path: Path) -> Mapping[str, object]:
    document: object = json.loads(read_utf8(path))
    if is_table(document):
        return document
    raise ValueError(f"{path}: a plant file holds one JSON object")


def load_file(path: Path, name: str) -> Plant:
    return load_plant(name, _document(path))


def load_catalog(root: Path) -> tuple[Plant, ...]:
    files = (root / PLANTS).glob("*/*.json")
    plants = (load_file(file, f"{file.parent.name}/{file.stem}") for file in files)
    return tuple(sorted(plants, key=attrgetter("name")))


def load_globs(root: Path) -> tuple[str, ...]:
    globs: object = json.loads(read_utf8(root / GATE_INPUTS))
    if is_list(globs) and all(isinstance(each, str) for each in globs):
        return tuple(str(each) for each in globs)
    raise ValueError(f"{GATE_INPUTS} holds a JSON list of glob strings")
