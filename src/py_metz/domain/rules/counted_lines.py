from py_metz.domain.limits import Limits
from py_metz.domain.measure import FunctionMeasure, ModuleMeasure
from py_metz.domain.problem import Location, Problem, RuleId

FILE_MESSAGE = "Module has {n} counted lines (max {max}). Extract a collaborator module."
FUNCTION_MESSAGE = (
    "{name} has {n} counted lines (max {max}). Extract smaller, well-named functions."
)


def _problem(location: Location, message: str) -> Problem:
    return Problem(rule=RuleId.MAX_COUNTED_LINES, location=location, message=message)


def _file_problems(measure: ModuleMeasure, limits: Limits) -> tuple[Problem, ...]:
    if measure.file_lines <= limits.file:
        return ()
    message = FILE_MESSAGE.format(n=measure.file_lines, max=limits.file)
    return (_problem(Location(measure.first_code_line, 1), message),)


def _function_problem(function: FunctionMeasure, limits: Limits) -> Problem:
    message = FUNCTION_MESSAGE.format(
        name=function.site.name, n=function.lines, max=limits.function
    )
    return _problem(function.site.location, message)


def check_counted_lines(measure: ModuleMeasure, limits: Limits) -> tuple[Problem, ...]:
    over = (function for function in measure.functions if function.lines > limits.function)
    return _file_problems(measure, limits) + tuple(_function_problem(f, limits) for f in over)
