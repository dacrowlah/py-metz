import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import pytest
from tools.preflight import STAGES
from tools.process import ToolRun
from tools.prove_gates.plant import load_plant
from tools.prove_gates.runner import run_plant
from tools.prove_gates.workspace import init_repository

from tests.support.repos import make_repo

FILES = {
    ".gitignore": ".venv/\nignored.txt\n",
    ".venv/bin/python": "marker",
    "a.txt": "one\n",
    "ignored.txt": "ignored\n",
    "untracked.txt": "untracked\n",
}
PLANT = {"target": "a.txt", "mode": "create", "content": "planted\n", "stage": "lint"}


@dataclass(frozen=True)
class Call:
    argv: tuple[str, ...]
    cwd: Path
    env: Mapping[str, str] | None
    seen: str


class FakeRun:
    def __init__(self, probe: str, results: Sequence[ToolRun]) -> None:
        self.probe = probe
        self.results = list(results)
        self.calls: list[Call] = []

    def __call__(self, argv: Sequence[str], cwd: Path, env: Mapping[str, str] | None) -> ToolRun:
        path = cwd / self.probe
        seen = path.read_text(encoding="utf-8") if path.exists() else "<absent>"
        self.calls.append(Call(tuple(argv), cwd, env, seen))
        return self.results[len(self.calls) - 1]


def ok(output: str = "") -> ToolRun:
    return ToolRun(code=0, output=output)


def test_the_plant_is_applied_to_a_copy_and_the_stage_runs_there(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun("a.txt", [ok()])
    assert run_plant(load_plant("p", {**PLANT, "expect": "pass"}), tmp_path, run) is None
    call = run.calls[0]
    assert call.seen == "planted\n"
    assert call.argv == (f"{call.cwd}/.venv/bin/python", "-m", "tools.preflight", "--stage", "lint")


def test_the_real_tree_is_untouched_and_the_copy_is_deleted(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun("a.txt", [ok()])
    run_plant(load_plant("p", {**PLANT, "expect": "pass"}), tmp_path, run)
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "one\n"
    copy = run.calls[0].cwd
    assert copy != tmp_path
    assert not copy.exists()


def test_the_environment_puts_the_copy_first(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun("a.txt", [ok()])
    run_plant(load_plant("p", {**PLANT, "expect": "pass"}), tmp_path, run)
    call = run.calls[0]
    assert call.env is not None
    assert call.env["PATH"] == f"{call.cwd}/.venv/bin:{os.environ['PATH']}"
    assert call.env["PYTHONPATH"] == f"{call.cwd}/src:{call.cwd}"
    assert call.env["HOME"] == os.environ["HOME"]


def test_the_copy_holds_untracked_files(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun("untracked.txt", [ok()])
    run_plant(load_plant("p", {**PLANT, "expect": "pass"}), tmp_path, run)
    assert run.calls[0].seen == "untracked\n"


def test_the_copy_leaves_out_ignored_files(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun("ignored.txt", [ok()])
    run_plant(load_plant("p", {**PLANT, "expect": "pass"}), tmp_path, run)
    assert run.calls[0].seen == "<absent>"


def test_the_copy_links_the_real_virtual_environment(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun(".venv/bin/python", [ok()])
    run_plant(load_plant("p", {**PLANT, "expect": "pass"}), tmp_path, run)
    assert run.calls[0].seen == "marker"


def test_a_failing_plant_with_its_message_is_as_expected(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    plant = load_plant("p", {**PLANT, "expect": "fail", "message": "T201"})
    assert run_plant(plant, tmp_path, FakeRun("a.txt", [ToolRun(1, "T201 found")])) is None


def test_a_plant_that_behaves_wrongly_is_reported(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    plant = load_plant("p", {**PLANT, "expect": "fail", "message": "T201"})
    assert (
        run_plant(plant, tmp_path, FakeRun("a.txt", [ok()]))
        == "plant p: expected fail, exit 0, message missing"
    )


def test_the_star_stage_runs_every_stage_in_order(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun("a.txt", [ok()] * len(STAGES))
    run_plant(load_plant("p", {**PLANT, "stage": "*", "expect": "pass"}), tmp_path, run)
    assert [call.argv[-1] for call in run.calls] == list(STAGES)


def test_the_star_stage_stops_at_the_first_failure_and_joins_the_output(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun("a.txt", [ok("a"), ToolRun(3, "b"), ok("never")])
    plant = load_plant("p", {**PLANT, "stage": "*", "expect": "pass"})
    assert run_plant(plant, tmp_path, run) == "plant p: expected pass, exit 3, message missing"
    assert len(run.calls) == 2


def test_the_star_stage_passes_the_joined_output_to_the_check(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun("a.txt", [ok("alpha "), ToolRun(1, "beta")])
    plant = load_plant("p", {**PLANT, "stage": "*", "expect": "fail", "message": "alpha beta"})
    assert run_plant(plant, tmp_path, run) is None


def test_a_relative_root_links_the_virtual_environment_by_absolute_path(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun(".venv/bin/python", [ok()])
    run_plant(load_plant("p", {**PLANT, "expect": "pass"}), Path(os.path.relpath(tmp_path)), run)
    assert run.calls[0].seen == "marker"


def test_the_copy_is_a_git_repository_so_git_lists_what_the_plant_added(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun(".git/HEAD", [ok()])
    run_plant(load_plant("p", {**PLANT, "expect": "pass"}), tmp_path, run)
    seen = run.calls[0].seen
    assert seen.startswith("ref: refs/heads/")


def test_a_failed_git_init_names_the_command(tmp_path: Path) -> None:
    (tmp_path / ".git").write_text("not a repository\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match=r"^git init failed: fatal: invalid gitfile format"):
        init_repository(tmp_path)
