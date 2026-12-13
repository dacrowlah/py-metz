import pytest

from py_metz.domain.directives.forbidden import forbidden_form, forbidden_marker

JSCPD = "jscpd"

FORMS = [
    ("# noqa", "# noqa"),
    ("# type: ignore", "# type: ignore"),
    ("# pyright: x", "# pyright:"),
    ("# basedpyright: x", "# basedpyright:"),
    ("# ruff: x", "# ruff:"),
    ("# pylint: x", "# pylint:"),
    ("# fmt: x", "# fmt:"),
    ("# yapf: x", "# yapf:"),
    ("# mypy: x", "# mypy:"),
    ("# flake8: x", "# flake8:"),
    ("# isort: x", "# isort:"),
    ("# pragma: x", "# pragma:"),
    ("# jscpd: x", "# jscpd:"),
    ("# ty: ignore[x]", "# ty:"),
    ("# pyrefly: ignore", "# pyrefly:"),
    ("# pytype: disable=x", "# pytype:"),
    ("# pragma no cover", "# pragma:"),
    ("# pragma no branch", "# pragma:"),
    ("# pyre-ignore[7]", "# pyre-ignore"),
    ("# pyre-fixme", "# pyre-ignore"),
    ("# nosec", "# nosec"),
]


@pytest.mark.parametrize(("text", "form"), FORMS)
def test_each_alternative_of_the_patterns_is_named(text: str, form: str) -> None:
    assert forbidden_form(text) == form


def test_prose_that_mentions_noqa_is_not_a_form() -> None:
    assert forbidden_form("# a waiver reason that mentions noqa in prose") is None


def test_the_search_ignores_case() -> None:
    assert forbidden_form("# NOQA") == "# noqa"
    assert forbidden_form("# Basedpyright: basic") == "# basedpyright:"


def test_a_form_after_other_comment_text_is_found() -> None:
    assert forbidden_form(f"# {JSCPD}:ignore-start") == "# jscpd:"
    assert forbidden_form("# why  # noqa") == "# noqa"
    assert forbidden_form("# why # fmt: skip") == "# fmt:"
    assert forbidden_form("# kept # noqa: F401") == "# noqa"


def test_the_first_pattern_in_order_wins() -> None:
    assert forbidden_form("# ruff: x # type: ignore # noqa") == "# noqa"
    assert forbidden_form("# ruff: x # type: ignore") == "# type: ignore"


def test_type_ignore_spacing_is_free() -> None:
    assert forbidden_form("#type:ignore[code]") == "# type: ignore"


def test_every_pattern_ignores_case_and_allows_no_space_after_the_hash() -> None:
    assert forbidden_form("# TYPE: IGNORE") == "# type: ignore"
    assert forbidden_form("#noqa") == "# noqa"
    assert forbidden_form("#pyright: basic") == "# pyright:"


def test_noqa_glued_to_more_letters_is_found() -> None:
    assert forbidden_form("# noqanything") == "# noqa"
    assert forbidden_form("# noqa_x") == "# noqa"


def test_a_word_boundary_ends_type_ignore() -> None:
    assert forbidden_form("# type: ignored") is None


def test_space_before_the_colon_does_not_hide_a_form() -> None:
    assert forbidden_form("# fmt : off") == "# fmt:"
    assert forbidden_form("# type : ignore") == "# type: ignore"


def test_a_jscpd_ignore_marker_is_found_after_other_comment_text() -> None:
    assert forbidden_form(f"# see {JSCPD}:ignore-start") == "# jscpd:"
    assert forbidden_form(f"# NB {JSCPD.upper()} : ignore-end") == "# jscpd:"
    assert forbidden_form("# jscpd is a duplicate checker") is None


def test_a_jscpd_ignore_marker_glued_to_a_word_is_found() -> None:
    assert forbidden_form(f"# x{JSCPD}:ignore-start") == "# jscpd:"
    assert forbidden_form(f"# x_{JSCPD}:ignore-start") == "# jscpd:"


def test_a_byte_order_mark_between_the_hash_and_the_word_is_found() -> None:
    mark = chr(0xFEFF)
    assert forbidden_form(f"# {mark}{mark}pyright: basic") == "# pyright:"
    assert forbidden_form(f"#{mark}noqa") == "# noqa"
    assert forbidden_form(f"# type{mark}:{mark}ignore") == "# type: ignore"
    assert forbidden_form(f"#{mark}type: ignore") == "# type: ignore"


def test_a_tool_form_after_other_comment_text_is_found() -> None:
    assert forbidden_form("# keep pylint: disable=unused-import") == "# pylint:"
    assert forbidden_form("# note fmt: off") == "# fmt:"
    assert forbidden_form("# keep: isort:skip") == "# isort:"
    assert forbidden_form("# empty: a tool name inside a word") is None


def test_coverage_pragmas_need_no_colon_or_space() -> None:
    assert forbidden_form("#pragmanocover") == "# pragma:"
    assert forbidden_form("# PRAGMA NO COVER") == "# pragma:"
    assert forbidden_form("# pragma not covered by tests") is None


def test_pyre_and_bandit_forms_are_found_after_other_text() -> None:
    assert forbidden_form("# why # nosec B101") == "# nosec"
    assert forbidden_form("# see pyre-ignore-all-errors") == "# pyre-ignore"


def test_a_string_holds_a_forbidden_marker_only_for_jscpd() -> None:
    assert forbidden_marker(f"'{JSCPD} : IGNORE-start'") == "# jscpd:"
    assert forbidden_marker("'# noqa'") is None
