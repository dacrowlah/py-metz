from py_metz.domain.problem import Location, RuleId
from py_metz.domain.syntax import Comment
from py_metz.domain.waivers.directive import (
    DirectiveReason,
    Malformed,
    Waiver,
    parse_directive,
    waivers_in,
)

HEAD = "# metz: disable-next-line max-params -- WAIVER: "
LONG = "a reason with more than twenty letters"
MALFORMED = (DirectiveReason.MALFORMED, "")
MISSING_WAIVER = (DirectiveReason.MISSING_WAIVER, "")
CASES = {
    "#metz: disable-next-line max-params -- WAIVER: " + LONG: MALFORMED,
    "# metz : disable-next-line max-params -- WAIVER: " + LONG: MALFORMED,
    "#  metz: disable-next-line max-params -- WAIVER: " + LONG: MALFORMED,
    "#\tmetz: disable-next-line max-params -- WAIVER: " + LONG: MALFORMED,
    "# metz:": MALFORMED,
    "# metz: disable-next-line max-params -- legacy, see WAIVER: aaaaaaaaaaaaaaaaaaaa": MISSING_WAIVER,
    "# metz: disable-next-line max-params, foo, bar -- WAIVER: " + LONG: (
        DirectiveReason.UNKNOWN_RULE,
        "foo",
    ),
    "# metz: enable max-params": MALFORMED,
    "# metz: disable-next-line\tmax-params -- WAIVER: " + LONG: MALFORMED,
    "# metz: disable-next-line no-such-rule": (DirectiveReason.UNKNOWN_RULE, "no-such-rule"),
    "# metz: disable-next-line unused-waiver -- WAIVER: " + LONG: (
        DirectiveReason.UNKNOWN_RULE,
        "unused-waiver",
    ),
    HEAD + "____________________ !!!!": MISSING_WAIVER,
    "# metz: disable max-params": MALFORMED,
    "# METZ: disable-next-line max-params -- WAIVER: twenty one letters here ok": MALFORMED,
    "# metz: disable-next-linemax-params -- WAIVER: " + LONG: MALFORMED,
    "# metz: disable-next-line -- WAIVER: " + LONG: (DirectiveReason.BLANKET, ""),
    "# metz: disable-next-line no-such-rule -- WAIVER: " + LONG: (
        DirectiveReason.UNKNOWN_RULE,
        "no-such-rule",
    ),
    "# metz: disable-next-line max-params": (DirectiveReason.MISSING_DESCRIPTION, ""),
    "# metz: disable-next-line max-params --": (DirectiveReason.MISSING_DESCRIPTION, ""),
    "# metz: disable-next-line max-params -- legacy": MISSING_WAIVER,
    "# metz: disable-next-line max-params -- waiver: " + LONG: MISSING_WAIVER,
    HEAD + "too short": MISSING_WAIVER,
}


def comment(text: str) -> Comment:
    return Comment(line=4, column=5, text=text)


def reason_of(parsed: Waiver | Malformed | None) -> tuple[DirectiveReason, str]:
    assert isinstance(parsed, Malformed), parsed
    return (parsed.reason, parsed.rule)


def test_a_well_formed_waiver_names_its_rules() -> None:
    text = "# metz: disable-next-line max-params, max-counted-lines -- WAIVER: " + LONG
    assert parse_directive(comment(text)) == Waiver(
        location=Location(4, 5), rules=frozenset({RuleId.MAX_PARAMS, RuleId.MAX_COUNTED_LINES})
    )


def test_each_malformed_spelling_has_its_reason() -> None:
    assert {t: reason_of(parse_directive(comment(t))) for t in CASES} == CASES


def test_a_reason_of_exactly_twenty_letters_or_digits_passes() -> None:
    parsed = parse_directive(comment(HEAD + "abcde fghij klmno pqrs1"))
    assert parsed == Waiver(location=Location(4, 5), rules=frozenset({RuleId.MAX_PARAMS}))


def test_a_reason_of_nineteen_letters_or_digits_is_missing_its_waiver() -> None:
    parsed = parse_directive(comment(HEAD + "abcde fghij klmno pqrs"))
    assert reason_of(parsed) == MISSING_WAIVER


def test_a_directive_after_other_comment_text_is_malformed() -> None:
    parsed = parse_directive(comment("# reason first " + HEAD + LONG))
    assert reason_of(parsed) == MALFORMED


def test_a_directive_may_end_right_after_the_keyword() -> None:
    parsed = parse_directive(comment("# metz: disable-next-line"))
    assert reason_of(parsed) == (DirectiveReason.BLANKET, "")


def test_ordinary_comments_are_not_directives() -> None:
    assert parse_directive(comment("# explains metzger's rule")) is None


def test_waivers_in_keeps_only_well_formed_waivers() -> None:
    good = comment(HEAD + LONG)
    found = waivers_in([comment("# note"), comment("# metz: disable x"), good])
    assert found == (Waiver(location=Location(4, 5), rules=frozenset({RuleId.MAX_PARAMS})),)


def test_prose_mentioning_metz_with_a_colon_is_not_a_directive() -> None:
    assert parse_directive(comment("# see metz: the docs")) is None


def test_reason_values_are_the_directive_ids() -> None:
    ids = [reason.value for reason in DirectiveReason]
    assert ids == ["malformed", "blanket", "unknown-rule", "missing-description", "missing-waiver"]


def test_the_separator_needs_whitespace_on_both_sides() -> None:
    glued = [
        "# metz: disable-next-line max-params--WAIVER: " + LONG,
        "# metz: disable-next-line max-params --WAIVER: " + LONG,
        "# metz: disable-next-line max-params-- WAIVER: " + LONG,
        "# metz: disable-next-line max-params --- WAIVER: " + LONG,
    ]
    assert [reason_of(parse_directive(comment(text))) for text in glued] == [MALFORMED] * 4


def test_a_separator_may_end_the_comment_or_follow_the_keyword() -> None:
    bare = parse_directive(comment("# metz: disable-next-line -- WAIVER: " + LONG))
    assert reason_of(bare) == (DirectiveReason.BLANKET, "")
    assert reason_of(parse_directive(comment("# metz: disable-next-line max-params --"))) == (
        DirectiveReason.MISSING_DESCRIPTION,
        "",
    )


def test_only_the_first_separator_splits_the_reason() -> None:
    text = HEAD + "reason one -- reason two is fine"
    expected = Waiver(location=Location(4, 5), rules=frozenset({RuleId.MAX_PARAMS}))
    assert parse_directive(comment(text)) == expected


def test_a_glued_separator_before_a_spaced_one_is_malformed() -> None:
    text = "# metz: disable-next-line max-params--WAIVER: x -- more reason here"
    assert reason_of(parse_directive(comment(text))) == MALFORMED


def test_extra_spaces_around_the_separator_are_trimmed() -> None:
    text = "# metz: disable-next-line max-params  --  WAIVER: " + LONG + "  "
    expected = Waiver(location=Location(4, 5), rules=frozenset({RuleId.MAX_PARAMS}))
    assert parse_directive(comment(text)) == expected


def test_only_javascript_whitespace_separates_the_description() -> None:
    odd = ["\x1c", "\x1f", "\x85"]
    heads = ["# metz: disable-next-line max-params --" + c + "WAIVER: " + LONG for c in odd]
    tails = ["# metz: disable-next-line max-params -- " + c + "WAIVER: " + LONG for c in odd]
    got = [reason_of(parse_directive(comment(text))) for text in heads + tails]
    assert got == [MALFORMED] * 3 + [MISSING_WAIVER] * 3


def test_javascript_whitespace_such_as_a_no_break_space_separates() -> None:
    text = f"# metz: disable-next-line max-params{chr(0xA0)}--{chr(0x3000)}WAIVER: " + LONG
    expected = Waiver(location=Location(4, 5), rules=frozenset({RuleId.MAX_PARAMS}))
    assert parse_directive(comment(text)) == expected


def test_a_rule_name_is_trimmed_with_javascript_whitespace_only() -> None:
    texts = [
        "# metz: disable-next-line max-params\x1f -- WAIVER: " + LONG,
        "# metz: disable-next-line \x85max-params -- WAIVER: " + LONG,
    ]
    got = [reason_of(parse_directive(comment(text))) for text in texts]
    assert got == [
        (DirectiveReason.UNKNOWN_RULE, "max-params\x1f"),
        (DirectiveReason.UNKNOWN_RULE, "\x85max-params"),
    ]


EXTRA_SPACE_CODES = [0xA0, 0x1680, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000, 0xFEFF]
JAVASCRIPT_SPACE = [
    *"\t\n\v\f\r ",
    *(chr(code) for code in [*EXTRA_SPACE_CODES, *range(0x2000, 0x200B)]),
]


def test_every_javascript_whitespace_character_separates() -> None:
    expected = Waiver(location=Location(4, 5), rules=frozenset({RuleId.MAX_PARAMS}))
    texts = [
        f"# metz: disable-next-line max-params{c}--{c}WAIVER: {LONG}" for c in JAVASCRIPT_SPACE
    ]
    assert [parse_directive(comment(text)) for text in texts] == [expected] * 25


def test_a_zero_width_space_is_not_whitespace() -> None:
    text = f"# metz: disable-next-line max-params{chr(0x200B)}--{chr(0x200B)}WAIVER: {LONG}"
    assert reason_of(parse_directive(comment(text))) == MALFORMED
