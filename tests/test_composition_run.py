import io
import os
from importlib.metadata import version
from pathlib import Path

from tests.support.process_streams import Streams, run_process

FIVE = "def f(a: int, b: int, c: int, d: int, e: int) -> None:\n    pass\n"
FINDING = (
    "a.py:1:1 max-params f takes 5 parameters counting option-bag fields (max 4)."
    " Introduce a parameter object.\n1 problem(s)\n"
)


class UnwritableStdout(io.TextIOBase):
    encoding = "utf-8"

    def __init__(self, descriptor: int) -> None:
        self._descriptor = descriptor

    def write(self, _text: str) -> int:
        raise BrokenPipeError

    def flush(self) -> None:
        return None

    def fileno(self) -> int:
        return self._descriptor


def _project(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("[tool.ruff]\n", encoding="utf-8")
    (tmp_path / "a.py").write_text(FIVE, encoding="utf-8")


def _ran(argv: list[str], cwd: Path) -> tuple[object, str, str]:
    streams = Streams()
    return run_process(streams, argv, cwd), streams.stdout(), streams.stderr()


def test_the_version_flag_prints_the_installed_version(tmp_path: Path) -> None:
    assert _ran(["--version"], tmp_path) == (0, f"py-metz {version('py-metz')}\n", "")


def test_findings_go_to_stdout_with_exit_one(tmp_path: Path) -> None:
    _project(tmp_path)
    assert _ran(["lint", "a.py"], tmp_path) == (1, FINDING, "")


def test_a_missing_path_goes_to_stderr_with_exit_two(tmp_path: Path) -> None:
    assert _ran(["lint", "nope"], tmp_path) == (2, "", "py-metz: no such file or directory: nope\n")


def test_an_unwritable_stdout_is_detached_and_exits_two(tmp_path: Path) -> None:
    _project(tmp_path)
    with (tmp_path / "sink").open("wb") as sink:
        status = run_process(Streams(UnwritableStdout(sink.fileno())), ["lint", "a.py"], tmp_path)
        os.write(sink.fileno(), b"after")
    assert (status, (tmp_path / "sink").read_bytes()) == (2, b"")
