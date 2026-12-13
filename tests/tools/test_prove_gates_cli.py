import json
from collections.abc import Mapping, Sequence
from pathlib import Path

import pytest
from tools.process import ToolRun
from tools.prove_gates.cli import USAGE, main

from tests.support.repos import make_repo, write_files

type Capture = pytest.CaptureFixture[str]

PLANT = {"target": "a.txt", "mode": "create", "stage": "lint", "expect": "fail", "message": "boom"}
FILES = {
    ".gitignore": ".venv/\n",
    ".venv/bin/python": "",
    "a.txt": "one\n",
    "src/code.py": "x = 1\n",
    "tools/gate-inputs.json": '["src/**"]',
    "tools/plants/lint/one.json": json.dumps(PLANT),
}
SUCCESS = "ok lint/one\nall plants behaved as expected; real tree unchanged\n"
BOOM = ToolRun(code=1, output="boom")


class FakeRun:
    def __init__(self, result: ToolRun, stray: Path | None = None) -> None:
        self.result = result
        self.stray = stray
        self.calls = 0

    def __call__(self, _argv: Sequence[str], _cwd: Path, _env: Mapping[str, str] | None) -> ToolRun:
        self.calls += 1
        if self.stray is not None:
            self.stray.write_text("changed\n", encoding="utf-8")
        return self.result


def test_all_plants_behaving_prints_the_success_line(tmp_path: Path, capsys: Capture) -> None:
    make_repo(tmp_path, FILES)
    assert main(["--all"], FakeRun(BOOM), tmp_path) == 0
    assert capsys.readouterr().out == SUCCESS


def test_a_plant_that_misbehaves_fails_the_run(tmp_path: Path, capsys: Capture) -> None:
    make_repo(tmp_path, FILES)
    assert main(["--all"], FakeRun(ToolRun(code=0, output="")), tmp_path) == 1
    assert capsys.readouterr().out == (
        "plant lint/one: expected fail, exit 0, message missing\n1 plant problem(s)\n"
    )


def test_a_change_to_the_real_tree_fails_the_run(tmp_path: Path, capsys: Capture) -> None:
    make_repo(tmp_path, FILES)
    assert main(["--all"], FakeRun(BOOM, tmp_path / "a.txt"), tmp_path) == 1
    assert capsys.readouterr().out == (
        "ok lint/one\nreal tree changed during the plant run\n1 plant problem(s)\n"
    )


def test_one_plant_file_runs_from_any_path_under_its_file_name(
    tmp_path: Path, capsys: Capture
) -> None:
    make_repo(tmp_path / "repo", FILES)
    write_files(tmp_path, {"elsewhere/odd.json": json.dumps(PLANT)})
    run = FakeRun(BOOM)
    assert main(["--plant", str(tmp_path / "elsewhere" / "odd.json")], run, tmp_path / "repo") == 0
    assert capsys.readouterr().out == SUCCESS.replace("lint/one", "odd")
    assert run.calls == 1


@pytest.mark.parametrize(
    "argv",
    [[], ["--bogus"], ["--plant"], ["--all", "extra"], ["--plant", "a", "b"], ["--if-needed", "x"]],
)
def test_a_usage_error_prints_the_usage(argv: list[str], capsys: Capture) -> None:
    assert main(argv, FakeRun(BOOM), Path()) == 2
    assert capsys.readouterr().out == USAGE


def test_a_malformed_plant_file_is_a_usage_error(tmp_path: Path, capsys: Capture) -> None:
    make_repo(tmp_path, {**FILES, "tools/plants/lint/bad.json": '{"target": 3}'})
    assert main(["--all"], FakeRun(BOOM), tmp_path) == 2
    assert capsys.readouterr().out == "plant field target must be text\n"


def test_if_needed_runs_once_then_waits_for_a_gate_input_to_change(
    tmp_path: Path, capsys: Capture
) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun(BOOM)
    assert main(["--if-needed"], run, tmp_path) == 1
    assert capsys.readouterr().out == SUCCESS + "plants passed; push again\n"
    assert main(["--if-needed"], run, tmp_path) == 0
    assert (capsys.readouterr().out, run.calls) == ("", 1)
    write_files(tmp_path, {"src/code.py": "x = 2\n"})
    assert main(["--if-needed"], run, tmp_path) == 1
    assert run.calls == 2


def test_if_needed_leaves_no_marker_after_a_failure(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    assert main(["--if-needed"], FakeRun(ToolRun(code=0, output="")), tmp_path) == 1
    assert list((tmp_path / ".git" / "py-metz-plants").glob("*")) == []


def test_a_file_outside_the_gate_inputs_does_not_rerun_the_plants(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    run = FakeRun(BOOM)
    main(["--if-needed"], run, tmp_path)
    write_files(tmp_path, {"a.txt": "changed\n"})
    assert (main(["--if-needed"], run, tmp_path), run.calls) == (0, 1)


def test_the_marker_is_written_under_the_git_common_directory(tmp_path: Path) -> None:
    make_repo(tmp_path, FILES)
    main(["--if-needed"], FakeRun(BOOM), tmp_path)
    markers = [path.name for path in (tmp_path / ".git" / "py-metz-plants").glob("*")]
    assert [len(name) for name in markers] == [64]
    assert not (tmp_path / "py-metz-plants").exists()


def test_a_missing_plant_file_is_a_usage_error(tmp_path: Path, capsys: Capture) -> None:
    make_repo(tmp_path, FILES)
    assert main(["--plant", str(tmp_path / "none.json")], FakeRun(BOOM), tmp_path) == 2
    assert "none.json" in capsys.readouterr().out


def test_an_empty_catalog_is_a_usage_error(tmp_path: Path, capsys: Capture) -> None:
    make_repo(tmp_path, {".gitignore": ".venv/\n"})
    assert main(["--all"], FakeRun(BOOM), tmp_path) == 2
    assert capsys.readouterr().out == "no plants found under tools/plants\n"


def test_a_directory_that_is_not_a_repository_is_a_usage_error(
    tmp_path: Path, capsys: Capture
) -> None:
    write_files(tmp_path, {"tools/plants/lint/one.json": json.dumps(PLANT)})
    assert main(["--all"], FakeRun(BOOM), tmp_path) == 2
    assert "git ls-files failed" in capsys.readouterr().out
