import ast
import io
import tokenize
from pathlib import Path

from py_metz.domain.functions import FunctionSite, function_sites
from py_metz.domain.measure import measure_module
from py_metz.domain.params.bags import type_catalog
from py_metz.domain.params.weights import weigh_parameters
from py_metz.domain.syntax import ParsedModule, parse_module

HERE = Path(__file__)
CORPUS = HERE.resolve().parents[1] / "corpus"
FILE_KEY = "(file)"


def tokens_of(source: str) -> tuple[tokenize.TokenInfo, ...]:
    return tuple(tokenize.generate_tokens(io.StringIO(source).readline))


def parse(source: str) -> ParsedModule:
    module = parse_module(source)
    assert isinstance(module, ParsedModule), module
    return module


def expr(text: str) -> ast.expr:
    return ast.parse(text, mode="eval").body


def corpus_source(name: str) -> str:
    return (CORPUS / f"{name}.pyfixture").read_text(encoding="utf-8")


def corpus_module(name: str) -> ParsedModule:
    return parse(corpus_source(name))


def _key(site: FunctionSite) -> str:
    return f"{site.name} {site.location.line}:{site.location.column}"


def measured(name: str) -> dict[str, int]:
    measure = measure_module(corpus_module(name))
    functions = {_key(function.site): function.lines for function in measure.functions}
    return {FILE_KEY: measure.file_lines} | functions


def weights(name: str) -> dict[str, int]:
    module = corpus_module(name)
    catalog = type_catalog(module.tree)
    return {_key(s): weigh_parameters(s, catalog).count for s in function_sites(module)}


def corpus_names() -> tuple[str, ...]:
    names = tuple(sorted(path.stem for path in CORPUS.glob("*.pyfixture")))
    assert names, "no corpus fixtures found"
    return names
