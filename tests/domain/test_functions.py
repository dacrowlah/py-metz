import ast
from collections.abc import Mapping

from py_metz.domain.functions import function_sites
from py_metz.domain.lines import TokenRange
from py_metz.domain.problem import Location
from tests.support.corpus import corpus_module, expr, parse

DECORATED_SITES = [
    ("traced", Location(5, 1)),
    ("wrap", Location(6, 5)),
    ("decorated", Location(16, 1)),
]
NESTED_SITES = [
    ("gather_scores", Location(1, 1)),
    ("score", Location(2, 5)),
    ("(lambda)", Location(5, 32)),
]
# method, build, static, static_self, outside, positional_only, variadic, variadic_over,
# generic, (lambda)
METHOD_FLAGS = [True, True, False, False, False, False, False, False, False, False]
CYRILLIC = "\u043a\u043b\u044e\u0447 = sorted(names, key=lambda n: n)\n"
NOT_DIRECT = (
    "class A:\n"
    "    if True:\n"
    "        def f(self): pass\n"
    "    def g(self):\n"
    "        def h(self): pass\n"
)
# Header colon after the wrapped return annotation ends at (3, 2); "    return x" ends at (4, 12);
# the lambda's body "0" spans (1, 24) to (1, 25).
WRAPPED = "def f[T: int](x=lambda: 0) -> dict[\n    str, int\n]:\n    return x\n"
WRAPPED_BODIES = [
    ("f", Location(1, 1), TokenRange(start=(3, 2), end=(4, 12))),
    ("(lambda)", Location(1, 17), TokenRange(start=(1, 24), end=(1, 25))),
]
SCOPED = (
    "class Box[T: int, *Ts, **P]:\n"
    "    def get[U: (str, bytes)](self) -> None:\n"
    "        return lambda: U\n"
    "\n"
    "    def put[T](self) -> None:\n"
    "        pass\n"
)
INT, STR, BYTES = ast.dump(expr("int")), ast.dump(expr("str")), ast.dump(expr("bytes"))
SCOPED_BOUNDS = [
    {"T": (INT,), "Ts": (), "P": (), "U": (STR, BYTES)},
    {"T": (INT,), "Ts": (), "P": (), "U": (STR, BYTES)},
    {"T": (), "Ts": (), "P": ()},
]


def _dumped(bounds: Mapping[str, tuple[ast.expr, ...]]) -> dict[str, tuple[str, ...]]:
    return {name: tuple(ast.dump(node) for node in nodes) for name, nodes in bounds.items()}


def test_function_sites_sit_on_the_def_line() -> None:
    sites = function_sites(corpus_module("decorators"))
    assert [(s.name, s.location) for s in sites] == DECORATED_SITES


def test_lambda_and_async_sites_sit_on_their_keywords() -> None:
    sites = function_sites(corpus_module("nesting_lambdas_comprehensions"))
    assert [(s.name, s.location) for s in sites] == NESTED_SITES


def test_lambda_columns_count_characters_not_bytes() -> None:
    assert [s.location for s in function_sites(parse(CYRILLIC))] == [Location(1, 26)]


def test_methods_are_direct_class_children_that_are_not_static() -> None:
    assert [s.method for s in function_sites(corpus_module("special_parameters"))] == METHOD_FLAGS


def test_only_a_def_directly_in_a_class_body_is_a_method() -> None:
    assert [s.method for s in function_sites(parse(NOT_DIRECT))] == [False, True, False]


STATIC_ALIASES = (
    "import builtins\nfrom builtins import staticmethod as imported\nalias = staticmethod\n"
    "class C:\n"
    "    @builtins.staticmethod\n    def a(self): pass\n"
    "    @alias\n    def b(self): pass\n"
    "    @imported\n    def c(self): pass\n"
    "    @classmethod\n    def d(cls): pass\n"
    "    @annotated\n    def e(self): pass\n"
    "    @abc.abstractstaticmethod\n    def f(self): pass\n"
    "annotated: Final = staticmethod\n"
)


def test_a_qualified_or_aliased_staticmethod_is_not_a_method() -> None:
    assert [s.method for s in function_sites(parse(STATIC_ALIASES))] == [
        False,
        False,
        False,
        True,
        False,
        False,
    ]


def test_bodies_start_after_the_header_colon_at_bracket_depth_zero() -> None:
    sites = function_sites(parse(WRAPPED))
    assert [(s.name, s.location, s.body) for s in sites] == WRAPPED_BODIES


def test_sites_carry_their_arguments() -> None:
    arguments = function_sites(parse("def f(a, /, b, *c, d, **e): pass\n"))[0].arguments
    groups = (arguments.posonlyargs, arguments.args, arguments.kwonlyargs)
    assert [[a.arg for a in group] for group in groups] == [["a"], ["b"], ["d"]]


def test_bounds_hold_every_type_parameter_in_scope_inner_first() -> None:
    sites = function_sites(parse(SCOPED))
    assert [_dumped(s.bounds) for s in sites] == SCOPED_BOUNDS


def test_a_module_level_site_has_no_bounds() -> None:
    assert [dict(s.bounds) for s in function_sites(parse("def f(): pass\n"))] == [{}]
