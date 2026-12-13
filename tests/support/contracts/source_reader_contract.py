from collections.abc import Callable, Mapping

import pytest

from py_metz.application.errors import MissingPathError, NotPythonFileError
from py_metz.application.ports.source_reader import SourceReader

type ReaderFactory = Callable[[Mapping[str, str]], SourceReader]

SKIPPED_DIRS = {
    "pkg/.venv/x.py": "",
    "pkg/__pycache__/y.py": "",
    "pkg/node_modules/z.py": "",
    "pkg/a.py": "",
}


def lists_python_files_sorted(make: ReaderFactory) -> None:
    reader = make({"pkg/b.py": "", "pkg/a.py": "", "pkg/notes.txt": ""})
    assert reader.files_under(["pkg"]) == ("pkg/a.py", "pkg/b.py")


def skips_hidden_cache_and_node_modules_dirs(make: ReaderFactory) -> None:
    reader = make(SKIPPED_DIRS)
    assert reader.files_under(["pkg"]) == ("pkg/a.py",)


def scans_a_hidden_dir_named_explicitly(make: ReaderFactory) -> None:
    reader = make(SKIPPED_DIRS)
    assert reader.files_under(["pkg/.venv"]) == ("pkg/.venv/x.py",)


def lists_a_file_named_explicitly(make: ReaderFactory) -> None:
    reader = make({"pkg/a.py": ""})
    assert reader.files_under(["pkg/a.py"]) == ("pkg/a.py",)


def dedupes_overlapping_roots(make: ReaderFactory) -> None:
    reader = make({"pkg/a.py": ""})
    assert reader.files_under(["pkg", "pkg/a.py"]) == ("pkg/a.py",)


def normalizes_root_spelling(make: ReaderFactory) -> None:
    reader = make({"pkg/a.py": ""})
    assert reader.files_under(["./pkg/"]) == ("pkg/a.py",)


def lists_the_tree_from_dot(make: ReaderFactory) -> None:
    reader = make({"pkg/b.py": "", "a.py": ""})
    assert reader.files_under(["."]) == ("a.py", "pkg/b.py")


def raises_for_a_missing_root(make: ReaderFactory) -> None:
    reader = make({"pkg/a.py": ""})
    with pytest.raises(MissingPathError, match=r"^no such file or directory: nope$"):
        reader.files_under(["nope"])


def raises_for_a_named_non_python_file(make: ReaderFactory) -> None:
    reader = make({"pkg/notes.txt": ""})
    with pytest.raises(NotPythonFileError, match=r"^not a Python file: pkg/notes\.txt$"):
        reader.files_under(["pkg/notes.txt"])


def reads_text(make: ReaderFactory) -> None:
    reader = make({"pkg/a.py": "x = 1\n"})
    assert reader.read("pkg/a.py") == "x = 1\n"


def reads_every_line_ending_as_a_newline(make: ReaderFactory) -> None:
    reader = make({"pkg/a.py": "a\r\nb\rc\n"})
    assert reader.read("pkg/a.py") == "a\nb\nc\n"
