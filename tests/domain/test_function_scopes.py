import ast
from ast import unparse
from collections.abc import Mapping

from py_metz.domain.functions import function_sites
from py_metz.domain.problem import Location
from tests.support.corpus import parse

# Python evaluates decorators and parameter defaults in the enclosing scope, so a lambda there sees
# only the outer type parameters; annotations, class bases and bodies see the def's own as well.
GENERIC_DEF = (
    "class Box[T: int]:\n"
    "    @wrap(lambda: 0)\n"
    "    def put[U: str](self, x=lambda: 1, *, y=lambda: 2) -> lambda: 3:\n"
    "        return lambda: 4\n"
)
GENERIC_DEF_SCOPES = [
    (Location(2, 11), ["T"]),
    (Location(3, 29), ["T"]),
    (Location(3, 45), ["T"]),
    (Location(3, 59), ["T", "U"]),
    (Location(4, 16), ["T", "U"]),
]
GENERIC_CLASS = (
    "@wrap(lambda: 0)\n"
    "class Box[V: int](make(lambda: 1), metaclass=lambda: 2):\n"
    "    attribute = lambda: 3\n"
)
GENERIC_CLASS_SCOPES = [
    (Location(1, 7), list[str]()),
    (Location(2, 24), ["V"]),
    (Location(2, 46), ["V"]),
    (Location(3, 17), ["V"]),
]
SHADOWED = "def outer[T: int]():\n    @wrap(lambda: 0)\n    def inner[T: str](x=lambda: 1): pass\n"
SHADOWED_SCOPES = [
    (Location(2, 11), ["T: int"]),
    (Location(3, 25), ["T: int"]),
]


def _lambda_scopes(source: str) -> list[tuple[Location, list[str]]]:
    sites = function_sites(parse(source))
    return [(s.location, list(s.bounds)) for s in sites if s.name == "(lambda)"]


def _shown(bounds: Mapping[str, tuple[ast.expr, ...]]) -> list[str]:
    return [f"{n}: " + ", ".join(unparse(node) for node in b) for n, b in bounds.items()]


def _lambda_bounds(source: str) -> list[tuple[Location, list[str]]]:
    sites = function_sites(parse(source))
    shown = [(s.location, _shown(s.bounds)) for s in sites]
    return [pair for pair, s in zip(shown, sites, strict=True) if s.name == "(lambda)"]


def test_a_generic_defs_decorator_and_defaults_do_not_see_its_own_type_parameters() -> None:
    assert _lambda_scopes(GENERIC_DEF) == GENERIC_DEF_SCOPES


def test_a_generic_classs_decorator_does_not_see_its_type_parameters_but_bases_do() -> None:
    assert _lambda_scopes(GENERIC_CLASS) == GENERIC_CLASS_SCOPES


def test_a_decorator_and_a_default_see_the_outer_bound_not_the_shadowing_one() -> None:
    assert _lambda_bounds(SHADOWED) == SHADOWED_SCOPES
