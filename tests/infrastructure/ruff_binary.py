import sysconfig
from pathlib import Path


def ruff_binary() -> Path:
    binary = Path(sysconfig.get_path("scripts")) / "ruff"
    assert binary.is_file(), binary
    return binary


def stub_binary(directory: Path, script: str) -> Path:
    binary = directory / "ruff"
    binary.write_text(f"#!/bin/sh\n{script}\n")
    binary.chmod(0o755)
    return binary


def ruff_defaults(directory: Path) -> Path:
    (directory / "pyproject.toml").write_text("[tool.ruff]\n")
    return directory
