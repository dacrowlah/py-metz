from py_metz.application.settings import DEFAULT_TEST_GLOBS, Settings, limits_for, matches
from py_metz.domain.limits import PRODUCTION_LIMITS, TEST_LIMITS

DEFAULTS = Settings(test_globs=DEFAULT_TEST_GLOBS)
NESTED = Settings(test_globs=("tests/**/test_*.py",))


def test_the_default_glob_is_pinned() -> None:
    assert DEFAULT_TEST_GLOBS == ("**/test_*.py",)


def test_a_test_file_gets_test_limits_at_any_depth() -> None:
    assert limits_for("test_a.py", DEFAULTS) == TEST_LIMITS
    assert limits_for("tests/unit/test_a.py", DEFAULTS) == TEST_LIMITS


def test_other_files_get_production_limits() -> None:
    assert limits_for("tests/support/fakes.py", DEFAULTS) == PRODUCTION_LIMITS
    assert limits_for("src/test_helpers_x.py", NESTED) == PRODUCTION_LIMITS


def test_a_configured_glob_replaces_the_default() -> None:
    assert limits_for("tests/test_entry_point.py", NESTED) == TEST_LIMITS
    assert limits_for("src/test_a.py", NESTED) == PRODUCTION_LIMITS


def test_any_glob_in_the_list_selects_test_limits() -> None:
    both = Settings(test_globs=("checks/*.py", "**/test_*.py"))
    assert limits_for("checks/a.py", both) == TEST_LIMITS
    assert limits_for("tests/test_a.py", both) == TEST_LIMITS
    assert limits_for("src/a.py", both) == PRODUCTION_LIMITS
    assert limits_for("src/a.py", Settings(test_globs=())) == PRODUCTION_LIMITS


def test_matches_follows_full_match() -> None:
    assert matches("tests/a/test_b.py", "**/test_*.py")
    assert not matches("tests/a/b.py", "**/test_*.py")
