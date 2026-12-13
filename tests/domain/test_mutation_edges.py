import ast

import pytest

from py_metz.domain.functions import function_sites
from py_metz.domain.lines import tokens_in
from py_metz.domain.params.bags import type_catalog
from py_metz.domain.params.weights import ParamWeight, weigh_parameters
from py_metz.domain.problem import Location
from py_metz.domain.syntax import Comment, ParsedModule, end_of
from py_metz.domain.waivers.directive import DirectiveReason, Malformed, parse_directive
from tests.support.corpus import parse

HEAD = "from typing import TypedDict, Unpack\n\nclass Kw(TypedDict):\n    a: int\n\n"
LAMBDA_IN_COMPREHENSION = "[lambda: [1]for x in y]\n"
# `def f(a=f"(", b=1):`: the header colon sits at column 18, so the body starts at (1, 19).
FSTRING_HEADER = 'def f(a=f"(", b=1):\n    return a\n'


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('def f(**kw: Unpack["Missing"]): pass', ParamWeight(count=1, uncountable=("Missing",))),
        ("def f(**kw: Unpack[1]): pass", ParamWeight(count=1, uncountable=("1",))),
        ("def f(x: make()[int]): pass", ParamWeight(count=1, uncountable=())),
    ],
)
def test_odd_unpack_and_annotation_shapes_weigh_what_they_name(
    source: str, expected: ParamWeight
) -> None:
    module = parse(HEAD + source)
    assert weigh_parameters(function_sites(module)[0], type_catalog(module.tree)) == expected


def test_a_malformed_directive_keeps_its_location() -> None:
    comment = Comment(line=4, column=5, text="# metz: disable-next-line max-params")
    assert parse_directive(comment) == Malformed(
        location=Location(4, 5), reason=DirectiveReason.MISSING_DESCRIPTION, rule=""
    )


def test_a_node_without_an_end_column_ends_at_column_zero() -> None:
    module = ParsedModule(tree=ast.Module([], []), tokens=(), comments=(), lines=("x",))
    node = ast.Name(id="x", lineno=1, col_offset=0, end_lineno=1, end_col_offset=None)
    assert end_of(module, node) == (1, 0)


def test_a_token_that_starts_where_a_lambda_ends_is_outside_it() -> None:
    module = parse(LAMBDA_IN_COMPREHENSION)
    body = function_sites(module)[0].body
    assert [t.string for t in tokens_in(module.tokens, body)] == ["[", "1", "]"]


def test_a_parenthesis_inside_an_fstring_does_not_change_the_header_depth() -> None:
    assert function_sites(parse(FSTRING_HEADER))[0].body.start == (1, 19)
