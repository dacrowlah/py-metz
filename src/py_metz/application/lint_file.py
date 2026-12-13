from py_metz.application.finding import at_start
from py_metz.application.ports.formatter import Formatted, Formatter, Unformattable
from py_metz.domain.limits import Limits
from py_metz.domain.measure import measure_module
from py_metz.domain.problem import Problem, RuleId
from py_metz.domain.rules.counted_lines import check_counted_lines
from py_metz.domain.rules.params import check_params
from py_metz.domain.syntax import ParsedModule, ParseFailure, parse_module
from py_metz.domain.waivers.apply import apply_waivers
from py_metz.domain.waivers.directive import waivers_in

PARSE_ERROR = "Cannot parse this file, so it cannot be checked: {detail}"
UNFORMATTED = (
    "File is not `ruff format` output; counted lines are measured on it. Run `ruff format`."
)


def _parse_error(detail: str) -> tuple[Problem, ...]:
    return at_start(RuleId.PARSE_ERROR, PARSE_ERROR.format(detail=detail))


def _problems(module: ParsedModule, limits: Limits) -> tuple[Problem, ...]:
    problems = check_counted_lines(measure_module(module), limits) + check_params(module, limits)
    return apply_waivers(problems, waivers_in(module.comments))


def _measured(module: ParsedModule, limits: Limits) -> tuple[Problem, ...]:
    try:
        return _problems(module, limits)
    except RecursionError as error:
        return _parse_error(str(error))


def _checked(source: str, limits: Limits) -> tuple[Problem, ...]:
    module = parse_module(source)
    if isinstance(module, ParseFailure):
        return _parse_error(module.detail)
    return _measured(module, limits)


def _verdict(
    formatted: Formatted | Unformattable, source: str, limits: Limits
) -> tuple[Problem, ...]:
    if isinstance(formatted, Unformattable):
        return _parse_error(formatted.detail)
    if formatted.text != source:
        return at_start(RuleId.UNFORMATTED, UNFORMATTED)
    return _checked(source, limits)


def lint_source(
    path: str, source: str, formatter: Formatter, limits: Limits
) -> tuple[Problem, ...]:
    return _verdict(formatter.format(path, source), source, limits)
