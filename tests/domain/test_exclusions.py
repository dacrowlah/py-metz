from py_metz.domain.exclusions import excluded_lines
from tests.support.corpus import corpus_module, parse

# Lines 1 (module docstring), 2-5 (imports), 8-9 (class docstring), 12 (method docstring) and
# 13 (nested import) never count; the class, def and other statements do.
DOCUMENTED = (
    '"""Doc."""\n'
    "import os\n"
    "from a import (\n"
    "    b,\n"
    ")\n"
    "\n"
    "class C:\n"
    '    """Class\n'
    '    doc."""\n'
    "\n"
    "    def f(self):\n"
    '        """F."""\n'
    "        import json\n"
    "        return json\n"
)
DOCUMENTED_LINES = frozenset({1, 2, 3, 4, 5, 8, 9, 12, 13})
NOT_DOCSTRINGS = 'def f():\n    x = 1\n    "later"\n\nasync def g():\n    f"x"\n    b"y"\n'
ASYNC_DOCSTRING = 'async def g():\n    "doc"\n    return 1\n'


def test_docstrings_and_imports_never_count() -> None:
    assert excluded_lines(parse(DOCUMENTED)) == DOCUMENTED_LINES


def test_only_a_leading_plain_string_is_a_docstring() -> None:
    assert excluded_lines(parse(NOT_DOCSTRINGS)) == frozenset()


def test_an_async_function_docstring_never_counts() -> None:
    assert excluded_lines(parse(ASYNC_DOCSTRING)) == frozenset({2})


def test_an_empty_module_excludes_nothing() -> None:
    assert excluded_lines(parse("")) == frozenset()


def test_headers_and_decorators_are_never_excluded() -> None:
    assert excluded_lines(corpus_module("decorators")) == frozenset({1, 2})
