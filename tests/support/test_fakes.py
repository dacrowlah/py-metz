from py_metz.application.ports.formatter import Formatted
from py_metz.application.ports.source_reader import Unreadable
from tests.support.contracts.formatter_contract import (
    reports_a_syntax_error_as_unformattable,
    returns_formatted_source_unchanged,
)
from tests.support.contracts.source_reader_contract import (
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
from tests.support.fakes import FakeFormatter, InMemorySourceReader


def test_fake_reader_lists_python_files_sorted() -> None:
    lists_python_files_sorted(InMemorySourceReader)


def test_fake_reader_skips_hidden_cache_and_node_modules_dirs() -> None:
    skips_hidden_cache_and_node_modules_dirs(InMemorySourceReader)


def test_fake_reader_scans_a_hidden_dir_named_explicitly() -> None:
    scans_a_hidden_dir_named_explicitly(InMemorySourceReader)


def test_fake_reader_lists_a_file_named_explicitly() -> None:
    lists_a_file_named_explicitly(InMemorySourceReader)


def test_fake_reader_dedupes_overlapping_roots() -> None:
    dedupes_overlapping_roots(InMemorySourceReader)


def test_fake_reader_normalizes_root_spelling() -> None:
    normalizes_root_spelling(InMemorySourceReader)


def test_fake_reader_lists_the_tree_from_dot() -> None:
    lists_the_tree_from_dot(InMemorySourceReader)


def test_fake_reader_raises_for_a_missing_root() -> None:
    raises_for_a_missing_root(InMemorySourceReader)


def test_fake_reader_raises_for_a_named_non_python_file() -> None:
    raises_for_a_named_non_python_file(InMemorySourceReader)


def test_fake_reader_reads_text() -> None:
    reads_text(InMemorySourceReader)


def test_fake_formatter_returns_formatted_source_unchanged() -> None:
    returns_formatted_source_unchanged(FakeFormatter)


def test_fake_formatter_reports_a_syntax_error_as_unformattable() -> None:
    reports_a_syntax_error_as_unformattable(FakeFormatter)


def test_fake_reader_reads_none_as_unreadable() -> None:
    reader = InMemorySourceReader({"a.py": None})
    assert reader.read("a.py") == Unreadable("fake: unreadable")


def test_fake_formatter_applies_a_listed_reformat() -> None:
    formatter = FakeFormatter({"a.py": "y = 2\n"})
    assert formatter.format("a.py", "y=2\n") == Formatted("y = 2\n")


def test_fake_reader_reads_every_line_ending_as_a_newline() -> None:
    reads_every_line_ending_as_a_newline(InMemorySourceReader)
