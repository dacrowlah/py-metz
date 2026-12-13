from collections.abc import Mapping
from pathlib import Path

from tools.process import run_tool
from tools.prove_gates.files import ensure_parent


def write_files(root: Path, files: Mapping[str, str]) -> None:
    for name, text in files.items():
        path = root / name
        ensure_parent(path)
        path.write_text(text, encoding="utf-8")


def make_repo(root: Path, files: Mapping[str, str]) -> Path:
    write_files(root, files)
    run_tool(("git", "init", "-q"), root)
    return root
