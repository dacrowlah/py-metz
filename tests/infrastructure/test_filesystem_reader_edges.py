import os
import shutil
from pathlib import Path

import pytest

from py_metz.application.errors import MissingPathError, NotPythonFileError, UnreadablePathError
from py_metz.application.ports.source_reader import Unreadable
from py_metz.infrastructure.filesystem.source_reader import FileSystemSourceReader

OUTSIDE = r"^no such file or directory: \.\./x$"


def test_the_parent_of_the_base_is_a_missing_path(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    reader = FileSystemSourceReader(tmp_path / "pkg")
    with pytest.raises(MissingPathError, match=r"^no such file or directory: \.\.$"):
        reader.files_under([".."])


def test_a_directory_whose_name_starts_with_dots_is_inside_the_base(tmp_path: Path) -> None:
    (tmp_path / "..pkg").mkdir()
    (tmp_path / "..pkg" / "a.py").write_text("")
    reader = FileSystemSourceReader(tmp_path)
    assert reader.files_under(["..pkg"]) == ("..pkg/a.py",)


def test_an_absolute_root_outside_the_base_is_a_missing_path(tmp_path: Path) -> None:
    (tmp_path / "x").mkdir()
    (tmp_path / "pkg").mkdir()
    reader = FileSystemSourceReader(tmp_path / "pkg")
    with pytest.raises(MissingPathError, match=OUTSIDE):
        reader.files_under([str(tmp_path / "x")])


def test_a_named_file_must_end_in_dot_py(tmp_path: Path) -> None:
    (tmp_path / "apy").write_text("")
    reader = FileSystemSourceReader(tmp_path)
    with pytest.raises(NotPythonFileError, match=r"^not a Python file: apy$"):
        reader.files_under(["apy"])


def test_a_symlinked_directory_named_as_a_root_is_walked(tmp_path: Path) -> None:
    (tmp_path / "real").mkdir()
    (tmp_path / "real" / "a.py").write_text("")
    (tmp_path / "link").symlink_to(tmp_path / "real")
    reader = FileSystemSourceReader(tmp_path)
    assert reader.files_under(["link"]) == ("link/a.py",)


def test_an_absolute_root_through_a_symlinked_alias_of_the_base(tmp_path: Path) -> None:
    (tmp_path / "real" / "pkg").mkdir(parents=True)
    (tmp_path / "real" / "pkg" / "a.py").write_text("")
    (tmp_path / "alias").symlink_to(tmp_path / "real")
    reader = FileSystemSourceReader(tmp_path / "real")
    assert reader.files_under([str(tmp_path / "alias" / "pkg")]) == ("pkg/a.py",)


def test_a_root_that_cannot_be_examined_is_an_unreadable_path(tmp_path: Path) -> None:
    reader = FileSystemSourceReader(tmp_path)
    with pytest.raises(UnreadablePathError, match=r"^cannot read a{300}: File name too long$"):
        reader.files_under(["a" * 300])


def test_a_fifo_named_like_a_file_is_unreadable_without_opening_it(tmp_path: Path) -> None:
    os.mkfifo(tmp_path / "f.py")
    reader = FileSystemSourceReader(tmp_path)
    assert reader.read("f.py") == Unreadable("not a regular file: f.py")


def nest_beyond_the_path_limit(top: Path) -> None:
    descriptor = os.open(top, os.O_RDONLY)
    for _ in range(20):
        os.mkdir("a" * 250, dir_fd=descriptor)
        deeper = os.open("a" * 250, os.O_RDONLY, dir_fd=descriptor)
        os.close(descriptor)
        descriptor = deeper
    os.close(descriptor)


def test_a_directory_that_cannot_be_scanned_is_an_unreadable_path(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    nest_beyond_the_path_limit(tmp_path / "pkg")
    reader = FileSystemSourceReader(tmp_path)
    expected = r"^cannot read pkg/(a{250}/)+a{250}: File name too long$"
    with pytest.raises(UnreadablePathError, match=expected):
        reader.files_under(["pkg"])
    shutil.rmtree(tmp_path / "pkg")


def test_a_base_reached_through_a_symlink_accepts_the_real_spelling(tmp_path: Path) -> None:
    (tmp_path / "real" / "pkg").mkdir(parents=True)
    (tmp_path / "real" / "pkg" / "a.py").write_text("")
    (tmp_path / "alias").symlink_to(tmp_path / "real")
    reader = FileSystemSourceReader(tmp_path / "alias")
    assert reader.files_under([str(tmp_path / "real" / "pkg")]) == ("pkg/a.py",)


def test_a_symlink_inside_the_base_keeps_its_own_name_under_an_alias(tmp_path: Path) -> None:
    (tmp_path / "real").mkdir()
    (tmp_path / "vendor").mkdir()
    (tmp_path / "vendor" / "v.py").write_text("")
    (tmp_path / "real" / "tests").symlink_to(tmp_path / "vendor")
    (tmp_path / "alias").symlink_to(tmp_path / "real")
    reader = FileSystemSourceReader(tmp_path / "alias")
    assert reader.files_under([str(tmp_path / "real" / "tests")]) == ("tests/v.py",)


def test_an_outward_file_link_named_through_an_alias_is_listed(tmp_path: Path) -> None:
    (tmp_path / "real").mkdir()
    (tmp_path / "outside.py").write_text("")
    (tmp_path / "real" / "lnk.py").symlink_to(tmp_path / "outside.py")
    (tmp_path / "alias").symlink_to(tmp_path / "real")
    reader = FileSystemSourceReader(tmp_path / "alias")
    assert reader.files_under([str(tmp_path / "real" / "lnk.py")]) == ("lnk.py",)


def test_listed_paths_are_sorted_whatever_the_discovery_order(tmp_path: Path) -> None:
    for number in range(12):
        (tmp_path / f"f{number:02d}.py").write_text("")
    reader = FileSystemSourceReader(tmp_path)
    assert reader.files_under(["."]) == tuple(f"f{number:02d}.py" for number in range(12))


def test_a_missing_root_outside_the_base_is_a_missing_path(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    reader = FileSystemSourceReader(tmp_path / "pkg")
    with pytest.raises(MissingPathError, match=r"^no such file or directory: \.\./nope$"):
        reader.files_under(["../nope"])


def test_the_alias_of_the_base_named_as_a_root_lists_the_base(tmp_path: Path) -> None:
    (tmp_path / "real" / "pkg").mkdir(parents=True)
    (tmp_path / "real" / "pkg" / "a.py").write_text("")
    (tmp_path / "alias").symlink_to(tmp_path / "real")
    reader = FileSystemSourceReader(tmp_path / "real")
    assert reader.files_under([str(tmp_path / "alias")]) == ("pkg/a.py",)


def test_an_outside_root_through_a_regular_file_is_a_missing_path(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "f.py").write_text("")
    reader = FileSystemSourceReader(tmp_path / "pkg")
    with pytest.raises(MissingPathError, match=r"^no such file or directory: \.\./out/f\.py/x$"):
        reader.files_under(["../out/f.py/x"])
