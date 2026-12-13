import pytest

from py_metz.domain.lines import CLOSERS, TokenRange, countable_lines, tokens_in
from tests.support.corpus import tokens_of

CLOSER_CASES = [
    ("f(\n    1\n)\n", frozenset({1, 2})),
    ("x = [\n    1\n]\n", frozenset({1, 2})),
    ("x = {\n    1\n}\n", frozenset({1, 2})),
    ("x = (\n    1\n    ,\n)\n", frozenset({1, 2})),
    ("x = 1\n;\n", frozenset({1})),
    ("if (\n    a\n):\n    pass\n", frozenset({1, 2, 3, 4})),
]
FSTRING = 'x = f"""a\n{b}\n\nc"""\n'
TWO_LINES = "a = 1\nb = 2\n"


@pytest.mark.parametrize(("source", "lines"), CLOSER_CASES)
def test_each_closer_alone_never_counts_and_a_colon_line_does(
    source: str, lines: frozenset[int]
) -> None:
    assert countable_lines(tokens_of(source)) == lines


def test_the_closers_are_the_five_plugin_closers() -> None:
    assert frozenset({")", "]", "}", ";", ","}) == CLOSERS


def test_closing_lines_never_count() -> None:
    assert countable_lines(tokens_of("x = [\n    1,\n]\nf(\n    2,\n)\n")) == frozenset(
        {1, 2, 4, 5}
    )


def test_a_multiline_string_counts_its_non_blank_lines() -> None:
    assert countable_lines(tokens_of('s = """\na\n\nb\n"""\n')) == frozenset({1, 2, 4, 5})


def test_a_string_line_of_characters_outside_the_javascript_space_set_counts() -> None:
    source = 's = """\n\x1c\n\x1f\n\x85\n\u2028\n"""\n'
    assert countable_lines(tokens_of(source)) == frozenset({1, 2, 3, 4, 6})


def test_fstring_parts_count_their_non_blank_lines() -> None:
    assert countable_lines(tokens_of(FSTRING)) == frozenset({1, 2, 4})


def test_comments_blank_lines_and_layout_tokens_never_count() -> None:
    assert countable_lines(tokens_of("if a:\n    # note\n\n    b\nc\n")) == frozenset({1, 4, 5})


def test_no_tokens_count_no_lines() -> None:
    assert countable_lines(()) == frozenset()


def test_tokens_in_includes_the_start_and_excludes_the_end() -> None:
    inside = tokens_in(tokens_of(TWO_LINES), TokenRange(start=(1, 4), end=(2, 1)))
    assert tuple(token.string for token in inside) == ("1", "\n", "b")
