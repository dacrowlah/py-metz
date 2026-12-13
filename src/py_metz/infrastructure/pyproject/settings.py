import os
import tomllib
from pathlib import Path
from typing import TypeIs

from py_metz.application.errors import ConfigError
from py_metz.application.settings import DEFAULT_TEST_GLOBS, Settings

ENCODING = "utf-8-sig"
TEST_FILES_KEY = "test-files"
TEST_FILES_TYPE = "`test-files` must be a list of strings"


def _is_table(value: object) -> TypeIs[dict[str, object]]:
    return isinstance(value, dict)


def _is_list(value: object) -> TypeIs[list[object]]:
    return isinstance(value, list)


def load_settings(pyproject: Path) -> Settings:
    section = _section(_document(pyproject))
    _reject_unknown_keys(section)
    if TEST_FILES_KEY not in section:
        return Settings(test_globs=DEFAULT_TEST_GLOBS)
    return Settings(test_globs=_globs(section[TEST_FILES_KEY]))


def _reject_unknown_keys(section: dict[str, object]) -> None:
    for key in section:
        if key != TEST_FILES_KEY:
            raise ConfigError(f"unknown key `{key}`")


def _document(pyproject: Path) -> dict[str, object]:
    if not os.path.lexists(pyproject):
        return {}
    return _parse(pyproject)


def _parse(pyproject: Path) -> dict[str, object]:
    try:
        return tomllib.loads(pyproject.read_text(encoding=ENCODING))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as error:
        raise ConfigError(str(error)) from error


def _section(document: dict[str, object]) -> dict[str, object]:
    tool = document.get("tool")
    section: object = tool.get("py-metz", {}) if _is_table(tool) else {}
    if not _is_table(section):
        raise ConfigError("`[tool.py-metz]` must be a table")
    return section


def _globs(value: object) -> tuple[str, ...]:
    if _is_list(value):
        strings = tuple(item for item in value if isinstance(item, str))
        if len(strings) == len(value):
            return strings
    raise ConfigError(TEST_FILES_TYPE)
