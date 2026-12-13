import os
import sys
from pathlib import Path

from tools.process import ToolRun, run_tool, scrubbed_environment

from tests.support.architecture.files import ROOT, relative
from tests.support.repos import make_repo

SCRIPT = 'export GIT_DIR="$1" GIT_WORK_TREE="$2"; shift 2; exec "$@"'
PROBE = (
    "from tools.process import run_tool; "
    "print(run_tool(['sh', '-c', 'echo ${GIT_DIR-unset}']).output, end='')"
)
SAMPLES = (
    "tests/tools/test_plant_runner.py::test_the_copy_is_a_git_repository_so_git_lists_what_the_plant_added",
    "tests/tools/test_gate_details.py::test_a_directory_without_git_names_the_failed_command",
    "tests/tools/test_pre_commit.py::test_a_staged_forbidden_directive_blocks_the_commit",
    "tests/tools/test_prove_gates_cli.py::test_a_directory_that_is_not_a_repository_is_a_usage_error",
    "tests/tools/test_tree_hash.py::test_listing_a_directory_that_is_not_a_repository_is_an_error",
    "tests/architecture/test_gate_files.py::test_a_gitignore_inside_an_ignored_directory_is_not_a_stray",
)
HOOK_STATE = {
    "GIT_DIR": "/decoy/.git",
    "GIT_WORK_TREE": "/decoy",
    "GIT_INDEX_FILE": "/decoy/.git/index",
    "GIT_OBJECT_DIRECTORY": "/decoy/.git/objects",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES": "/decoy/alt",
    "GIT_COMMON_DIR": "/decoy/.git",
    "GIT_PREFIX": "sub/",
    "GIT_NAMESPACE": "ns",
    "GIT_CEILING_DIRECTORIES": "/decoy",
    "GIT_CONFIG": "/decoy/config",
    "GIT_CONFIG_PARAMETERS": "'core.bare=true'",
    "GIT_CONFIG_COUNT": "1",
    "GIT_CONFIG_KEY_0": "core.bare",
    "GIT_CONFIG_VALUE_0": "true",
}
KEPT = {"PATH": "/bin", "GIT_AUTHOR_NAME": "a", "GIT_LITERAL_PATHSPECS": "1"}


def _snapshot(repo: Path) -> tuple[str, list[str]]:
    git = repo / ".git"
    config = (git / "config").read_text(encoding="utf-8")
    return config, sorted(relative(path, git) for path in git.rglob("*"))


def _pytest_under_decoy(decoy: Path, selected: str) -> ToolRun:
    argv = ["sh", "-c", SCRIPT, "sh", str(decoy / ".git"), str(decoy)]
    return run_tool(
        [*argv, sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", selected], ROOT
    )


def test_the_scrubbed_environment_drops_every_repository_variable() -> None:
    assert scrubbed_environment({**HOOK_STATE, **KEPT}) == KEPT


def test_the_inherited_environment_is_scrubbed_too(tmp_path: Path) -> None:
    argv = ["sh", "-c", SCRIPT, "sh", "/x/.git", str(tmp_path), sys.executable, "-c", PROBE]
    assert run_tool(argv, ROOT, {**os.environ, "PYTHONPATH": str(ROOT)}) == ToolRun(0, "unset\n")


def test_the_suites_pass_and_leave_a_decoy_repository_alone(tmp_path: Path) -> None:
    decoy = make_repo(tmp_path, {"a.txt": "one\n"})
    before = _snapshot(decoy)
    runs = [_pytest_under_decoy(decoy, selected) for selected in SAMPLES]
    assert [run.code for run in runs] == [0] * len(SAMPLES)
    assert _snapshot(decoy) == before
