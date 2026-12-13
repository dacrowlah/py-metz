import os
import sys
import sysconfig
from pathlib import Path

import pytest
from tools.process import ToolRun, run_tool

from tests.support.architecture.files import ROOT

BAD = "def f(a: int, b: int, c: int, d: int, e: int) -> None:\n    pass\n"
GOOD = "def g() -> None:\n    pass\n"
REPORT = (
    "bad.py:1:1 max-params f takes 5 parameters counting option-bag fields (max 4)."
    " Introduce a parameter object.\n1 problem(s)\n"
)
BARE_PATH = "/usr/bin:/bin"


def _env(**extra: str) -> dict[str, str]:
    kept = {k: v for k, v in os.environ.items() if k not in ("UV_NATIVE_TLS", "VIRTUAL_ENV")}
    return {**kept, **extra}


@pytest.fixture(scope="module")
def wheel(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("dist")
    built = run_tool(("uv", "build", "--wheel", "--out-dir", str(out), str(ROOT)), env=_env())
    assert built.code == 0, built.output
    return next(out.glob("py_metz-*.whl"))


@pytest.fixture
def sample(tmp_path: Path) -> Path:
    project = tmp_path / "sample"
    project.mkdir()
    (project / "pyproject.toml").write_text("[tool.ruff]\n", encoding="utf-8")
    (project / "bad.py").write_text(BAD, encoding="utf-8")
    (project / "good.py").write_text(GOOD, encoding="utf-8")
    return project


def _lints(binary: Path, project: Path, env: dict[str, str], path: str = BARE_PATH) -> bool:
    bare = {**env, "PATH": path}
    bad = run_tool((str(binary), "lint", "bad.py"), project, bare)
    good = run_tool((str(binary), "lint", "good.py"), project, bare)
    return (bad, good) == (ToolRun(code=1, output=REPORT), ToolRun(code=0, output=""))


def _base_python() -> Path:
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    return Path(sys.base_exec_prefix) / "bin" / version


def test_a_wheel_installed_into_a_fresh_venv_lints(
    wheel: Path, sample: Path, tmp_path: Path
) -> None:
    venv = tmp_path / "venv"
    made = run_tool(("uv", "venv", "-q", "--python", "3.13", str(venv)), env=_env())
    assert made.code == 0, made.output
    python = str(venv / "bin" / "python")
    installed = run_tool(("uv", "pip", "install", "-q", "--python", python, str(wheel)), env=_env())
    assert installed.code == 0, installed.output
    assert _lints(venv / "bin" / "py-metz", sample, _env())


def test_a_uv_tool_installed_from_the_wheel_lints(
    wheel: Path, sample: Path, tmp_path: Path
) -> None:
    env = _env(UV_TOOL_DIR=str(tmp_path / "tools"), UV_TOOL_BIN_DIR=str(tmp_path / "bin"))
    installed = run_tool(("uv", "tool", "install", "-q", "--python", "3.13", str(wheel)), env=env)
    assert installed.code == 0, installed.output
    assert _lints(tmp_path / "bin" / "py-metz", sample, env)


def test_a_pip_user_install_lints_with_the_user_scripts_ruff(
    wheel: Path, sample: Path, tmp_path: Path
) -> None:
    (tmp_path / "home").mkdir()
    env = _env(HOME=str(tmp_path / "home"), PYTHONUSERBASE=str(tmp_path / "userbase"))
    argv = (str(_base_python()), "-m", "pip", "install", "--user", "-q", str(wheel))
    installed = run_tool(argv, env={**env, "PIP_BREAK_SYSTEM_PACKAGES": "1"})
    assert installed.code == 0, installed.output
    assert (tmp_path / "userbase" / "bin" / "ruff").is_file()
    assert _lints(tmp_path / "userbase" / "bin" / "py-metz", sample, env)


def test_a_ruff_found_only_on_the_path_is_used(wheel: Path, sample: Path, tmp_path: Path) -> None:
    venv, shims = tmp_path / "venv", tmp_path / "shims"
    shims.mkdir()
    (shims / "ruff").symlink_to(Path(sysconfig.get_path("scripts")) / "ruff")
    run_tool(("uv", "venv", "-q", "--python", "3.13", str(venv)), env=_env())
    python = str(venv / "bin" / "python")
    argv = ("uv", "pip", "install", "-q", "--no-deps", "--python", python, str(wheel))
    assert run_tool(argv, env=_env()).code == 0
    env = _env(PATH=f"{shims}:{BARE_PATH}", PYTHONUSERBASE=str(tmp_path / "userbase"))
    assert _lints(venv / "bin" / "py-metz", sample, env, path=env["PATH"])
