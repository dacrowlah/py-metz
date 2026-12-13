from collections.abc import Mapping

from tests.support.architecture import config_problems, project_config

IGNORE = [
    "PLR0904",
    "PLR0911",
    "PLR0912",
    "PLR0913",
    "PLR0915",
    "PLR0917",
    "PLR1702",
    "E501",
    "COM812",
    "ISC001",
    "D",
    "CPY",
    "EM101",
    "EM102",
    "TRY003",
]
PER_FILE = {
    "tests/**": ["S101", "PLR2004"],
    "src/py_metz/infrastructure/ruff/formatter.py": ["S603"],
    "tools/process.py": ["S603"],
    "tools/check_test_count.py": ["S314"],
}
CONTRACT = {"name": "Clean Architecture layers", "type": "layers", "layers": ["a", "b"]}
LINT = {"ignore": IGNORE, "per-file-ignores": PER_FILE, "select": ["ALL"]}

MALFORMED = "importlinter contracts malformed"
EMPTY_PROBLEMS = (
    "ruff ignore list changed",
    "per-file-ignores changed",
    "ruff select changed",
    "basedpyright must stay strict",
)


def build(
    lint: Mapping[str, object] = LINT,
    contract: Mapping[str, object] = CONTRACT,
    mode: str = "strict",
    ruff: Mapping[str, object] | None = None,
) -> dict[str, object]:
    return {
        "tool": {
            "ruff": {"lint": lint, **(ruff or {})},
            "importlinter": {"contracts": [contract]},
            "basedpyright": {"typeCheckingMode": mode},
        }
    }


def test_a_good_config_has_no_problems() -> None:
    assert config_problems(build()) == ()


def test_an_extra_ruff_ignore_is_reported() -> None:
    lint = {**LINT, "ignore": [*IGNORE, "T201"]}
    assert config_problems(build(lint=lint)) == ("ruff ignore list changed",)


def test_an_extra_per_file_ignore_is_reported() -> None:
    lint = {**LINT, "per-file-ignores": {**PER_FILE, "src/x.py": ["S603"]}}
    assert config_problems(build(lint=lint)) == ("per-file-ignores changed",)


def test_lint_extend_ignore_is_reported() -> None:
    lint = {**LINT, "extend-ignore": ["T201"]}
    assert config_problems(build(lint=lint)) == ("ruff ignore list changed",)


def test_a_top_level_ruff_ignore_is_reported() -> None:
    assert config_problems(build(ruff={"ignore": ["T201"]})) == ("ruff ignore list changed",)


def test_lint_extend_per_file_ignores_is_reported() -> None:
    lint = {**LINT, "extend-per-file-ignores": {"src/x.py": ["S603"]}}
    assert config_problems(build(lint=lint)) == ("per-file-ignores changed",)


def test_a_top_level_per_file_ignores_is_reported() -> None:
    ruff = {"extend-per-file-ignores": {"src/x.py": ["S603"]}}
    assert config_problems(build(ruff=ruff)) == ("per-file-ignores changed",)


def test_a_narrowed_lint_select_is_reported() -> None:
    lint = {**LINT, "select": ["E", "F"]}
    assert config_problems(build(lint=lint)) == ("ruff select changed",)


def test_a_top_level_select_is_reported() -> None:
    assert config_problems(build(ruff={"select": ["E"]})) == ("ruff select changed",)


def test_ignore_imports_is_reported() -> None:
    contract = {**CONTRACT, "ignore_imports": ["py_metz.domain -> py_metz.infrastructure"]}
    assert config_problems(build(contract=contract)) == ("ignore_imports is not allowed",)


def test_a_relaxed_type_checking_mode_is_reported() -> None:
    assert config_problems(build(mode="standard")) == ("basedpyright must stay strict",)


def test_a_missing_section_reports_every_change() -> None:
    assert config_problems({}) == EMPTY_PROBLEMS


def test_a_non_table_tool_section_reports_every_change() -> None:
    assert config_problems({"tool": ["ruff"]}) == EMPTY_PROBLEMS


def test_contracts_that_are_not_a_list_are_reported() -> None:
    config: Mapping[str, object] = {"tool": {"importlinter": {"contracts": "layers"}}}
    assert config_problems(config) == (*EMPTY_PROBLEMS[:3], MALFORMED, EMPTY_PROBLEMS[3])


def test_a_contract_that_is_not_a_table_is_reported() -> None:
    config: Mapping[str, object] = {"tool": {"importlinter": {"contracts": [CONTRACT, "layers"]}}}
    assert config_problems(config) == (*EMPTY_PROBLEMS[:3], MALFORMED, EMPTY_PROBLEMS[3])


def test_the_project_config_has_no_problems() -> None:
    assert config_problems(project_config()) == ()
