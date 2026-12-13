import ast
from pathlib import Path

import pytest

from tests.support.architecture import (
    config_problems,
    demeter_violations,
    mock_problems,
    source_entries,
    vendor_problems,
)
from tests.support.architecture.files import parse_file
from tests.support.architecture.imports import layer_import_findings
from tests.support.architecture.jscpd import stray_configs

MALFORMED = "importlinter contracts malformed"


def _write(root: Path, name: str, text: str) -> None:
    target = root / name
    folder = target.parent
    folder.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def test_an_empty_contracts_table_is_malformed() -> None:
    config: dict[str, object] = {"tool": {"importlinter": {"contracts": {}}}}
    assert MALFORMED in config_problems(config)


def test_layer_imports_are_read_from_the_given_package(tmp_path: Path) -> None:
    _write(tmp_path, "domain/a.py", "import pathlib\n")
    _write(tmp_path, "domain/b.py", "import ast\n")
    _write(tmp_path, "other.py", "import pathlib\n")
    assert layer_import_findings("domain", tmp_path, tmp_path) == (
        "domain/a.py: domain imports pathlib",
    )


def test_stray_jscpd_configs_skip_tool_directories(tmp_path: Path) -> None:
    for name in (".venv", "node_modules", ".git", ".preflight", "pkg", "."):
        _write(tmp_path, f"{name}/.jscpd.json", "{}")
    assert sorted(stray_configs(tmp_path)) == [".jscpd.json", "pkg/.jscpd.json"]


def test_source_entries_name_what_the_package_holds(tmp_path: Path) -> None:
    _write(tmp_path, "domain/a.py", "")
    _write(tmp_path, "util.py", "")
    assert sorted(source_entries(tmp_path)) == ["domain", "util.py"]


def test_a_file_that_does_not_parse_names_itself(tmp_path: Path) -> None:
    _write(tmp_path, "bad.py", "def (:\n")
    with pytest.raises(SyntaxError) as raised:
        parse_file(tmp_path / "bad.py")
    assert raised.value.filename == str(tmp_path / "bad.py")


def test_importing_a_submodule_frees_its_package_root() -> None:
    tree = ast.parse("import os.path\nos.path.join('a')\n")
    assert demeter_violations(tree) == ()


def test_a_vendor_word_in_a_directory_outside_every_layer_is_not_flagged() -> None:
    assert vendor_problems("ruff_dir/clean.py", ast.parse("")) == ()


def test_only_the_unittest_mock_import_is_flagged() -> None:
    sources = (
        "from unittest import mock\n",
        "from helpers import mock\n",
        "from unittest import x\n",
    )
    assert [mock_problems("p.py", ast.parse(source)) for source in sources] == [
        ("p.py:1 uses unittest.mock",),
        (),
        (),
    ]
