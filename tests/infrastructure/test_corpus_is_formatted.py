from pathlib import Path

import pytest

from py_metz.application.ports.formatter import Formatted
from py_metz.infrastructure.ruff.formatter import RuffFormatter
from tests.infrastructure.ruff_binary import ruff_binary
from tests.support.corpus import corpus_names, corpus_source

HERE = Path(__file__)
REPO_ROOT = HERE.resolve().parents[2]
LINT_FIXTURES = (
    "decorators",
    "signatures_and_closers",
    "nesting_lambdas_comprehensions",
    "match_case",
    "classes_and_strings",
    "suite_containers",
    "imports_and_fstrings",
    "special_parameters",
    "five_and_six",
    "bags",
    "param_edges",
    "waivers",
)
FORMAT_EXEMPT = ("directives",)  # holds formatter-skip pragmas on purpose


@pytest.mark.parametrize("name", LINT_FIXTURES)
def test_corpus_fixture_is_ruff_format_output(name: str) -> None:
    formatter = RuffFormatter(REPO_ROOT, ruff_binary())
    assert formatter.format(f"tests/corpus/{name}.py", corpus_source(name)) == Formatted(
        corpus_source(name)
    )


def test_every_corpus_fixture_is_registered_or_exempt() -> None:
    assert corpus_names() == tuple(sorted(LINT_FIXTURES + FORMAT_EXEMPT))
