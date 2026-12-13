from pathlib import Path

import pytest

from py_metz.application.errors import ConfigError
from py_metz.application.settings import Settings
from py_metz.infrastructure.pyproject.settings import load_settings

PREFIX = r"^invalid \[tool\.py-metz\] in pyproject\.toml: "
LIST_ERROR = PREFIX + r"`test-files` must be a list of strings$"


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "pyproject.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_a_missing_file_gives_the_defaults(tmp_path: Path) -> None:
    assert load_settings(tmp_path / "pyproject.toml") == Settings(test_globs=("**/test_*.py",))


def test_a_file_without_the_table_gives_the_defaults(tmp_path: Path) -> None:
    path = write(tmp_path, "[tool.ruff]\nline-length = 100\n")
    assert load_settings(path) == Settings(test_globs=("**/test_*.py",))


def test_test_files_are_read_in_order(tmp_path: Path) -> None:
    path = write(tmp_path, '[tool.py-metz]\ntest-files = ["tests/**/test_*.py", "x/*.py"]\n')
    assert load_settings(path) == Settings(test_globs=("tests/**/test_*.py", "x/*.py"))


def test_an_empty_list_means_no_test_files(tmp_path: Path) -> None:
    path = write(tmp_path, "[tool.py-metz]\ntest-files = []\n")
    assert load_settings(path) == Settings(test_globs=())


def test_an_unknown_key_is_a_config_error(tmp_path: Path) -> None:
    path = write(tmp_path, "[tool.py-metz]\nextra = 1\n")
    with pytest.raises(ConfigError, match=PREFIX + r"unknown key `extra`$"):
        load_settings(path)


@pytest.mark.parametrize("value", ['"x"', "[1]", '["a", 2]', "{}"])
def test_a_wrong_test_files_type_is_a_config_error(tmp_path: Path, value: str) -> None:
    path = write(tmp_path, f"[tool.py-metz]\ntest-files = {value}\n")
    with pytest.raises(ConfigError, match=LIST_ERROR):
        load_settings(path)


def test_a_non_table_section_is_a_config_error(tmp_path: Path) -> None:
    path = write(tmp_path, "[tool]\npy-metz = 1\n")
    with pytest.raises(ConfigError, match=PREFIX + r"`\[tool\.py-metz\]` must be a table$"):
        load_settings(path)


def test_invalid_toml_carries_the_parser_message(tmp_path: Path) -> None:
    path = write(tmp_path, "[tool.py-metz\n")
    with pytest.raises(
        ConfigError,
        match=PREFIX + r"Expected '\]' at the end of a table declaration \(at line 1, column 14\)$",
    ):
        load_settings(path)


def test_a_file_that_is_not_utf8_is_a_config_error(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_bytes(b"x = '\xff'\n")
    with pytest.raises(ConfigError, match=PREFIX + r"'utf-8' codec can't decode byte 0xff"):
        load_settings(tmp_path / "pyproject.toml")


def test_a_directory_in_place_of_the_file_is_a_config_error(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").mkdir()
    with pytest.raises(ConfigError, match=PREFIX + r"\[Errno 21\] Is a directory"):
        load_settings(tmp_path / "pyproject.toml")


def test_a_dangling_symlink_in_place_of_the_file_is_a_config_error(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").symlink_to(tmp_path / "missing.toml")
    with pytest.raises(ConfigError, match=PREFIX + r"\[Errno 2\] No such file or directory"):
        load_settings(tmp_path / "pyproject.toml")


def test_a_file_without_a_tool_table_gives_the_defaults(tmp_path: Path) -> None:
    path = write(tmp_path, '[project]\nname = "x"\n')
    assert load_settings(path) == Settings(test_globs=("**/test_*.py",))


def test_a_byte_order_mark_is_accepted(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_bytes(b"\xef\xbb\xbf[tool.py-metz]\ntest-files = []\n")
    assert load_settings(tmp_path / "pyproject.toml") == Settings(test_globs=())


def test_a_scalar_tool_entry_gives_the_defaults(tmp_path: Path) -> None:
    path = write(tmp_path, "tool = 1\n")
    assert load_settings(path) == Settings(test_globs=("**/test_*.py",))
