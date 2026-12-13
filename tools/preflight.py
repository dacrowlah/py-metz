import sys
from collections.abc import Callable, Mapping, Sequence

from tools.process import ToolRun, run_tool

type Stages = Mapping[str, tuple[tuple[str, ...], ...]]
type Run = Callable[[tuple[str, ...]], ToolRun]
type Write = Callable[[str], None]

STAGES: Stages = {
    "toolchain": (("python", "-m", "tools.check_toolchain"),),
    "format": (("ruff", "format", "--check", "."),),
    "lint": (("ruff", "check", "."),),
    "metz": (
        ("py-metz", "lint", "src", "tests", "tools"),
        ("py-metz", "directives", "src", "tests", "tools"),
    ),
    "types": (("basedpyright",),),
    "architecture": (("lint-imports",),),
    "duplicates": (("python", "-m", "tools.check_duplicates"),),
    "tests": (("pytest",), ("python", "-m", "tools.check_test_count")),
}
STAGE_ARGS = 2
USAGE = "usage: tools/preflight [--stage <name>]\n"


def _run_one(argv: tuple[str, ...], run: Run, write: Write) -> int:
    result = run(argv)
    write(result.output)
    return result.code


def _passes(
    commands: tuple[tuple[str, ...], ...],
    run: Run,
    write: Write,
) -> bool:
    return all(_run_one(argv, run, write) == 0 for argv in commands)


def _failed_stage(stages: Stages, run: Run, write: Write) -> str | None:
    for name, commands in stages.items():
        if not _passes(commands, run, write):
            return name
    return None


def _summary(failed: str | None) -> str:
    if failed is None:
        return "preflight: all stages passed\n"
    return f"preflight: stage {failed} failed\n"


def run_stages(stages: Stages, run: Run, write: Write) -> int:
    failed = _failed_stage(stages, run, write)
    write(_summary(failed))
    return 0 if failed is None else 1


def _stage_names(argv: Sequence[str]) -> tuple[str, ...]:
    return tuple(argv[1:]) if len(argv) == STAGE_ARGS and argv[0] == "--stage" else ()


def select_stages(argv: Sequence[str]) -> Stages | None:
    if not argv:
        return STAGES
    chosen = {name: STAGES[name] for name in _stage_names(argv) if name in STAGES}
    return chosen or None


def run_here(argv: tuple[str, ...]) -> ToolRun:
    return run_tool(argv)


def _write(text: str) -> None:
    sys.stdout.write(text)


def main(argv: Sequence[str]) -> int:
    stages = select_stages(argv)
    if stages is None:
        _write(USAGE)
        return 2
    return run_stages(stages, run_here, _write)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
