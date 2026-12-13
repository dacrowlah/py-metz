import json
from pathlib import Path

import pytest
from tools.check_duplicates import REPORT, clone_problems, finish, main, read_findings, scan
from tools.process import ToolRun

MARKER = f"{'jscpd'}:ignore"
JSCPD_TAIL = (
    "--absolute",
    "--config",
    "tools/jscpd.json",
    "--ignore",
    "**/*.pyfixture",
    "src",
    "tests",
    "tools",
)


class FakeJscpd:
    def __init__(self, root: Path, report: dict[str, object] | None, code: int = 0) -> None:
        self.root = root
        self.report = report
        self.code = code
        self.calls: list[tuple[str, ...]] = []

    def __call__(self, argv: tuple[str, ...]) -> ToolRun:
        self.calls.append(argv)
        if self.report is not None:
            path = self.root / REPORT
            parent = path.parent
            parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(self.report), encoding="utf-8")
        return ToolRun(code=self.code, output="jscpd output")


def clone(root: Path, tokens: int) -> dict[str, object]:
    first = {"name": f"{root.resolve()}/src/a.py", "start": 1}
    second = {"name": f"{root.resolve()}/tests/b.py", "start": 9}
    return {"tokens": tokens, "firstFile": first, "secondFile": second}


def report(root: Path, *tokens: int) -> dict[str, object]:
    return {
        "statistics": {"total": {"sources": 3}},
        "duplicates": [clone(root, count) for count in tokens],
    }


def test_a_clean_scan_exits_zero_and_prints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(FakeJscpd(tmp_path, report(tmp_path)), tmp_path) == 0
    assert capsys.readouterr().out == ""


def test_a_big_clone_fails_with_repo_relative_paths(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(FakeJscpd(tmp_path, report(tmp_path, 120)), tmp_path) == 1
    assert capsys.readouterr().out == "clone of 120 tokens: src/a.py:1 and tests/b.py:9\n"


def test_a_review_clone_is_printed_and_does_not_fail(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(FakeJscpd(tmp_path, report(tmp_path, 60)), tmp_path) == 0
    assert capsys.readouterr().out == "review: clone of 60 tokens: src/a.py:1 and tests/b.py:9\n"


def test_a_failing_scan_prints_its_output_and_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(FakeJscpd(tmp_path, report(tmp_path), code=2), tmp_path) == 1
    assert capsys.readouterr().out == "jscpd output"


def test_an_ignore_comment_in_a_scanned_file_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "x.py").write_text(f"x = 1  # {MARKER}-end\n", encoding="utf-8")
    assert main(FakeJscpd(tmp_path, report(tmp_path)), tmp_path) == 1
    assert capsys.readouterr().out == "tools/x.py:1 jscpd ignore comments are not allowed\n"


def test_scan_runs_jscpd_with_the_pinned_config_and_absolute_paths(tmp_path: Path) -> None:
    fake = FakeJscpd(tmp_path, None)
    scan(fake, tmp_path)
    assert fake.calls[0][-8:] == JSCPD_TAIL


def test_scan_removes_a_stale_report(tmp_path: Path) -> None:
    stale = tmp_path / REPORT
    parent = stale.parent
    parent.mkdir(parents=True)
    stale.write_text("stale", encoding="utf-8")
    scan(FakeJscpd(tmp_path, None), tmp_path)
    assert not (tmp_path / REPORT).exists()


def test_read_findings_returns_problems_then_review_lines(tmp_path: Path) -> None:
    FakeJscpd(tmp_path, report(tmp_path, 100, 50))(())
    assert read_findings(tmp_path) == (
        ("clone of 100 tokens: src/a.py:1 and tests/b.py:9",),
        ("review: clone of 50 tokens: src/a.py:1 and tests/b.py:9",),
    )


def test_finish_fails_only_on_problems(capsys: pytest.CaptureFixture[str]) -> None:
    assert (finish(["p"], ["r"]), capsys.readouterr().out) == (1, "r\np\n")
    assert finish((), ["r"]) == 0


def test_a_base_prefix_is_stripped_from_names() -> None:
    found = {"statistics": {"total": {"sources": 1}}, "duplicates": [clone(Path("/x"), 70)]}
    assert clone_problems(found, "/x/") == (
        (),
        ("review: clone of 70 tokens: src/a.py:1 and tests/b.py:9",),
    )
