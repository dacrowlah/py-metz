from pathlib import Path

import pytest

from tests.support.architecture import python_files


def test_python_files_are_sorted_and_only_py(tmp_path: Path) -> None:
    (tmp_path / "b.py").write_text("", encoding="utf-8")
    (tmp_path / "a.py").write_text("", encoding="utf-8")
    (tmp_path / "c.pyfixture").write_text("", encoding="utf-8")
    assert python_files(tmp_path) == (tmp_path / "a.py", tmp_path / "b.py")


def test_python_files_fail_when_none_are_found(tmp_path: Path) -> None:
    with pytest.raises(AssertionError, match="no Python files"):
        python_files(tmp_path)
