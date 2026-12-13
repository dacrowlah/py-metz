from pathlib import Path

import pytest

from tests.support.architecture import PACKAGE, layout_problems, source_entries

ENTRIES = (
    "domain",
    "application",
    "infrastructure",
    "presentation",
    "__init__.py",
    "__main__.py",
    "composition_root.py",
    "helpers",
)


def test_layout_checker_flags_an_extra_subpackage() -> None:
    assert layout_problems(ENTRIES) == ("src/py_metz/helpers is not a layer or an entry module",)


def test_layout_checker_skips_pycache() -> None:
    assert layout_problems(("domain", "__pycache__")) == ()


def test_layout_checker_flags_an_extra_module() -> None:
    assert layout_problems(("util.py",)) == (
        "src/py_metz/util.py is not a layer or an entry module",
    )


def test_source_tree_holds_only_layers_and_entry_modules() -> None:
    assert layout_problems(source_entries(PACKAGE)) == ()


def test_reading_no_entries_fails(tmp_path: Path) -> None:
    with pytest.raises(AssertionError, match="no entries"):
        source_entries(tmp_path)
