import sys
from collections.abc import Sequence
from pathlib import Path

from tools.process import run_tool
from tools.prove_gates.catalog import load_catalog, load_file, load_globs
from tools.prove_gates.plant import Plant
from tools.prove_gates.runner import Run, run_plant
from tools.prove_gates.tree import cache_key, tree_hash

USAGE = "usage: python -m tools.prove_gates (--all | --plant <file> | --if-needed)\n"
SUCCESS = "all plants behaved as expected; real tree unchanged\n"
DRIFT = "real tree changed during the plant run"
HERE = Path()
PLANT_ARGS = 2


def _write(text: str) -> None:
    sys.stdout.write(text)


def _check_one(plant: Plant, root: Path, run: Run) -> str | None:
    problem = run_plant(plant, root, run)
    if problem is None:
        _write(f"ok {plant.name}\n")
    return problem


def _finish(problems: Sequence[str]) -> int:
    _write("".join(f"{line}\n" for line in problems))
    _write(f"{len(problems)} plant problem(s)\n" if problems else SUCCESS)
    return 1 if problems else 0


def _prove(plants: Sequence[Plant], root: Path, run: Run) -> int:
    before = tree_hash(root)
    found = [_check_one(plant, root, run) for plant in plants]
    drift = [] if tree_hash(root) == before else [DRIFT]
    return _finish([*(problem for problem in found if problem), *drift])


def _markers(root: Path, git_dir: str) -> Path:
    return root / git_dir.strip() / "py-metz-plants"


def _marker_dir(root: Path) -> Path:
    done = run_tool(("git", "rev-parse", "--git-common-dir"), root)
    if done.code != 0:
        raise RuntimeError(f"git rev-parse failed: {done.output}")
    return _markers(root, done.output)


def _passed(directory: Path, key: str) -> int:
    directory.mkdir(exist_ok=True)
    (directory / key).touch()
    _write("plants passed; push again\n")
    return 1


def _if_needed(plants: Sequence[Plant], root: Path, run: Run) -> int:
    directory, key = _marker_dir(root), cache_key(root, load_globs(root))
    if (directory / key).exists():
        return 0
    code = _prove(plants, root, run)
    return _passed(directory, key) if code == 0 else code


def _empty() -> tuple[Plant, ...]:
    raise ValueError("no plants found under tools/plants")


def _plants(argv: Sequence[str], root: Path) -> tuple[Plant, ...] | None:
    if list(argv) in (["--all"], ["--if-needed"]):
        return load_catalog(root) or _empty()
    if len(argv) == PLANT_ARGS and argv[0] == "--plant":
        return (load_file(Path(argv[1]), Path(argv[1]).stem),)
    return None


def _dispatch(argv: Sequence[str], plants: Sequence[Plant], root: Path, run: Run) -> int:
    if list(argv) == ["--if-needed"]:
        return _if_needed(plants, root, run)
    return _prove(plants, root, run)


def _command(argv: Sequence[str], root: Path, run: Run) -> int:
    plants = _plants(argv, root)
    if plants is None:
        _write(USAGE)
        return 2
    return _dispatch(argv, plants, root, run)


def main(argv: Sequence[str], run: Run = run_tool, root: Path = HERE) -> int:
    try:
        return _command(argv, root, run)
    except (ValueError, OSError, RuntimeError) as error:
        _write(f"{error}\n")
        return 2
