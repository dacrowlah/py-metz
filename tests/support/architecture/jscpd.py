import json
from collections.abc import Iterable
from pathlib import Path

from tools.files import read_utf8

from tests.support.architecture.files import ROOT, relative

CONFIG = "tools/jscpd.json"
CONFIG_CONTENT = {"minTokens": 50}
SKIPPED = frozenset({".venv", "node_modules", ".git", ".preflight"})


def jscpd_problems(files: Iterable[str], config_text: str) -> tuple[str, ...]:
    stray = (f"{path} is not allowed: jscpd reads only {CONFIG}" for path in sorted(files))
    changed = () if json.loads(config_text) == CONFIG_CONTENT else (f"{CONFIG} changed",)
    return (*stray, *changed)


def stray_configs(root: Path = ROOT) -> tuple[str, ...]:
    found = (path for path in root.rglob(".jscpd.json") if not SKIPPED & set(path.parts))
    return tuple(relative(path, root) for path in found)


def repo_jscpd_problems() -> tuple[str, ...]:
    return jscpd_problems(stray_configs(), read_utf8(ROOT / CONFIG))
