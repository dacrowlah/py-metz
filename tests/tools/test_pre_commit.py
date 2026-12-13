import os
import shutil
from pathlib import Path

from tools.process import ToolRun, run_tool

from tests.support.architecture.files import ROOT
from tests.support.repos import make_repo, write_files

GOOD = "def f() -> None:\n    pass\n"
BAD = "def f(a: int, b: int, c: int, d: int, e: int) -> None:\n    pass\n"
UNFORMATTED = "x  =  1\n"
PASSED = ToolRun(code=0, output="1 file already formatted\nAll checks passed!\n")
FINDING = (
    "m.py:1:1 max-params f takes 5 parameters counting option-bag fields (max 4)."
    " Introduce a parameter object.\n1 problem(s)\n"
)
HOOK = ROOT / ".githooks" / "pre-commit"


def _repo(tmp_path: Path, files: dict[str, str]) -> Path:
    project = {"pyproject.toml": (ROOT / "pyproject.toml").read_text(encoding="utf-8")}
    project["uv.lock"] = (ROOT / "uv.lock").read_text(encoding="utf-8")
    repo = make_repo(tmp_path, {**project, **files})
    (repo / ".venv").symlink_to(ROOT / ".venv")
    return repo


def _stage(repo: Path, *names: str) -> None:
    run_tool(("git", "add", "--", *names), repo)


def _hook(repo: Path, **extra: str) -> ToolRun:
    env = {k: v for k, v in os.environ.items() if k != "UV_NATIVE_TLS"}
    env |= {"UV_NO_SYNC": "1", "UV_OFFLINE": "1", **extra}
    return run_tool(("sh", str(HOOK)), repo, env)


def test_a_commit_with_no_python_files_passes(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"notes.txt": "hello\n"})
    _stage(repo, "notes.txt")
    assert _hook(repo) == ToolRun(code=0, output="")


def test_the_staged_text_is_linted_not_the_working_tree(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"m.py": BAD})
    _stage(repo, "m.py")
    write_files(repo, {"m.py": GOOD})
    done = _hook(repo)
    assert done == ToolRun(code=1, output=PASSED.output + FINDING)


def test_a_clean_staged_text_passes_whatever_the_working_tree_holds(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"m.py": GOOD})
    _stage(repo, "m.py")
    write_files(repo, {"m.py": UNFORMATTED})
    assert _hook(repo) == PASSED


def test_a_staged_file_name_with_a_space_is_checked(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"my module.py": UNFORMATTED})
    _stage(repo, "my module.py")
    done = _hook(repo)
    assert (done.code, "--> my module.py:1:3" in done.output) == (1, True)


def test_an_unstaged_bad_file_is_not_checked(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"a.py": GOOD, "b.py": BAD})
    _stage(repo, "a.py")
    assert _hook(repo) == PASSED


def test_a_staged_type_change_is_checked(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"real.py": GOOD})
    (repo / "m.py").symlink_to("real.py")
    _stage(repo, "real.py", "m.py")
    ident = ("-c", "user.name=t", "-c", "user.email=t@example.com")
    run_tool(("git", *ident, "commit", "-q", "-m", "x", "--no-verify"), repo)
    (repo / "m.py").unlink()
    write_files(repo, {"m.py": BAD})
    _stage(repo, "m.py")
    done = _hook(repo)
    assert (done.code, "m.py:1:1 max-params" in done.output) == (1, True)


def test_a_staged_deletion_is_not_checked(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"gone.py": GOOD})
    _stage(repo, "gone.py")
    ident = ("-c", "user.name=t", "-c", "user.email=t@example.com")
    run_tool(("git", *ident, "commit", "-q", "-m", "x", "--no-verify"), repo)
    run_tool(("git", "rm", "-q", "gone.py"), repo)
    assert _hook(repo) == ToolRun(code=0, output="")


def test_a_glob_pathspec_setting_does_not_hide_a_nested_file(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"pkg/deep.py": BAD})
    _stage(repo, "pkg/deep.py")
    done = _hook(repo, GIT_GLOB_PATHSPECS="1")
    assert (done.code, "pkg/deep.py:1:1 max-params" in done.output) == (1, True)


def test_the_staged_linter_checks_staged_text_not_the_working_tree_linter(tmp_path: Path) -> None:
    source = (ROOT / "src" / "py_metz" / "domain" / "limits.py").read_text(encoding="utf-8")
    loose = source.replace("function=5, params=4", "function=5, params=40", 1)
    package = tmp_path / "src"
    shutil.copytree(ROOT / "src", package, ignore=shutil.ignore_patterns("__pycache__"))
    repo = _repo(tmp_path, {"src/py_metz/domain/limits.py": loose, "m.py": BAD})
    _stage(repo, "src", "m.py", "pyproject.toml")
    done = _hook(repo)
    assert done == ToolRun(code=0, output="50 files already formatted\nAll checks passed!\n")


def test_a_literal_pathspec_setting_does_not_hide_a_staged_file(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"m.py": BAD})
    _stage(repo, "m.py")
    done = _hook(repo, GIT_LITERAL_PATHSPECS="1")
    assert (done.code, "m.py:1:1 max-params" in done.output) == (1, True)


def test_a_relative_tmpdir_leaves_nothing_in_the_working_tree(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"m.py": BAD})
    (repo / "rel").mkdir()
    _stage(repo, "m.py")
    done = _hook(repo, TMPDIR="rel")
    leftovers = sorted(entry.name for entry in (repo / "rel").iterdir())
    assert (done.code, leftovers) == (1, [])


def test_a_staged_forbidden_directive_blocks_the_commit(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"m.py": "x: int = 1  # type: ignore\n"})
    _stage(repo, "m.py")
    done = _hook(repo)
    assert (done.code, "m.py:1:13 directives" in done.output) == (1, True)


def test_the_pre_commit_hook_is_executable() -> None:
    assert os.access(HOOK, os.X_OK)
