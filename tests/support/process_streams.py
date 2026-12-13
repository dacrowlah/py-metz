import contextlib
import io
import sys
from collections.abc import Sequence
from pathlib import Path

from py_metz.composition_root import run


class Streams:
    """Text streams over memory that report utf-8, standing in for stdout and stderr."""

    def __init__(self, out: io.TextIOBase | None = None) -> None:
        self._out_bytes = io.BytesIO()
        self._err_bytes = io.BytesIO()
        self.out = out or io.TextIOWrapper(self._out_bytes, encoding="utf-8")
        self.err = io.TextIOWrapper(self._err_bytes, encoding="utf-8")

    def stdout(self) -> str:
        return _written(self.out, self._out_bytes)

    def stderr(self) -> str:
        return _written(self.err, self._err_bytes)


def _written(stream: io.TextIOBase, buffer: io.BytesIO) -> str:
    stream.flush()
    data = buffer.getvalue()
    return data.decode()


def _redirect(stack: contextlib.ExitStack, streams: Streams) -> None:
    stack.enter_context(contextlib.redirect_stdout(streams.out))
    stack.enter_context(contextlib.redirect_stderr(streams.err))


def _enter(stack: contextlib.ExitStack, streams: Streams, argv: Sequence[str], cwd: Path) -> None:
    stack.callback(setattr, sys, "argv", sys.argv)
    sys.argv = ["py-metz", *argv]
    stack.enter_context(contextlib.chdir(cwd))
    _redirect(stack, streams)


def _status() -> object:
    try:
        run()
    except SystemExit as stopped:
        return stopped.code
    raise AssertionError("run() returned instead of exiting")


def run_process(streams: Streams, argv: Sequence[str], cwd: Path) -> object:
    with contextlib.ExitStack() as stack:
        _enter(stack, streams, argv, cwd)
        return _status()
