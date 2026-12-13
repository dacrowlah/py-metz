import pytest

from py_metz.domain.functions import function_sites
from py_metz.domain.params.bags import type_catalog
from py_metz.domain.params.weights import ParamWeight, weigh_parameters
from tests.support.corpus import parse, weights

SPECIAL = {
    "method 2:5": 4,
    "build 6:5": 5,
    "static 10:5": 4,
    "static_self 14:5": 5,
    "outside 18:1": 5,
    "positional_only 22:1": 5,
    "variadic 26:1": 4,
    "variadic_over 30:1": 5,
    "generic 34:1": 2,
    "(lambda) 38:11": 5,
}
BAGS = {
    "render 43:1": 4,
    "render_too_many 47:1": 5,
    "render_request 51:1": 4,
    "upload 55:1": 4,
    "maybe 59:1": 5,
    "derived 63:1": 1,
    "imported 67:1": 1,
}
EDGES = {
    "bare 33:1": 2,
    "tupled 37:1": 5,
    "homogeneous 41:1": 2,
    "unpacked 45:1": 3,
    "unpacked_imported 49:1": 1,
    "bounded 53:1": 5,
    "constrained 57:1": 3,
    "typevar_bounded 61:1": 5,
    "free_generic 65:1": 1,
    "qualified 69:1": 1,
    "guarded 73:1": 1,
    "method 78:5": 4,
}
HEAD = (
    "from typing import TypedDict, TypeVar, Unpack\n\n"
    "class RenderOptions(TypedDict):\n    a: int\n    b: int\n\n"
)


def _w(count: int, *uncountable: str) -> ParamWeight:
    return ParamWeight(count=count, uncountable=uncountable)


WEIGH_CASES = [
    ("class C:\n    def f(*, a): pass", _w(1)),
    ("class C:\n    def f(self, /, a): pass", _w(1)),
    ("def f(a: RenderOptions[int]): pass", _w(2)),
    ("def f(**kw: Unpack[RenderOptions[int]]): pass", _w(2)),
    (
        "class Upload[T](TypedDict):\n    a: int\n    b: int\ndef f(**kw: Unpack[Upload[int]]): pass",
        _w(2),
    ),
    ("def f(a: RenderOptions, b: DerivedOpts | RenderOptions): pass", _w(3, "DerivedOpts")),
    ("def f(a, b=1, /, c=2, *, d: int = 3): pass", _w(4)),
    ("def f(*args: *tuple[()]): pass", _w(0)),
    ("def f(*args: *typing.Tuple[int, str]): pass", _w(2)),
    ("def f(*args: *tuple[int, str, bytes]): pass", _w(3)),
    ("def f(*args: Unpack[tuple[int, str, bytes]]): pass", _w(3)),
    ("def f(*args: typing.Unpack[typing.Tuple[int, str]]): pass", _w(2)),
    ("def f(*args: Unpack[tuple[()]]): pass", _w(0)),
    ("def f(*args: Unpack[tuple[int, ...]]): pass", _w(1)),
    ("def f(*args: Unpack[Ts]): pass", _w(1)),
    ("def f(*args: Unpack[tuple[int, str]], **kw: Unpack[RenderOptions]): pass", _w(4)),
    ("def f(*args: Unpack[tuple[int, str, bytes],]): pass", _w(3)),
    ("def f(*args: Unpack[(tuple[int, str],)]): pass", _w(2)),
    ("def f(*args: Annotated[Unpack[tuple[int, str, bytes]], 'x']): pass", _w(3)),
    ("def f(*args: Annotated[*tuple[int, str], 'x']): pass", _w(2)),
    ("def f(*args: Annotated[tuple[int, str], 'x']): pass", _w(1)),
    ("def f(*args: Annotated[()]): pass", _w(1)),
    ("def f(*args: *Annotated[tuple[int, str, bytes], 'x']): pass", _w(3)),
    ("def f(**kw: Annotated[Unpack[RenderOptions], 'x']): pass", _w(2)),
    ("def f(*args: Annotated[Annotated[Unpack[tuple[int, int, int]], 1], 2]): pass", _w(3)),
    ("def f(*args: Unpack[Annotated[tuple[int, str, bytes], 'x']]): pass", _w(3)),
    ("def f(**kw: Unpack[Annotated[RenderOptions, 'x']]): pass", _w(2)),
    ("def f(*args: tuple[int, str]): pass", _w(1)),
    ("def f(**kwargs: dict[str, int]): pass", _w(1)),
    ("def f(**kwargs: Unpack[RenderOptions]): pass", _w(2)),
    ("def f(**kwargs: typing.Unpack[Missing]): pass", _w(1, "Missing")),
    ("def f(**kwargs: Unpack[mod.Kw]): pass", _w(1, "mod.Kw")),
    ("def f[T: T](x: T): pass", _w(1, "T")),
    ("def f[A: B, B: A](x: A): pass", _w(1, "A")),
    ("def f[T: int](x: T, y: typing.Sized): pass", _w(2)),
    ("def f[T: mod.Other](x: T): pass", _w(1)),
    ("def f[T: int](x: Free): pass\nFree = TypeVar('Free', bound=RenderOptions)", _w(2)),
    ("Free = TypeVar('Free', bound=RenderOptions)\ndef f[Free](x: Free): pass", _w(1)),
    ("def f(a: RenderOptions | Missing | DerivedOpts): pass", _w(1, "DerivedOpts")),
    ("def f(**kw: 'Unpack[RenderOptions]'): pass", _w(2)),
    ("def f(**kw: Unpack['RenderOptions']): pass", _w(2)),
    ("def f(*args: '*tuple[int, str, bytes]'): pass", _w(3)),
    ("def f(*args: 'Unpack[tuple[int, str, bytes]]'): pass", _w(3)),
    ("def f(*args: 'tuple[int, str] # note'): pass", _w(1)),
    ("def f(*args: 'int, str'): pass", _w(1)),
    ("def f(*args: '(('): pass", _w(1)),
    ("def f(*args: '*tuple[int, str, bytes], int'): pass", _w(1)),
    ("def f(*args: 'tuple[int]) + (int'): pass", _w(1)),
    ("def f(**kw: Unpack[RenderOptions | RenderOptions]): pass", _w(2)),
    ("def f(**kw: 'Unpack[RenderOptions'): pass", _w(1)),
    ("T = typing_extensions.TypeVar('T', bound=RenderOptions)\ndef f(x: T): pass", _w(2)),
]


@pytest.mark.parametrize(("source", "expected"), WEIGH_CASES)
def test_parameter_weights_in_edge_cases(source: str, expected: ParamWeight) -> None:
    module = parse(HEAD + source)
    site = function_sites(module)[0]
    assert weigh_parameters(site, type_catalog(module.tree)) == expected


def test_special_parameter_weights() -> None:
    assert weights("special_parameters") == SPECIAL


def test_bag_weights() -> None:
    assert weights("bags") == BAGS


def test_rest_generic_and_qualified_weights() -> None:
    assert weights("param_edges") == EDGES
