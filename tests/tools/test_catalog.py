import json
from pathlib import Path

import pytest
from tools.prove_gates.catalog import load_catalog, load_file, load_globs

from tests.support.repos import write_files

PLANT = {"target": "a.txt", "mode": "delete", "stage": "lint", "expect": "pass"}


def test_the_catalog_names_each_plant_by_gate_and_file_name(tmp_path: Path) -> None:
    write_files(
        tmp_path,
        {
            "tools/plants/lint/b.json": json.dumps(PLANT),
            "tools/plants/format/a.json": json.dumps(PLANT),
            "tools/plants/format/a-b.json": json.dumps(PLANT),
            "tools/plants/format/notes.txt": "ignored",
        },
    )
    assert [plant.name for plant in load_catalog(tmp_path)] == ["format/a", "format/a-b", "lint/b"]


def test_a_plant_file_that_is_not_an_object_is_rejected(tmp_path: Path) -> None:
    write_files(tmp_path, {"p.json": "[1]"})
    with pytest.raises(ValueError, match="a plant file holds one JSON object"):
        load_file(tmp_path / "p.json", "p")


def test_a_plant_file_is_loaded_under_the_given_name(tmp_path: Path) -> None:
    write_files(tmp_path, {"p.json": json.dumps(PLANT)})
    assert load_file(tmp_path / "p.json", "given").name == "given"


def test_the_gate_inputs_are_a_list_of_globs(tmp_path: Path) -> None:
    write_files(tmp_path, {"tools/gate-inputs.json": '["a/**", "b.toml"]'})
    assert load_globs(tmp_path) == ("a/**", "b.toml")


@pytest.mark.parametrize("text", ['{"a": 1}', '["a", 1]', '"a"'])
def test_gate_inputs_that_are_not_a_list_of_strings_are_rejected(tmp_path: Path, text: str) -> None:
    write_files(tmp_path, {"tools/gate-inputs.json": text})
    with pytest.raises(ValueError, match="holds a JSON list of glob strings"):
        load_globs(tmp_path)
