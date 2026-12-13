from py_metz.domain.measure import ModuleMeasure, measure_module
from tests.support.corpus import corpus_module, measured, parse

# Hand count: file lines 5, 6, 7, 9, 12, 13, 14, 16, 17, 18, 19 (the lone ")" on 15 does not count);
# traced lines 6, 7, 9; wrap line 7; decorated lines 17, 18, 19.
DECORATORS = {"(file)": 11, "traced 5:1": 3, "wrap 6:5": 1, "decorated 16:1": 3}
# Hand count: file lines 1-9 and 11-18 (the "}" on 10 does not count); the function lines 7-9 and
# 11-18, the "):" line 16 included.
SIGNATURES = {"(file)": 17, "wrapped_signature 1:1": 11}
# Hand count: file lines 1, 2, 3, 5, 6, 7, 8, 9, 11, 12, 13 (the "]" on 10 does not count);
# gather_scores the same less its header line 1; score line 3; the lambda line 5 at character
# column 32.
NESTING = {"(file)": 11, "gather_scores 1:1": 10, "score 2:5": 1, "(lambda) 5:32": 1}
# Hand count: every line 1-8 counts; describe counts 2-8.
MATCH_CASE = {"(file)": 8, "describe 1:1": 7}
# Hand count: file lines 6, 7, 13, 14, 16, 18, 19, 21, 22, 23, 25, 26 (docstrings 1, 8-11, 17 and
# the import 3 never count, nor the blank string line 24); render 18, 19; banner 22, 23, 25, 26.
CLASSES = {"(file)": 12, "render 16:5": 2, "banner 21:5": 4}
# Hand count: the class and def headers 1, 2 and 15, ten body lines 3-12, eleven body lines 16-26.
SUITE = {"(file)": 24, "test_at_the_limit 2:5": 10, "test_over_the_limit 15:1": 11}
# Hand count: file lines 9, 12, 15, 18, 19, 21, 22 (imports 1, 3-7, 10 and 16 never count, nor the
# blank f-string line 20); describe lines 18, 19, 21, 22.
IMPORTS = {"(file)": 7, "describe 15:1": 4}
# Hand count: the class line 1, the decorators 5, 9 and 13, the def line and one-line body of each
# of the nine definitions, and the lambda line 38; each body is one line.
SPECIAL = {
    "(file)": 23,
    "method 2:5": 1,
    "build 6:5": 1,
    "static 10:5": 1,
    "static_self 14:5": 1,
    "outside 18:1": 1,
    "positional_only 22:1": 1,
    "variadic 26:1": 1,
    "variadic_over 30:1": 1,
    "generic 34:1": 1,
    "(lambda) 38:11": 1,
}
# Hand count: five_lines 1-6 less its header (5 body lines); six_lines 9-15 less its header (6).
FIVE_AND_SIX = {"(file)": 13, "five_lines 1:1": 5, "six_lines 9:1": 6}
EMPTY = ModuleMeasure(file_lines=0, first_code_line=1, functions=())


def test_decorators_and_nested_defs() -> None:
    assert measured("decorators") == DECORATORS


def test_wrapped_signatures_and_closers() -> None:
    assert measured("signatures_and_closers") == SIGNATURES


def test_nesting_lambdas_and_comprehensions() -> None:
    assert measured("nesting_lambdas_comprehensions") == NESTING


def test_match_case() -> None:
    assert measured("match_case") == MATCH_CASE


def test_classes_and_strings() -> None:
    assert measured("classes_and_strings") == CLASSES


def test_suite_containers() -> None:
    assert measured("suite_containers") == SUITE


def test_five_and_six_line_functions() -> None:
    assert measured("five_and_six") == FIVE_AND_SIX


def test_imports_and_fstrings() -> None:
    assert measured("imports_and_fstrings") == IMPORTS


def test_special_parameters() -> None:
    assert measured("special_parameters") == SPECIAL


def test_the_first_code_line_of_a_corpus_file_is_one() -> None:
    assert measure_module(corpus_module("decorators")).first_code_line == 1


def test_the_first_code_line_skips_comments_and_blank_lines() -> None:
    assert measure_module(parse("# only a comment\n\nx = 1\n")).first_code_line == 3


def test_a_body_on_the_header_line_counts() -> None:
    assert measure_module(parse("def f(): ...\n")).functions[0].lines == 1


def test_an_empty_module_measures_nothing() -> None:
    assert measure_module(parse("")) == EMPTY


def test_a_nested_defs_decorators_count_toward_the_enclosing_function() -> None:
    source = (
        "def outer() -> int:\n"
        "    @decorate\n"
        "    @decorate\n"
        "    def inner() -> int:\n"
        "        return 1\n"
        "    return inner()\n"
    )
    measure = measure_module(parse(source))
    assert {f.site.name: f.lines for f in measure.functions} == {"outer": 5, "inner": 1}
