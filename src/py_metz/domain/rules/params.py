from py_metz.domain.functions import FunctionSite, function_sites
from py_metz.domain.limits import Limits
from py_metz.domain.params.bags import TypeCatalog, type_catalog
from py_metz.domain.params.weights import weigh_parameters
from py_metz.domain.problem import Problem, RuleId
from py_metz.domain.syntax import ParsedModule

COUNT_MESSAGE = (
    "{name} takes {n} parameters counting option-bag fields (max {max}). "
    "Introduce a parameter object."
)
UNCOUNTABLE_MESSAGE = (
    "Cannot count the fields of `{type}`. Declare option-bag types in this file as a dataclass, "
    "TypedDict or NamedTuple with no other base class."
)


def _problem(site: FunctionSite, message: str) -> Problem:
    return Problem(rule=RuleId.MAX_PARAMS, location=site.location, message=message)


def _uncountable_problems(site: FunctionSite, names: tuple[str, ...]) -> list[Problem]:
    return [_problem(site, UNCOUNTABLE_MESSAGE.format(type=name)) for name in dict.fromkeys(names)]


def _site_problems(site: FunctionSite, catalog: TypeCatalog, limits: Limits) -> list[Problem]:
    weight = weigh_parameters(site, catalog)
    count = COUNT_MESSAGE.format(name=site.name, n=weight.count, max=limits.params)
    over = [_problem(site, count)] if weight.count > limits.params else []
    return over + _uncountable_problems(site, weight.uncountable)


def check_params(module: ParsedModule, limits: Limits) -> tuple[Problem, ...]:
    catalog = type_catalog(module.tree)
    found = (_site_problems(site, catalog, limits) for site in function_sites(module))
    return tuple(problem for problems in found for problem in problems)
