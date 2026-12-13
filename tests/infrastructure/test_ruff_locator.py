import os
import sysconfig
from pathlib import Path

from py_metz.infrastructure.ruff.locator import locate_ruff, scripts_directories
from tests.infrastructure.ruff_binary import stub_binary


def _dir(root: Path, name: str, *, with_ruff: bool) -> Path:
    directory = root / name
    directory.mkdir()
    if with_ruff:
        stub_binary(directory, "exit 0")
    return directory


def test_the_interpreter_scripts_directory_wins(tmp_path: Path) -> None:
    scripts = _dir(tmp_path, "scripts", with_ruff=True)
    user = _dir(tmp_path, "user", with_ruff=True)
    path = _dir(tmp_path, "path", with_ruff=True)
    assert locate_ruff((scripts, user), str(path)) == scripts / "ruff"


def test_the_user_scheme_scripts_directory_is_next(tmp_path: Path) -> None:
    scripts = _dir(tmp_path, "scripts", with_ruff=False)
    user = _dir(tmp_path, "user", with_ruff=True)
    path = _dir(tmp_path, "path", with_ruff=True)
    assert locate_ruff((scripts, user), str(path)) == user / "ruff"


def test_the_path_is_the_last_resort(tmp_path: Path) -> None:
    scripts = _dir(tmp_path, "scripts", with_ruff=False)
    user = _dir(tmp_path, "user", with_ruff=False)
    path = _dir(tmp_path, "path", with_ruff=True)
    assert locate_ruff((scripts, user), str(path)) == path / "ruff"


def test_the_path_is_searched_in_order(tmp_path: Path) -> None:
    first = _dir(tmp_path, "first", with_ruff=True)
    second = _dir(tmp_path, "second", with_ruff=True)
    assert locate_ruff((), os.pathsep.join((str(first), str(second)))) == first / "ruff"


def test_nothing_is_found_when_no_directory_holds_ruff(tmp_path: Path) -> None:
    scripts = _dir(tmp_path, "scripts", with_ruff=False)
    empty = _dir(tmp_path, "path", with_ruff=False)
    assert locate_ruff((scripts,), str(empty)) is None


def test_a_missing_path_variable_searches_only_the_directories(tmp_path: Path) -> None:
    scripts = _dir(tmp_path, "scripts", with_ruff=True)
    assert locate_ruff((scripts,), None) == scripts / "ruff"


def test_a_directory_without_the_executable_bit_is_skipped(tmp_path: Path) -> None:
    scripts = _dir(tmp_path, "scripts", with_ruff=True)
    (scripts / "ruff").chmod(0o644)
    assert locate_ruff((scripts,), None) is None


def test_the_default_directories_are_the_interpreter_and_the_user_scripts() -> None:
    user = sysconfig.get_path("scripts", sysconfig.get_preferred_scheme("user"))
    assert scripts_directories() == (Path(sysconfig.get_path("scripts")), Path(user))


def test_a_colon_in_a_scripts_directory_name_does_not_split_it(tmp_path: Path) -> None:
    colon = _dir(tmp_path, "a:b", with_ruff=True)
    user = _dir(tmp_path, "user", with_ruff=True)
    assert locate_ruff((colon, user), None) == colon / "ruff"


def test_a_directory_named_ruff_is_skipped(tmp_path: Path) -> None:
    scripts = _dir(tmp_path, "scripts", with_ruff=False)
    (scripts / "ruff").mkdir()
    path = _dir(tmp_path, "path", with_ruff=True)
    assert locate_ruff((scripts,), str(path)) == path / "ruff"


def test_an_empty_path_finds_nothing(tmp_path: Path) -> None:
    assert locate_ruff((_dir(tmp_path, "scripts", with_ruff=False),), "") is None


def test_relative_and_empty_path_entries_are_skipped(tmp_path: Path) -> None:
    relative = os.path.relpath(_dir(tmp_path, "relative", with_ruff=True))
    good = _dir(tmp_path, "good", with_ruff=True)
    path = os.pathsep.join(("", relative, str(good)))
    assert locate_ruff((), path) == good / "ruff"


def test_a_path_of_only_relative_entries_finds_nothing(tmp_path: Path) -> None:
    relative = os.path.relpath(_dir(tmp_path, "relative", with_ruff=True))
    assert locate_ruff((), relative) is None
