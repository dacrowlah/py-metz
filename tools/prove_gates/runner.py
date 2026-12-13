import os
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from pathlib import Path

from tools.preflight import STAGES
from tools.process import ToolRun
from tools.prove_gates.apply import apply_plant
from tools.prove_gates.plant import EVERY_STAGE, VENV, Plant, plant_outcome
from tools.prove_gates.workspace import workspace

type Run = Callable[[Sequence[str], Path, Mapping[str, str] | None], ToolRun]


def plant_env(copy: Path, environ: Mapping[str, str]) -> dict[str, str]:
    path = f"{copy / VENV / 'bin'}{os.pathsep}{environ.get('PATH', os.defpath)}"
    return {**environ, "PATH": path, "PYTHONPATH": f"{copy / 'src'}{os.pathsep}{copy}"}


def _argv(copy: Path, stage: str) -> tuple[str, ...]:
    return (str(copy / VENV / "bin" / "python"), "-m", "tools.preflight", "--stage", stage)


def _stages(plant: Plant) -> tuple[str, ...]:
    return tuple(STAGES) if plant.stage == EVERY_STAGE else (plant.stage,)


def _outcomes(
    stages: Iterable[str], copy: Path, run: Run, env: Mapping[str, str]
) -> Iterator[ToolRun]:
    for stage in stages:
        done = run(_argv(copy, stage), copy, env)
        yield done
        if done.code != 0:
            return


def _combined(outcomes: Iterable[ToolRun]) -> ToolRun:
    results = list(outcomes)
    return ToolRun(code=results[-1].code, output="".join(each.output for each in results))


def run_plant(plant: Plant, root: Path, run: Run) -> str | None:
    with workspace(root) as copy:
        apply_plant(plant, copy)
        done = _combined(_outcomes(_stages(plant), copy, run, plant_env(copy, os.environ)))
    return plant_outcome(plant, done.code, done.output)
