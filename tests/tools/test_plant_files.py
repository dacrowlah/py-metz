import json

from tools.prove_gates.catalog import load_catalog, load_globs
from tools.prove_gates.plant import Plant

from tests.support.architecture.files import ROOT

NAMES = (
    "architecture/domain-imports-infrastructure",
    "control/no-op",
    "directives/fmt-off",
    "directives/fmt-skip-after-text",
    "directives/jscpd-in-string",
    "directives/malformed",
    "directives/noqa",
    "directives/noqa-after-text",
    "directives/nosec",
    "directives/pragma-no-cover",
    "directives/pragma-no-mutate",
    "directives/pylint-after-text",
    "directives/pyright-rule",
    "directives/short-reason",
    "directives/type-ignore-coded",
    "directives/unknown-rule",
    "directives/yapf-block",
    "duplicates/clone-100",
    "duplicates/ignore-comment",
    "duplicates/ignore-string",
    "format/unformatted",
    "lint/print-call",
    "metz/bag-5",
    "metz/docstring-only",
    "metz/file-100",
    "metz/file-101",
    "metz/file-101-headers",
    "metz/function-5",
    "metz/function-6",
    "metz/helper-in-tests-support-6",
    "metz/params-4",
    "metz/params-5",
    "metz/parse-error",
    "metz/self-free",
    "metz/self-not-free",
    "metz/string-not-docstring",
    "metz/test-file-150",
    "metz/test-file-151",
    "metz/test-function-10",
    "metz/test-function-11",
    "metz/uncountable",
    "metz/unformatted",
    "metz/unreadable",
    "metz/unused-waiver",
    "metz/waived",
    "tests/basedpyright-basic",
    "tests/below-floor",
    "tests/demeter",
    "tests/extra-subpackage",
    "tests/ignore-imports",
    "tests/mocker",
    "tests/monkeypatch",
    "tests/nested-pyproject",
    "tests/passing-xfail",
    "tests/per-file-ignores",
    "tests/ruff-ignore",
    "tests/stdlib-allowlist",
    "tests/stray-ignore",
    "tests/stray-pytest-toml",
    "tests/stray-ruff-toml",
    "tests/test-files-widened",
    "tests/unittest-mock",
    "tests/unlisted-skip",
    "tests/vendor-word",
    "tests/zero-tests",
    "toolchain/python-version",
    "toolchain/stale-lock",
    "types/assignment",
)
GLOBS = (
    "pyproject.toml",
    "uv.lock",
    ".python-version",
    "tools/**",
    ".githooks/**",
    "tests/architecture/**",
    "tests/support/architecture/**",
    "src/py_metz/**",
    "**/conftest.py",
    "pytest.ini",
    "tox.ini",
    "setup.cfg",
    "ruff.toml",
    ".ruff.toml",
    "pyrightconfig.json",
    ".importlinter",
    ".gitignore",
    ".basedpyright/**",
    "**/pyproject.toml",
    "**/ruff.toml",
    "**/.ruff.toml",
    "**/pyrightconfig.json",
    "**/.gitignore",
    "pytest.toml",
    ".pytest.toml",
    ".pytest.ini",
    "**/.ignore",
)
TWINS = (
    ("metz/function-6", "metz/function-5"),
    ("metz/file-101", "metz/file-100"),
    ("metz/test-function-11", "metz/test-function-10"),
    ("metz/test-file-151", "metz/test-file-150"),
    ("metz/params-5", "metz/params-4"),
    ("metz/self-not-free", "metz/self-free"),
    ("metz/string-not-docstring", "metz/docstring-only"),
)


def by_name() -> dict[str, Plant]:
    return {plant.name: plant for plant in load_catalog(ROOT)}


def test_the_catalog_holds_every_plant_the_plan_lists() -> None:
    assert tuple(plant.name for plant in load_catalog(ROOT)) == NAMES


def test_the_gate_inputs_include_both_architecture_locations() -> None:
    assert load_globs(ROOT) == GLOBS


def test_every_plant_file_is_indented_json_with_a_final_newline() -> None:
    for path in (ROOT / "tools" / "plants").glob("*/*.json"):
        text = path.read_text(encoding="utf-8")
        assert text == json.dumps(json.loads(text), indent=2) + "\n"


def test_each_fail_plant_and_its_pass_twin_target_the_metz_stage() -> None:
    plants = by_name()
    for failing, passing in TWINS:
        assert (plants[failing].stage, plants[failing].expect) == ("metz", "fail")
        assert (plants[passing].stage, plants[passing].expect) == ("metz", "pass")


def test_the_control_plant_runs_every_stage_and_must_pass() -> None:
    control = by_name()["control/no-op"]
    assert (control.stage, control.expect, control.content) == ("*", "pass", "")
