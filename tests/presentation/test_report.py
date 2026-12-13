from py_metz.application.finding import Finding
from py_metz.domain.problem import Location, Problem, RuleId
from py_metz.presentation.report import finding_line, printable, summary_line

NON_ASCII = "caf\u00e9 e\u0301 \u4e2d \U0001f600.py"
MESSAGE = "f has 6 counted lines (max 5). Extract smaller, well-named functions."


def _finding(path: str) -> Finding:
    problem = Problem(rule=RuleId.MAX_COUNTED_LINES, location=Location(3, 7), message=MESSAGE)
    return Finding(path=path, problem=problem)


def test_a_finding_line_is_path_line_column_rule_message() -> None:
    assert finding_line(_finding("src/a.py")) == f"src/a.py:3:7 max-counted-lines {MESSAGE}"


def test_a_summary_line_counts_with_a_noun() -> None:
    assert (summary_line(1, "problem"), summary_line(12, "forbidden directive")) == (
        "1 problem(s)",
        "12 forbidden directive(s)",
    )


def test_a_lone_surrogate_prints_as_an_escape() -> None:
    assert printable("a\udcffb.py:1:1") == "a\\udcffb.py:1:1"


def test_text_with_no_escaped_category_prints_unchanged() -> None:
    assert printable(NON_ASCII) == NON_ASCII


def test_control_characters_print_as_escapes() -> None:
    assert (
        printable("x\n1 problem(s)\x1b[2J\x7f\x9b.py")
        == "x\\u000a1 problem(s)\\u001b[2J\\u007f\\u009b.py"
    )


def test_a_no_break_space_prints_unchanged() -> None:
    assert printable(" ~\u00a0") == " ~\u00a0"


def test_each_end_of_the_escaped_ranges_prints_as_an_escape() -> None:
    assert printable("\x00\x1f\x9f\u2028\u2029") == "\\u0000\\u001f\\u009f\\u2028\\u2029"


def test_bidi_and_invisible_format_characters_print_as_escapes() -> None:
    assert printable("a\u202eb\u2066c\u200bd\ufeffe\u00adf") == (
        "a\\u202eb\\u2066c\\u200bd\\ufeffe\\u00adf"
    )


def test_characters_above_the_basic_plane_print_with_eight_digits() -> None:
    assert printable("a\U000e0041b") == "a\\U000e0041b"


def test_the_last_basic_plane_format_character_prints_with_four_digits() -> None:
    assert printable("\ufeff") == "\\ufeff"
