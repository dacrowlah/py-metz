import shutil
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from subprocess import PIPE, STDOUT, Popen

NOT_FOUND = 127


@dataclass(frozen=True, slots=True)
class ToolRun:
    code: int
    output: str


def run_tool(
    argv: Sequence[str], cwd: Path | None = None, env: Mapping[str, str] | None = None
) -> ToolRun:
    executable = shutil.which(argv[0], path=_search_path(env))
    if executable is None:
        return ToolRun(code=NOT_FOUND, output=f"{argv[0]}: not found on PATH")
    return _spawn([executable, *argv[1:]], cwd, env)


def _search_path(env: Mapping[str, str] | None) -> str | None:
    return None if env is None else env.get("PATH")


def _spawn(argv: Sequence[str], cwd: Path | None, env: Mapping[str, str] | None) -> ToolRun:
    with Popen(argv, cwd=cwd, env=env, stdout=PIPE, stderr=STDOUT, text=True) as child:
        output, _ = child.communicate()
        return ToolRun(code=child.returncode, output=output)
