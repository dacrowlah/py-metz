from collections.abc import Mapping
from pathlib import Path

from py_metz.infrastructure.filesystem.source_reader import FileSystemSourceReader
from tests.support.contracts.source_reader_contract import (
    ReaderFactory,
    dedupes_overlapping_roots,
    lists_a_file_named_explicitly,
    lists_python_files_sorted,
    lists_the_tree_from_dot,
    normalizes_root_spelling,
    raises_for_a_missing_root,
    raises_for_a_named_non_python_file,
    reads_every_line_ending_as_a_newline,
    reads_text,
    scans_a_hidden_dir_named_explicitly,
    skips_hidden_cache_and_node_modules_dirs,
)


def factory(root: Path) -> ReaderFactory:
    def make(files: Mapping[str, str]) -> FileSystemSourceReader:
        for name, text in files.items():
            target = root / name
            folder = target.parent
            folder.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        return FileSystemSourceReader(root)

    return make


def test_lists_python_files_sorted(tmp_path: Path) -> None:
    lists_python_files_sorted(factory(tmp_path))


def test_skips_hidden_cache_and_node_modules_dirs(tmp_path: Path) -> None:
    skips_hidden_cache_and_node_modules_dirs(factory(tmp_path))


def test_scans_a_hidden_dir_named_explicitly(tmp_path: Path) -> None:
    scans_a_hidden_dir_named_explicitly(factory(tmp_path))


def test_lists_a_file_named_explicitly(tmp_path: Path) -> None:
    lists_a_file_named_explicitly(factory(tmp_path))


def test_dedupes_overlapping_roots(tmp_path: Path) -> None:
    dedupes_overlapping_roots(factory(tmp_path))


def test_normalizes_root_spelling(tmp_path: Path) -> None:
    normalizes_root_spelling(factory(tmp_path))


def test_lists_the_tree_from_dot(tmp_path: Path) -> None:
    lists_the_tree_from_dot(factory(tmp_path))


def test_raises_for_a_missing_root(tmp_path: Path) -> None:
    raises_for_a_missing_root(factory(tmp_path))


def test_raises_for_a_named_non_python_file(tmp_path: Path) -> None:
    raises_for_a_named_non_python_file(factory(tmp_path))


def test_reads_text(tmp_path: Path) -> None:
    reads_text(factory(tmp_path))


def test_reads_every_line_ending_as_a_newline(tmp_path: Path) -> None:
    reads_every_line_ending_as_a_newline(factory(tmp_path))
