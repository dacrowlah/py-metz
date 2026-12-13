from pathlib import Path

from tools.narrow import dig
from tools.process import run_tool

from tests.support.architecture import (
    ROOT,
    gate_file_problems,
    ignored_text,
    project_config,
    python_files,
    stray_gate_files,
)
from tests.support.repos import make_repo, write_files

IGNORED = ".env\n.venv/\n.preflight/\ndist/\nmutants/\n__pycache__/\n.ruff_cache/\n"
PY_METZ = {"test-files": ["tests/**/test_*.py"]}
STRAY = "is not allowed: gate configuration lives in pyproject.toml"
STRAYS = ("tests/conftest.py", "ruff.toml", ".basedpyright", "src/.gitignore", "src/pyproject.toml")
STRAY_PROBLEMS = (
    f".basedpyright {STRAY}",
    f"ruff.toml {STRAY}",
    f"src/.gitignore {STRAY}",
    f"src/pyproject.toml {STRAY}",
    f"tests/conftest.py {STRAY}",
)


def test_the_pinned_files_and_no_strays_pass() -> None:
    assert gate_file_problems((".gitignore", "pyproject.toml"), IGNORED, PY_METZ) == ()


def test_each_stray_gate_file_is_reported_in_order() -> None:
    assert gate_file_problems(STRAYS, IGNORED, PY_METZ) == STRAY_PROBLEMS


def test_an_edited_gitignore_is_reported() -> None:
    edited = IGNORED + "src/py_metz/domain/limits.py\n"
    assert gate_file_problems((), edited, PY_METZ) == (".gitignore changed",)


def test_a_widened_test_file_list_is_reported() -> None:
    widened = {"test-files": ["tests/**/test_*.py", "src/py_metz/domain/limits.py"]}
    assert gate_file_problems((), IGNORED, widened) == ("[tool.py-metz] changed",)


def test_the_listing_finds_every_stray_name_and_skips_the_environment(tmp_path: Path) -> None:
    names = (
        "src/a.py",
        "ruff.toml",
        "tests/conftest.py",
        ".venv/pyrightconfig.json",
        ".basedpyright/b",
    )
    make_repo(tmp_path, dict.fromkeys(names, ""))
    make_repo(tmp_path, {".ruff_cache/.gitignore": "*"})
    assert sorted(stray_gate_files(tmp_path)) == [".basedpyright", "ruff.toml", "tests/conftest.py"]


def test_a_gitignore_inside_an_ignored_directory_is_not_a_stray(tmp_path: Path) -> None:
    make_repo(tmp_path, {".gitignore": "dist/\n.superpowers/\n", "dist/.gitignore": "*\n"})
    write_files(tmp_path, {".superpowers/sdd/.gitignore": "*\n", "tests/ruff.toml": ""})
    assert stray_gate_files(tmp_path) == (".gitignore", "tests/ruff.toml")


def test_a_tracked_stray_in_an_ignored_directory_is_still_reported(tmp_path: Path) -> None:
    make_repo(tmp_path, {".gitignore": "dist/\n", "dist/ruff.toml": ""})
    run_tool(("git", "add", "-f", "dist/ruff.toml"), tmp_path)
    assert stray_gate_files(tmp_path) == (".gitignore", "dist/ruff.toml")


def test_a_stray_in_a_mutants_directory_is_reported(tmp_path: Path) -> None:
    make_repo(tmp_path, {"tests/mutants/conftest.py": ""})
    assert stray_gate_files(tmp_path) == ("tests/mutants/conftest.py",)


def test_a_nested_repository_is_reported_as_a_stray(tmp_path: Path) -> None:
    make_repo(tmp_path / "tests" / "evil", {"conftest.py": ""})
    make_repo(tmp_path, {})
    assert stray_gate_files(tmp_path) == ("tests/evil",)


def test_a_linked_environment_directory_is_not_a_stray(tmp_path: Path) -> None:
    make_repo(tmp_path, {"real/x.txt": ""})
    (tmp_path / ".venv").symlink_to(tmp_path / "real")
    assert stray_gate_files(tmp_path) == ()


def test_a_present_gitignore_is_read(tmp_path: Path) -> None:
    (tmp_path / ".gitignore").write_text("dist/\n", encoding="utf-8")
    assert ignored_text(tmp_path) == "dist/\n"


def test_a_missing_gitignore_reads_as_the_pinned_list(tmp_path: Path) -> None:
    assert ignored_text(tmp_path) == IGNORED.rstrip("\n")


def _is_ascii(path: Path) -> bool:
    data = path.read_bytes()
    return data.isascii()


def test_every_python_file_is_plain_ascii() -> None:
    files = (path for name in ("src", "tests", "tools") for path in python_files(ROOT / name))
    assert [str(path) for path in files if not _is_ascii(path)] == []


def test_the_repository_gate_files_are_pinned() -> None:
    py_metz = dig(project_config(), ("tool", "py-metz"))
    assert gate_file_problems(stray_gate_files(), ignored_text(), py_metz) == ()
