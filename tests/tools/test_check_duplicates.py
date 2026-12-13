from collections.abc import Mapping

from tools.check_duplicates import clone_problems, ignore_comment_problems

MARKER = f"{'jscpd'}:ignore"
REPORT = {
    "statistics": {"total": {"sources": 4}},
    "duplicates": [
        {
            "tokens": 120,
            "firstFile": {"name": "src/a.py", "start": 1},
            "secondFile": {"name": "src/b.py", "start": 9},
        },
        {
            "tokens": 60,
            "firstFile": {"name": "tests/a.py", "start": 3},
            "secondFile": {"name": "tests/b.py", "start": 3},
        },
    ],
}
EDGE_REPORT = {
    "statistics": {"total": {"sources": 4}},
    "duplicates": [
        {
            "tokens": 100,
            "firstFile": {"name": "a.py", "start": 1},
            "secondFile": {"name": "b.py", "start": 2},
        },
        {
            "tokens": 99,
            "firstFile": {"name": "c.py", "start": 3},
            "secondFile": {"name": "d.py", "start": 4},
        },
        {
            "tokens": 50,
            "firstFile": {"name": "e.py", "start": 5},
            "secondFile": {"name": "f.py", "start": 6},
        },
        {
            "tokens": 49,
            "firstFile": {"name": "g.py", "start": 7},
            "secondFile": {"name": "h.py", "start": 8},
        },
    ],
}
FILE_A = {"name": "a.py", "start": 1}
FILE_B = {"name": "b.py", "start": 2}
EMPTY_SCAN: Mapping[str, object] = {"statistics": {"total": {"sources": 0}}, "duplicates": []}


def test_clones_of_100_tokens_fail_and_50_to_99_are_listed() -> None:
    assert clone_problems(REPORT, "") == (
        ("clone of 120 tokens: src/a.py:1 and src/b.py:9",),
        ("review: clone of 60 tokens: tests/a.py:3 and tests/b.py:3",),
    )


def test_the_thresholds_are_100_fails_and_50_is_listed() -> None:
    assert clone_problems(EDGE_REPORT, "") == (
        ("clone of 100 tokens: a.py:1 and b.py:2",),
        (
            "review: clone of 99 tokens: c.py:3 and d.py:4",
            "review: clone of 50 tokens: e.py:5 and f.py:6",
        ),
    )


def test_an_empty_scan_fails() -> None:
    assert clone_problems(EMPTY_SCAN, "") == (("duplicates: jscpd read no files",), ())


def test_a_report_without_clones_is_clean() -> None:
    clean: Mapping[str, object] = {"statistics": {"total": {"sources": 2}}, "duplicates": []}
    assert clone_problems(clean, "") == ((), ())


def test_jscpd_ignore_comments_fail() -> None:
    assert ignore_comment_problems({"src/a.py": f"x = 1\n# {MARKER}-start\n"}) == (
        "src/a.py:2 jscpd ignore comments are not allowed",
    )


def test_a_trailing_jscpd_ignore_comment_fails() -> None:
    assert ignore_comment_problems({"a.py": f"x = 1  # {MARKER}-end\n"}) == (
        "a.py:1 jscpd ignore comments are not allowed",
    )


def test_a_jscpd_ignore_marker_inside_a_string_fails() -> None:
    sources = {"src/a.py": f'x = 1\ny = "{MARKER}-start"\nz = f"{{x}}{MARKER}-end"\n'}
    assert ignore_comment_problems(sources) == (
        "src/a.py:2 jscpd ignore comments are not allowed",
        "src/a.py:3 jscpd ignore comments are not allowed",
    )


def test_other_comments_pass() -> None:
    assert ignore_comment_problems({"a.py": "x = 1  # keep\n"}) == ()


def test_a_report_that_is_not_an_object_is_malformed() -> None:
    assert clone_problems(["duplicates"], "") == (("duplicates: malformed jscpd report",), ())


def test_a_report_without_statistics_is_malformed() -> None:
    assert clone_problems({"duplicates": []}, "") == (("duplicates: malformed jscpd report",), ())


def test_a_sources_count_that_is_text_is_malformed() -> None:
    report: Mapping[str, object] = {"statistics": {"total": {"sources": "4"}}, "duplicates": []}
    assert clone_problems(report, "") == (("duplicates: malformed jscpd report",), ())


def test_duplicates_that_are_not_a_list_are_malformed() -> None:
    report = {"statistics": {"total": {"sources": 4}}, "duplicates": "none"}
    assert clone_problems(report, "") == (("duplicates: malformed jscpd report",), ())


def test_a_clone_with_text_tokens_is_malformed() -> None:
    clone = {"tokens": "120", "firstFile": FILE_A, "secondFile": FILE_B}
    report = {"statistics": {"total": {"sources": 4}}, "duplicates": [clone]}
    assert clone_problems(report, "") == (("duplicates: malformed jscpd report",), ())


def test_a_clone_without_a_second_file_is_malformed() -> None:
    clone = {"tokens": 120, "firstFile": FILE_A}
    report = {"statistics": {"total": {"sources": 4}}, "duplicates": [clone]}
    assert clone_problems(report, "") == (("duplicates: malformed jscpd report",), ())


def test_a_file_whose_name_is_not_text_is_malformed() -> None:
    bad = {"name": 7, "start": 1}
    clone = {"tokens": 120, "firstFile": bad, "secondFile": FILE_B}
    report = {"statistics": {"total": {"sources": 4}}, "duplicates": [clone]}
    assert clone_problems(report, "") == (("duplicates: malformed jscpd report",), ())


def test_a_clone_that_is_not_an_object_is_malformed() -> None:
    report = {"statistics": {"total": {"sources": 4}}, "duplicates": ["x"]}
    assert clone_problems(report, "") == (("duplicates: malformed jscpd report",), ())
