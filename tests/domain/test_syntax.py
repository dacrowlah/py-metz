import ast
import warnings

from py_metz.domain.syntax import (
    Comment,
    ParsedModule,
    ParseFailure,
    Remarks,
    parse_module,
    read_remarks,
)
from tests.support.corpus import parse, tokens_of

SOURCE = "x = 1  # c\n"
LINE_SEPARATOR_SOURCE = 's = "a\u2028b"\n'


def test_a_syntax_error_is_a_parse_failure() -> None:
    assert type(parse_module("def (:\n")) is ParseFailure


def test_a_syntax_error_keeps_its_detail() -> None:
    assert parse_module("def (:\n") == ParseFailure("invalid syntax (<unknown>, line 1)")


def test_an_unterminated_string_keeps_the_compiler_detail() -> None:
    assert parse_module('x = """open\n') == ParseFailure(
        "unterminated triple-quoted string literal (detected at line 1) (<unknown>, line 1)"
    )


def test_read_remarks_keeps_strings_apart_from_comments() -> None:
    assert read_remarks('x = "# not"  # yes\n') == Remarks(
        comments=(Comment(line=1, column=14, text="# yes"),),
        strings=(Comment(line=1, column=5, text='"# not"'),),
    )


def test_read_remarks_keeps_each_literal_part_of_an_f_string() -> None:
    assert read_remarks('f"a{b}c"\n') == Remarks(
        comments=(), strings=(Comment(1, 3, "a"), Comment(1, 7, "c"))
    )


def test_comment_columns_count_characters_not_bytes() -> None:
    remarks = read_remarks('"\u043a\u043b\u044e\u0447"  # c\n')
    assert remarks == Remarks(
        (Comment(1, 9, "# c"),), (Comment(1, 1, '"\u043a\u043b\u044e\u0447"'),)
    )


def test_read_remarks_reports_a_token_error() -> None:
    assert read_remarks('x = """open\n') == ParseFailure("('EOF in multi-line string', (1, 5))")


def test_a_parsed_module_keeps_tree_tokens_comments_and_lines() -> None:
    module = parse(SOURCE)
    assert ast.dump(module.tree) == ast.dump(ast.parse(SOURCE))
    assert module.tokens == tokens_of(SOURCE)
    assert module.comments == (Comment(1, 8, "# c"),)
    assert module.lines == ("x = 1  # c", "")


def test_lines_split_only_on_newlines() -> None:
    assert parse(LINE_SEPARATOR_SOURCE).lines == ('s = "a\u2028b"', "")


def test_a_syntax_warning_neither_prints_nor_fails_the_parse() -> None:
    with warnings.catch_warnings(action="error"):
        module = parse_module('x = "\\d"\n')
    assert type(module) is ParsedModule
