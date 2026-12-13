import json
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest
from tools.process import ToolRun
from tools.prove_gates.cli import main
from tools.prove_gates.plant import load_plant
from tools.prove_gates.tree import tree_hash

from tests.support.repos import make_repo, write_files

type Capture = pytest.CaptureFixture[str]

# sha256 of the printf output "a.txt NUL 4 NUL one LF", "src/b.py ...", "tools/c.py ..." joined.
TREE_DIGEST = "8292eae60600f85ab4f2a95c6099c6edc198e6a112510e0509e2e7756b6f0c97"
FILES = {"a.txt": "one\n", "src/b.py": "two\n", "tools/c.py": "three\n"}
PLANT = {"target": "a.txt", "mode": "create", "stage": "lint", "expect": "fail", "message": "boom"}
PASS = {"target": "src/x.py", "mode": "create", "stage": "lint", "expect": "pass"}
TWO_PLANTS = {
    ".gitignore": ".venv/\n",
    ".venv/bin/python": "",
    "tools/plants/lint/one.json": json.dumps(PLANT),
    "tools/plants/lint/two.json": json.dumps(PLANT),
}


def _silent(_argv: Sequence[str], _cwd: Path, _env: Mapping[str, str] | None) -> ToolRun:
    return ToolRun(code=0, output="")


def test_the_tree_hash_joins_entries_without_a_separator(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    assert tree_hash(tmp_path) == TREE_DIGEST


def test_a_plant_without_find_or_message_defaults_both_to_empty() -> None:
    plant = load_plant("p", PASS)
    assert (plant.find, plant.message) == ("", "")


def test_a_target_outside_the_copy_is_refused_with_its_reason() -> None:
    with pytest.raises(ValueError, match="plant p") as raised:
        load_plant("p", {**PASS, "target": "../x"})
    assert str(raised.value) == "plant p: the target must stay inside the copy and outside .venv"


def test_an_unknown_mode_lists_the_modes() -> None:
    with pytest.raises(ValueError, match="mode") as raised:
        load_plant("p", {**PASS, "mode": "bogus"})
    assert str(raised.value) == "plant field mode must be one of create, append, replace, delete"


def test_every_failing_plant_is_printed_on_its_own_line(tmp_path: Path, capsys: Capture) -> None:
    make_repo(tmp_path, TWO_PLANTS)
    assert main(["--all"], _silent, tmp_path) == 1
    assert capsys.readouterr().out == (
        "plant lint/one: expected fail, exit 0, message missing\n"
        "plant lint/two: expected fail, exit 0, message missing\n"
        "2 plant problem(s)\n"
    )


def test_a_directory_without_git_names_the_failed_command(tmp_path: Path, capsys: Capture) -> None:
    write_files(tmp_path, TWO_PLANTS)
    assert main(["--if-needed"], _silent, tmp_path) == 2
    out = capsys.readouterr().out
    assert out.startswith("git rev-parse failed: ")
