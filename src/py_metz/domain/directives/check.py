from collections.abc import Callable, Sequence

from py_metz.domain.directives.forbidden import forbidden_form, forbidden_marker
from py_metz.domain.problem import Location, Problem, RuleId
from py_metz.domain.syntax import Comment, Remarks
from py_metz.domain.waivers.directive import DirectiveReason, Malformed, parse_directive

FORBIDDEN = (
    "`{form}` is forbidden; waive a py-metz rule with "
    "`# metz: disable-next-line <rule> -- WAIVER: <reason>`, "
    "and fix any other tool's finding in the code"
)
MESSAGES: dict[DirectiveReason, str] = {
    DirectiveReason.MALFORMED: (
        "only `# metz: disable-next-line <rule> -- WAIVER: <reason>` may waive a rule, "
        "one site at a time"
    ),
    DirectiveReason.BLANKET: "`# metz: disable-next-line` must name the rule(s) it waives",
    DirectiveReason.UNKNOWN_RULE: (
        "`{rule}` is not a py-metz rule; waivable rules are max-counted-lines and max-params"
    ),
    DirectiveReason.MISSING_DESCRIPTION: "`# metz: disable-next-line` needs `-- <description>`",
    DirectiveReason.MISSING_WAIVER: (
        "waiving a rule needs `-- WAIVER: <reason of at least 20 letters or digits>`"
    ),
}


def _problem(comment: Comment, message: str) -> Problem:
    location = Location(comment.line, comment.column)
    return Problem(rule=RuleId.DIRECTIVES, location=location, message=message)


def _message(comment: Comment) -> str | None:
    form = forbidden_form(comment.text)
    if form is not None:
        return FORBIDDEN.format(form=form)
    parsed = parse_directive(comment)
    return _malformed(parsed) if isinstance(parsed, Malformed) else None


def _malformed(parsed: Malformed) -> str:
    return MESSAGES[parsed.reason].format(rule=parsed.rule)


def _marker(string: Comment) -> str | None:
    form = forbidden_marker(string.text)
    return None if form is None else FORBIDDEN.format(form=form)


def _checked(texts: Sequence[Comment], message: Callable[[Comment], str | None]) -> list[Problem]:
    return [_problem(text, found) for text in texts if (found := message(text))]


def directive_problems(remarks: Remarks) -> tuple[Problem, ...]:
    found = _checked(remarks.comments, _message) + _checked(remarks.strings, _marker)
    return tuple(sorted(found, key=lambda problem: problem.location))
