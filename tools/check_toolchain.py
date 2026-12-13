import sys
from pathlib import Path

from tools.files import read_utf8
from tools.process import run_tool

PIN = Path(".python-version")
EXPECTED = "3.13"


def read_pin(path: Path) -> str:
    return read_utf8(path)


def _running_problem(version: tuple[int, int]) -> tuple[str, ...]:
    running = f"{version[0]}.{version[1]}"
    if running == EXPECTED:
        return ()
    return (f"toolchain: running CPython {running}, expected {EXPECTED}",)


def _pin_problem(pinned: str) -> tuple[str, ...]:
    if pinned.strip() == EXPECTED:
        return ()
    return (f"toolchain: .python-version pins {pinned.strip()}, expected {EXPECTED}",)


def toolchain_problems(version: tuple[int, int], pinned: str) -> tuple[str, ...]:
    return (*_running_problem(version), *_pin_problem(pinned))


def lock_problems(code: int) -> tuple[str, ...]:
    if code == 0:
        return ()
    return ("toolchain: uv.lock is out of date; run uv lock",)


def _all_problems() -> tuple[str, ...]:
    running = (sys.version_info.major, sys.version_info.minor)
    locked = run_tool(("uv", "lock", "--check"))
    return (*toolchain_problems(running, read_pin(PIN)), *lock_problems(locked.code))


def main() -> int:
    problems = _all_problems()
    sys.stdout.write("".join(f"{problem}\n" for problem in problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
