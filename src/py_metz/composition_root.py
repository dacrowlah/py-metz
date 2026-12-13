import os
import sys
from collections.abc import Mapping, Sequence
from functools import partial
from importlib.metadata import version
from pathlib import Path
from typing import TextIO

from py_metz.application.check_directives import check_directives
from py_metz.application.errors import FormatterUnavailableError
from py_metz.application.finding import Finding
from py_metz.application.lint_paths import lint_paths
from py_metz.application.ports.source_reader import SourceReader
from py_metz.infrastructure.filesystem.source_reader import FileSystemSourceReader
from py_metz.infrastructure.pyproject.settings import load_settings
from py_metz.infrastructure.ruff.formatter import RuffFormatter
from py_metz.infrastructure.ruff.locator import locate_ruff, scripts_directories
from py_metz.presentation.cli import Commands, Io, main

DISTRIBUTION = "py-metz"


def absolute_binary(binary: Path) -> Path:
    if not binary.is_absolute():
        raise FormatterUnavailableError(f"ruff path is not absolute: {binary}")
    return binary


def ruff_binary(directories: Sequence[Path], environ: Mapping[str, str]) -> Path:
    found = locate_ruff(directories, environ.get("PATH"))
    return absolute_binary(found or directories[0] / "ruff")


def _lint(cwd: Path, reader: SourceReader, roots: Sequence[str]) -> tuple[Finding, ...]:
    formatter = RuffFormatter(cwd, ruff_binary(scripts_directories(), os.environ))
    return lint_paths(roots, reader, formatter, load_settings(cwd / "pyproject.toml"))


def build_commands(cwd: Path) -> Commands:
    reader = FileSystemSourceReader(cwd)
    directives = partial(check_directives, reader=reader)
    return Commands(
        lint=partial(_lint, cwd, reader), directives=directives, version=version(DISTRIBUTION)
    )


def write_line(stream: TextIO, line: str) -> None:
    encoding = stream.encoding
    stream.write(str(f"{line}\n".encode(encoding, errors="backslashreplace"), encoding))


def _serve(commands: Commands) -> int:
    io = Io(out=partial(write_line, sys.stdout), err=partial(write_line, sys.stderr))
    code = main(sys.argv[1:], io, commands)
    sys.stdout.flush()
    return code


def _detach_stdout() -> int:
    os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    return 2


def run() -> None:
    commands = build_commands(Path.cwd())
    try:
        raise SystemExit(_serve(commands))
    except OSError:
        raise SystemExit(_detach_stdout()) from None
