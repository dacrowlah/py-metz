import tomllib
from collections.abc import Callable, Mapping, Sequence

from tools.files import read_utf8
from tools.narrow import dig, is_list, is_table

from tests.support.architecture.files import ROOT

type Config = Mapping[str, object]

RUFF_IGNORE = [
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
PER_FILE_IGNORES = {
    "tests/**": ["S101", "PLR2004"],
    "src/py_metz/infrastructure/ruff/formatter.py": ["S603"],
    "tools/process.py": ["S603"],
    "tools/check_test_count.py": ["S314"],
}
CONTRACT_KEYS = ("tool", "importlinter", "contracts")
EXTRA_IGNORE_KEYS = (
    ("tool", "ruff", "lint", "extend-ignore"),
    ("tool", "ruff", "ignore"),
    ("tool", "ruff", "extend-ignore"),
)
EXTRA_PER_FILE_KEYS = (
    ("tool", "ruff", "lint", "extend-per-file-ignores"),
    ("tool", "ruff", "per-file-ignores"),
    ("tool", "ruff", "extend-per-file-ignores"),
)


def _contracts(config: Config) -> list[object] | None:
    found = dig(config, CONTRACT_KEYS)
    return found if is_list(found) else None


def _contracts_wellformed(config: Config) -> bool:
    items = _contracts(config)
    if items is None:
        return dig(config, CONTRACT_KEYS) is None
    return all(is_table(contract) for contract in items)


def _absent(config: Config, paths: Sequence[Sequence[str]]) -> bool:
    return all(dig(config, path) is None for path in paths)


def _ignore_unchanged(config: Config) -> bool:
    same = dig(config, ("tool", "ruff", "lint", "ignore")) == RUFF_IGNORE
    return same and _absent(config, EXTRA_IGNORE_KEYS)


def _per_file_unchanged(config: Config) -> bool:
    same = dig(config, ("tool", "ruff", "lint", "per-file-ignores")) == PER_FILE_IGNORES
    return same and _absent(config, EXTRA_PER_FILE_KEYS)


def _select_unchanged(config: Config) -> bool:
    same = dig(config, ("tool", "ruff", "lint", "select")) == ["ALL"]
    return same and _absent(config, (("tool", "ruff", "select"),))


def _no_ignore_imports(config: Config) -> bool:
    tables = [item for item in _contracts(config) or [] if is_table(item)]
    return all("ignore_imports" not in contract for contract in tables)


def _strict(config: Config) -> bool:
    return dig(config, ("tool", "basedpyright", "typeCheckingMode")) == "strict"


CHECKS: tuple[tuple[Callable[[Config], bool], str], ...] = (
    (_ignore_unchanged, "ruff ignore list changed"),
    (_per_file_unchanged, "per-file-ignores changed"),
    (_select_unchanged, "ruff select changed"),
    (_no_ignore_imports, "ignore_imports is not allowed"),
    (_contracts_wellformed, "importlinter contracts malformed"),
    (_strict, "basedpyright must stay strict"),
)


def config_problems(pyproject: Config) -> tuple[str, ...]:
    return tuple(message for holds, message in CHECKS if not holds(pyproject))


def project_config() -> Config:
    return tomllib.loads(read_utf8(ROOT / "pyproject.toml"))
