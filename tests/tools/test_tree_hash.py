from pathlib import Path

import pytest
from tools.process import run_tool
from tools.prove_gates.tree import cache_key, listed_files, tree_hash

from tests.support.repos import make_repo, write_files

FILES = {"a.txt": "one\n", "src/b.py": "two\n", "tools/c.py": "three\n"}


def test_listed_files_are_sorted_and_skip_ignored_files(tmp_path: Path) -> None:
    make_repo(tmp_path, {**FILES, ".gitignore": "ignored/\n", "ignored/x.txt": "x\n"})
    assert listed_files(tmp_path) == (".gitignore", "a.txt", "src/b.py", "tools/c.py")


def test_listed_files_skip_a_tracked_file_deleted_from_the_tree(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run_tool(("git", "add", "a.txt"), tmp_path)
    (tmp_path / "a.txt").unlink()
    assert listed_files(tmp_path) == ("src/b.py", "tools/c.py")


def test_listing_a_directory_that_is_not_a_repository_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="git ls-files failed"):
        listed_files(tmp_path)


def test_the_tree_hash_is_stable(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    assert tree_hash(tmp_path) == tree_hash(tmp_path)


def test_the_tree_hash_is_a_sha_256_digest(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    assert len(tree_hash(tmp_path)) == 64


def test_the_tree_hash_changes_with_content(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    before = tree_hash(tmp_path)
    write_files(tmp_path, {"a.txt": "changed\n"})
    assert tree_hash(tmp_path) != before


def test_the_tree_hash_changes_with_a_new_file(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    before = tree_hash(tmp_path)
    write_files(tmp_path, {"extra.txt": "x\n"})
    assert tree_hash(tmp_path) != before


def test_the_tree_hash_tells_a_moved_content_apart(tmp_path: Path) -> None:
    make_repo(tmp_path / "one", {"a.txt": "x\n"})
    make_repo(tmp_path / "two", {"b.txt": "x\n"})
    assert tree_hash(tmp_path / "one") != tree_hash(tmp_path / "two")


def test_the_tree_hash_tells_split_content_apart(tmp_path: Path) -> None:
    make_repo(tmp_path / "one", {"a": "bc", "d": ""})
    make_repo(tmp_path / "two", {"a": "b", "cd": ""})
    assert tree_hash(tmp_path / "one") != tree_hash(tmp_path / "two")


def test_the_cache_key_changes_when_a_matching_file_changes(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    before = cache_key(tmp_path, ["src/**", "a.txt"])
    write_files(tmp_path, {"src/b.py": "changed\n"})
    assert cache_key(tmp_path, ["src/**", "a.txt"]) != before


def test_the_cache_key_changes_when_a_named_file_changes(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    before = cache_key(tmp_path, ["src/**", "a.txt"])
    write_files(tmp_path, {"a.txt": "changed\n"})
    assert cache_key(tmp_path, ["src/**", "a.txt"]) != before


def test_the_cache_key_ignores_a_file_no_glob_matches(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    before = cache_key(tmp_path, ["src/**", "a.txt"])
    write_files(tmp_path, {"tools/c.py": "changed\n"})
    assert cache_key(tmp_path, ["src/**", "a.txt"]) == before


def test_the_cache_key_sees_a_new_nested_file(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    before = cache_key(tmp_path, ["src/**"])
    write_files(tmp_path, {"src/deep/er/d.py": "x\n"})
    assert cache_key(tmp_path, ["src/**"]) != before


def test_listed_files_keep_a_tracked_file_that_is_ignored(tmp_path: Path) -> None:
    make_repo(tmp_path, {**FILES, ".gitignore": "a.txt\n"})
    run_tool(("git", "add", "-f", "a.txt"), tmp_path)
    assert "a.txt" in listed_files(tmp_path)
