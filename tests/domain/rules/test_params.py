from py_metz.domain.limits import PRODUCTION_LIMITS, Limits
from py_metz.domain.problem import Location, Problem, RuleId
from py_metz.domain.rules.params import check_params
from tests.support.corpus import corpus_module, parse

TAKES = (
    " takes {n} parameters counting option-bag fields (max {max}). Introduce a parameter object."
)
CANNOT = (
    "Cannot count the fields of `{type}`. Declare option-bag types in this file as a dataclass, "
    "TypedDict or NamedTuple with no other base class."
)
CARD = (
    "from dataclasses import dataclass\n\n\n@dataclass\nclass CardProps:\n"
    "    a: int\n    b: int\n    c: int\n    d: int\n    e: int\n\n\n"
    "def card(props: CardProps) -> None:\n    pass\n"
)
FOUR = "def f(a, b, c, d): pass\n"
FIVE = "def f(a, b, c, d, e): pass\n"


def _over(name: str, line: int, column: int, n: int) -> Problem:
    message = name + TAKES.format(n=n, max=4)
    return Problem(rule=RuleId.MAX_PARAMS, location=Location(line, column), message=message)


def _cannot(line: int, column: int, name: str) -> Problem:
    message = CANNOT.format(type=name)
    return Problem(rule=RuleId.MAX_PARAMS, location=Location(line, column), message=message)


def test_special_parameter_problems() -> None:
    assert check_params(corpus_module("special_parameters"), PRODUCTION_LIMITS) == (
        _over("build", 6, 5, 5),
        _over("static_self", 14, 5, 5),
        _over("outside", 18, 1, 5),
        _over("positional_only", 22, 1, 5),
        _over("variadic_over", 30, 1, 5),
        _over("(lambda)", 38, 11, 5),
    )


def test_bag_problems() -> None:
    assert check_params(corpus_module("bags"), PRODUCTION_LIMITS) == (
        _over("render_too_many", 47, 1, 5),
        _over("maybe", 59, 1, 5),
        _cannot(63, 1, "DerivedOpts"),
        _cannot(67, 1, "ImportedOptions"),
    )


def test_edge_problems() -> None:
    assert check_params(corpus_module("param_edges"), PRODUCTION_LIMITS) == (
        _over("tupled", 37, 1, 5),
        _cannot(49, 1, "ImportedKwargs"),
        _over("bounded", 53, 1, 5),
        _over("typevar_bounded", 61, 1, 5),
        _cannot(69, 1, "elsewhere.RenderOptions"),
        _cannot(73, 1, "GuardedOpts"),
    )


def test_the_props_suffix_is_a_bag() -> None:
    assert check_params(parse(CARD), PRODUCTION_LIMITS) == (_over("card", 13, 1, 5),)


def test_four_parameters_pass_and_five_fail() -> None:
    assert check_params(parse(FOUR), PRODUCTION_LIMITS) == ()
    assert check_params(parse(FIVE), PRODUCTION_LIMITS) == (_over("f", 1, 1, 5),)


def test_the_limit_comes_from_the_limits() -> None:
    limits = Limits(file=100, function=5, params=5)
    assert check_params(parse(FIVE), limits) == ()


def test_the_count_message_in_full() -> None:
    message = check_params(parse(CARD), PRODUCTION_LIMITS)[0].message
    assert message == (
        "card takes 5 parameters counting option-bag fields (max 4). Introduce a parameter object."
    )


def test_the_uncountable_message_in_full() -> None:
    message = check_params(corpus_module("bags"), PRODUCTION_LIMITS)[2].message
    assert message == (
        "Cannot count the fields of `DerivedOpts`. Declare option-bag types in this file as a "
        "dataclass, TypedDict or NamedTuple with no other base class."
    )


def test_the_max_in_the_message_comes_from_the_limits() -> None:
    limits = Limits(file=100, function=5, params=3)
    assert check_params(parse(FOUR), limits) == (
        Problem(
            rule=RuleId.MAX_PARAMS,
            location=Location(1, 1),
            message="f takes 4 parameters counting option-bag fields (max 3). Introduce a parameter object.",
        ),
    )


BOTH = (
    "class DerivedOpts(Base):\n    pass\n\n\ndef f(a: DerivedOpts, b: DerivedOpts, c, d, e): pass\n"
)


def test_the_count_problem_precedes_one_report_per_uncountable_name() -> None:
    assert check_params(parse(BOTH), PRODUCTION_LIMITS) == (
        _over("f", 5, 1, 5),
        _cannot(5, 1, "DerivedOpts"),
    )
