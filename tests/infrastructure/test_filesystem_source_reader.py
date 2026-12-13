from pathlib import Path

import pytest

from py_metz.application.errors import MissingPathError
from py_metz.application.finding import Finding
from py_metz.application.lint_paths import lint_paths
from py_metz.application.ports.source_reader import Unreadable
from py_metz.application.settings import DEFAULT_TEST_GLOBS, Settings, limits_for
from py_metz.domain.limits import Limits
from py_metz.domain.problem import Location, Problem, RuleId
from py_metz.infrastructure.filesystem.source_reader import FileSystemSourceReader
from tests.support.fakes import FakeFormatter

FIVE_PARAMS = "def f(a: int, b: int, c: int, d: int, e: int) -> None:"
FIVE_MESSAGE = (
    "f takes 5 parameters counting option-bag fields (max 4). Introduce a parameter object."
)
INVALID_UTF8 = "'utf-8' codec can't decode byte 0xff in position 5: invalid start byte"


def test_bom_and_crlf_read_like_plain_lf(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_bytes(b"\xef\xbb\xbfx = 1\r\ny = 2\r\n")
    reader = FileSystemSourceReader(tmp_path)
    assert reader.read("a.py") == "x = 1\ny = 2\n"


def test_a_bare_cr_reads_as_lf(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_bytes(b"x = 1\ry = 2\r")
    reader = FileSystemSourceReader(tmp_path)
    assert reader.read("a.py") == "x = 1\ny = 2\n"


def test_a_bare_cr_file_lints_like_an_lf_file(tmp_path: Path) -> None:
    source = f"# note\r{FIVE_PARAMS}\r    pass\r"
    (tmp_path / "m.py").write_bytes(source.encode())
    problem = Problem(rule=RuleId.MAX_PARAMS, location=Location(2, 1), message=FIVE_MESSAGE)
    found = lint_paths(
        ["m.py"],
        FileSystemSourceReader(tmp_path),
        FakeFormatter(),
        Settings(test_globs=DEFAULT_TEST_GLOBS),
    )
    assert found == (Finding(path="m.py", problem=problem),)


def test_invalid_utf8_is_unreadable(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_bytes(b"x = '\xff'\n")
    reader = FileSystemSourceReader(tmp_path)
    assert reader.read("a.py") == Unreadable(INVALID_UTF8)


def test_a_directory_named_like_a_file_is_unreadable(tmp_path: Path) -> None:
    (tmp_path / "d.py").mkdir()
    reader = FileSystemSourceReader(tmp_path)
    assert reader.read("d.py") == Unreadable("not a regular file: d.py")


def test_dangling_symlink_is_listed_and_unreadable(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "gone.py").symlink_to(tmp_path / "missing.py")
    reader = FileSystemSourceReader(tmp_path)
    assert reader.files_under(["pkg"]) == ("pkg/gone.py",)
    assert reader.read("pkg/gone.py") == Unreadable("not a regular file: pkg/gone.py")


def test_symlinked_directory_loop_terminates(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "a.py").write_text("")
    (tmp_path / "pkg" / "loop").symlink_to(tmp_path / "pkg")
    reader = FileSystemSourceReader(tmp_path)
    assert reader.files_under(["pkg"]) == ("pkg/a.py",)


def test_a_directory_named_like_a_file_is_walked_not_listed(tmp_path: Path) -> None:
    (tmp_path / "d.py").mkdir()
    (tmp_path / "d.py" / "a.py").write_text("")
    reader = FileSystemSourceReader(tmp_path)
    assert reader.files_under(["."]) == ("d.py/a.py",)


def test_listed_paths_are_relative_to_the_base_with_posix_separators(tmp_path: Path) -> None:
    (tmp_path / "tests" / "unit").mkdir(parents=True)
    (tmp_path / "tests" / "unit" / "test_a.py").write_text("")
    reader = FileSystemSourceReader(tmp_path)
    spellings = ["./tests/", "tests/unit/../unit", str(tmp_path / "tests"), "."]
    assert [reader.files_under([root]) for root in spellings] == [("tests/unit/test_a.py",)] * 4


def test_a_listed_path_matches_a_configured_test_glob(tmp_path: Path) -> None:
    (tmp_path / "tests" / "unit").mkdir(parents=True)
    (tmp_path / "tests" / "unit" / "test_a.py").write_text("")
    reader = FileSystemSourceReader(tmp_path)
    paths = reader.files_under(["./tests"])
    assert limits_for(paths[0], Settings(test_globs=("tests/**/test_*.py",))) == Limits(
        file=150, function=10, params=4
    )


@pytest.mark.parametrize("root", ["../x", "../x/a.py", "pkg/../../x"])
def test_an_existing_root_outside_the_base_is_a_missing_path(tmp_path: Path, root: str) -> None:
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "a.py").write_text("")
    (tmp_path / "pkg").mkdir()
    reader = FileSystemSourceReader(tmp_path / "pkg")
    with pytest.raises(MissingPathError, match=r"^no such file or directory: \.\./x"):
        reader.files_under([root])


def test_a_dangling_symlink_named_as_a_root_is_listed(tmp_path: Path) -> None:
    (tmp_path / "gone.py").symlink_to(tmp_path / "missing.py")
    reader = FileSystemSourceReader(tmp_path)
    assert reader.files_under(["gone.py"]) == ("gone.py",)
    assert reader.read("gone.py") == Unreadable("not a regular file: gone.py")


def test_a_name_too_long_to_open_is_unreadable(tmp_path: Path) -> None:
    reader = FileSystemSourceReader(tmp_path)
    found = reader.read("a" * 300)
    assert found == Unreadable(f"File name too long: {'a' * 300}")
