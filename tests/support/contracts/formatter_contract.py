from collections.abc import Callable

from py_metz.application.ports.formatter import Formatted, Formatter, Unformattable


def returns_formatted_source_unchanged(make: Callable[[], Formatter]) -> None:
    formatter = make()
    assert formatter.format("m.py", "x = 1\n") == Formatted("x = 1\n")


def reports_a_syntax_error_as_unformattable(make: Callable[[], Formatter]) -> None:
    formatter = make()
    assert isinstance(formatter.format("m.py", "def (:\n"), Unformattable)
