from dataclasses import dataclass
from pathlib import PurePosixPath

from py_metz.domain.limits import PRODUCTION_LIMITS, TEST_LIMITS, Limits

DEFAULT_TEST_GLOBS = ("**/test_*.py",)


@dataclass(frozen=True, slots=True, kw_only=True)
class Settings:
    test_globs: tuple[str, ...]


def matches(path: str, glob: str) -> bool:
    pure = PurePosixPath(path)
    return pure.full_match(glob)


def limits_for(path: str, settings: Settings) -> Limits:
    is_test = any(matches(path, glob) for glob in settings.test_globs)
    return TEST_LIMITS if is_test else PRODUCTION_LIMITS
