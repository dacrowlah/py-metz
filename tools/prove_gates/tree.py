import hashlib
from collections.abc import Sequence
from pathlib import Path, PurePath

from tools.process import run_tool

LIST_FILES = ("git", "ls-files", "-z", "-c", "-o", "--exclude-standard")


def _names(output: str) -> list[str]:
    return sorted(name for name in output.split("\0") if name)


def listed_names(root: Path) -> tuple[str, ...]:
    done = run_tool(LIST_FILES, root)
    if done.code != 0:
        raise RuntimeError(f"git ls-files failed: {done.output}")
    return tuple(_names(done.output))


def listed_files(root: Path) -> tuple[str, ...]:
    return tuple(name for name in listed_names(root) if (root / name).is_file())


def _entry(root: Path, name: str) -> bytes:
    content = (root / name).read_bytes()
    return f"{name}\0{len(content)}\0".encode() + content


def _digest(root: Path, names: Sequence[str]) -> str:
    digest = hashlib.sha256(b"".join(_entry(root, name) for name in names))
    return digest.hexdigest()


def tree_hash(root: Path) -> str:
    return _digest(root, listed_files(root))


def _full_match(name: str, pattern: str) -> bool:
    path = PurePath(name)
    return path.full_match(pattern)


def _matches(name: str, globs: Sequence[str]) -> bool:
    return any(_full_match(name, pattern) for pattern in globs)


def cache_key(root: Path, globs: Sequence[str]) -> str:
    names = [name for name in listed_files(root) if _matches(name, globs)]
    return _digest(root, names)
