import re
from pathlib import Path

import pytest
from tools.prove_gates.apply import apply_plant
from tools.prove_gates.plant import Plant, load_plant

from tests.support.repos import write_files


def planted(mode: str, content: str = "", find: str = "", encoding: str = "utf-8") -> Plant:
    document = {"target": "a/b.txt", "mode": mode, "content": content, "find": find}
    return load_plant("p", {**document, "stage": "lint", "expect": "pass", "encoding": encoding})


def test_create_writes_the_file_and_its_directories(tmp_path: Path) -> None:
    apply_plant(planted("create", "x=1\n"), tmp_path)
    assert (tmp_path / "a" / "b.txt").read_text(encoding="utf-8") == "x=1\n"


def test_create_replaces_an_existing_file(tmp_path: Path) -> None:
    write_files(tmp_path, {"a/b.txt": "old\n"})
    apply_plant(planted("create", "new\n"), tmp_path)
    assert (tmp_path / "a" / "b.txt").read_text(encoding="utf-8") == "new\n"


def test_create_with_latin_1_writes_one_byte_per_code_point(tmp_path: Path) -> None:
    apply_plant(planted("create", f'x = "{chr(255)}"\n', encoding="latin-1"), tmp_path)
    assert (tmp_path / "a" / "b.txt").read_bytes() == b'x = "\xff"\n'


def test_append_adds_to_the_end(tmp_path: Path) -> None:
    write_files(tmp_path, {"a/b.txt": "one\n"})
    apply_plant(planted("append", "two\n"), tmp_path)
    assert (tmp_path / "a" / "b.txt").read_text(encoding="utf-8") == "one\ntwo\n"


def test_replace_changes_the_first_occurrence_only(tmp_path: Path) -> None:
    write_files(tmp_path, {"a/b.txt": "k = 1\nk = 1\n"})
    apply_plant(planted("replace", "k = 2", "k = 1"), tmp_path)
    assert (tmp_path / "a" / "b.txt").read_text(encoding="utf-8") == "k = 2\nk = 1\n"


def test_replace_of_text_that_is_absent_is_an_error(tmp_path: Path) -> None:
    write_files(tmp_path, {"a/b.txt": "one\n"})
    with pytest.raises(ValueError, match=re.escape("plant p: 'zzz' is not in a/b.txt")):
        apply_plant(planted("replace", "x", "zzz"), tmp_path)


def test_delete_removes_a_file(tmp_path: Path) -> None:
    write_files(tmp_path, {"a/b.txt": "one\n"})
    apply_plant(planted("delete"), tmp_path)
    assert not (tmp_path / "a" / "b.txt").exists()


def test_delete_removes_a_directory_tree(tmp_path: Path) -> None:
    write_files(tmp_path, {"a/b.txt/c.txt": "one\n"})
    apply_plant(planted("delete"), tmp_path)
    assert not (tmp_path / "a" / "b.txt").exists()
