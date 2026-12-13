from pathlib import Path
from subprocess import PIPE, Popen

from py_metz.application.errors import FormatterUnavailableError
from py_metz.application.ports.formatter import Formatted, Unformattable

PARSE_FAILURE = 2
FILE = "\x00"
CONFIG_FAILURE = "ruff failed"


class RuffFormatter:
    """Formats source text with the ruff binary, in the configuration found from `cwd`."""

    def __init__(self, cwd: Path, binary: Path) -> None:
        self._cwd = cwd.absolute()
        self._binary = binary

    def format(self, path: str, source: str) -> Formatted | Unformattable:
        named = str(self._cwd / path)
        argv = [str(self._binary), "format", "--no-force-exclude", "--stdin-filename", named]
        code, stdout, stderr = _spawn(argv, source, self._cwd)
        return _outcome(code, stdout, _masked(stderr, (named, path)), path)


def decode_lossy(data: bytes) -> str:
    return data.decode(errors="replace")


def _lf(data: bytes) -> str:
    text = decode_lossy(data)
    return text.replace("\r\n", "\n")


def _masked(stderr: bytes, names: tuple[str, ...]) -> str:
    text = decode_lossy(stderr)
    for name in names:
        text = text.replace(name, FILE)
    return text


def _start(argv: list[str], source: str, cwd: Path) -> tuple[int, bytes, bytes]:
    with Popen(argv, stdin=PIPE, stdout=PIPE, stderr=PIPE, cwd=cwd) as child:
        stdout, stderr = child.communicate(source.encode())
        return child.returncode, stdout, stderr


def _spawn(argv: list[str], source: str, cwd: Path) -> tuple[int, bytes, bytes]:
    try:
        return _start(argv, source, cwd)
    except OSError as error:
        raise FormatterUnavailableError(str(error)) from error


def _outcome(code: int, stdout: bytes, stderr: str, path: str) -> Formatted | Unformattable:
    if code == 0:
        return Formatted(_lf(stdout))
    return _failure(code, stderr, path)


def _failure(code: int, stderr: str, path: str) -> Unformattable:
    lines = stderr.splitlines()
    if code == PARSE_FAILURE and not any(line.startswith(CONFIG_FAILURE) for line in lines):
        return Unformattable(_detail(lines, code, path))
    raise FormatterUnavailableError(_summary(stderr, code, path))


def _detail(lines: list[str], code: int, path: str) -> str:
    errors = [line for line in lines if line.startswith("error:")]
    first = (errors or lines or [f"exit {code}"])[0]
    return first.replace(FILE, path)


def _summary(stderr: str, code: int, path: str) -> str:
    text = " ".join(stderr.split()) or f"exit {code}"
    return text.replace(FILE, path)
