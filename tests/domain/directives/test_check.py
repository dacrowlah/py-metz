from py_metz.domain.directives.check import directive_problems
from py_metz.domain.problem import Location, Problem, RuleId
from py_metz.domain.syntax import Comment, ParseFailure, Remarks, read_remarks
from tests.support.corpus import corpus_source

FORBIDDEN = (
    "`{form}` is forbidden; waive a py-metz rule with "
    "`# metz: disable-next-line <rule> -- WAIVER: <reason>`, "
    "and fix any other tool's finding in the code"
)
MALFORMED = "only `# metz: disable-next-line <rule> -- WAIVER: <reason>` may waive a rule, one site at a time"
BLANKET = "`# metz: disable-next-line` must name the rule(s) it waives"
UNKNOWN_RULE = "`{rule}` is not a py-metz rule; waivable rules are max-counted-lines and max-params"
MISSING_DESCRIPTION = "`# metz: disable-next-line` needs `-- <description>`"
MISSING_WAIVER = "waiving a rule needs `-- WAIVER: <reason of at least 20 letters or digits>`"
REASON = "a reason with more than twenty letters"


FIXTURE_PROBLEMS = [
    (1, 12, FORBIDDEN.format(form="# noqa")),
    (3, 17, FORBIDDEN.format(form="# type: ignore")),
    (4, 16, FORBIDDEN.format(form="# type: ignore")),
    (5, 16, FORBIDDEN.format(form="# pyright:")),
    (6, 1, FORBIDDEN.format(form="# fmt:")),
    (7, 1, FORBIDDEN.format(form="# ruff:")),
    (8, 1, FORBIDDEN.format(form="# pragma:")),
    (9, 1, MALFORMED),
    (10, 1, MISSING_DESCRIPTION),
    (11, 1, MISSING_WAIVER),
    (12, 1, MISSING_WAIVER),
    (13, 1, UNKNOWN_RULE.format(rule="no-such-rule")),
    (14, 1, BLANKET),
    (15, 1, MALFORMED),
    (18, 12, FORBIDDEN.format(form="# noqa")),
    (19, 14, FORBIDDEN.format(form="# fmt:")),
    (20, 13, FORBIDDEN.format(form="# noqa")),
    (21, 1, FORBIDDEN.format(form="# fmt:")),
    (22, 1, FORBIDDEN.format(form="# yapf:")),
    (23, 1, FORBIDDEN.format(form="# yapf:")),
    (24, 1, MALFORMED),
    (25, 1, MALFORMED),
    (26, 1, MALFORMED),
    (27, 1, MALFORMED),
]


def _comments(source: str) -> Remarks:
    remarks = read_remarks(source)
    assert not isinstance(remarks, ParseFailure), remarks
    return remarks


def _of(*comments: Comment) -> Remarks:
    return Remarks(comments, ())


def _found(source: str) -> list[tuple[int, int, str]]:
    problems = directive_problems(_comments(source))
    return [(p.location.line, p.location.column, p.message) for p in problems]


def test_directives_fixture_problems() -> None:
    assert _found(corpus_source("directives")) == FIXTURE_PROBLEMS


def test_a_problem_carries_the_directives_rule_and_the_comment_location() -> None:
    comment = Comment(line=7, column=3, text="# noqa")
    assert directive_problems(_of(comment)) == (
        Problem(
            rule=RuleId.DIRECTIVES,
            location=Location(7, 3),
            message=FORBIDDEN.format(form="# noqa"),
        ),
    )


def test_a_waiver_spelled_without_surrounding_space_is_malformed() -> None:
    text = "# metz: disable-next-line max-params--WAIVER: " + REASON
    assert [p.message for p in directive_problems(_of(Comment(1, 1, text)))] == [MALFORMED]


def test_a_well_formed_waiver_and_plain_comments_have_no_problem() -> None:
    waiver = "# metz: disable-next-line max-params -- WAIVER: " + REASON
    comments = [Comment(1, 1, waiver), Comment(2, 1, "# note")]
    assert directive_problems(_of(*comments)) == ()


def test_a_forbidden_form_after_a_valid_waiver_is_still_reported() -> None:
    text = "# metz: disable-next-line max-params -- WAIVER: " + REASON + " # noqa"
    assert [p.message for p in directive_problems(_of(Comment(1, 1, text)))] == [
        FORBIDDEN.format(form="# noqa")
    ]


def test_a_jscpd_marker_inside_a_string_is_forbidden() -> None:
    marker = f"{'jscpd'}:ignore-start"
    strings = (Comment(3, 5, f'"{marker}"'), Comment(1, 9, "plain text"))
    assert directive_problems(Remarks((), strings)) == (
        Problem(
            rule=RuleId.DIRECTIVES,
            location=Location(3, 5),
            message=FORBIDDEN.format(form="# jscpd:"),
        ),
    )


def test_other_forms_inside_a_string_are_text() -> None:
    assert directive_problems(Remarks((), (Comment(1, 5, '"# noqa # type: ignore"'),))) == ()


def test_comment_and_string_problems_come_in_location_order() -> None:
    comments = (Comment(4, 1, "# noqa"),)
    strings = (Comment(2, 5, f'"{"jscpd"} : ignore-end"'),)
    found = directive_problems(Remarks(comments, strings))
    assert [problem.location for problem in found] == [Location(2, 5), Location(4, 1)]
