import ast
from collections.abc import Mapping

import pytest

from py_metz.domain.params.bags import Fields, Uncountable, type_catalog
from tests.support.corpus import corpus_module, parse

HEAD = "import dataclasses\nimport typing\nfrom dataclasses import KW_ONLY, dataclass\n\n"
DOCUMENTED = (
    "@dataclass()\nclass CalledOpts:\n"
    '    """Documented."""\n    a: int\n    _: KW_ONLY\n    b: int\n    c: typing.ClassVar[int] = 1\n'
    "    def total(self) -> int: ...\n    async def later(self) -> None: pass\n"
)
SHAPE_CASES = [
    ("@dataclasses.dataclass(frozen=True)\nclass QualifiedOpts:\n    a: int\n    b: int\n", 2),
    (DOCUMENTED, 2),
    (
        "@dataclass\nclass KwOpts:\n    _: dataclasses.KW_ONLY\n    a: int\n    b: ClassVar[int]\n",
        1,
    ),
    (
        "@dataclass\nclass TypedOpts:\n    a: int\n    c: t.ClassVar[int]\n",
        1,
    ),
    ("@dataclass\nclass EmptyArgs:\n    pass\n", 1),
    ("@dataclass\nclass WrappedOpts:\n    a: int\n    self.b: int\n", 1),
    ("class QualifiedParams(typing.TypedDict, total=False):\n    x: int\n", 1),
    ("class QualifiedArgs(typing.NamedTuple):\n    x: int\n    y: int\n", 2),
]
BAD_CASES = [
    "class AttributeOpts:\n    a: int\n",
    "@dataclass\nclass NestedOpts:\n    class Inner: pass\n    a: int\n",
    "@dataclass\nclass AssignedOpts:\n    a = 1\n",
    '@dataclass\nclass LateDocOpts:\n    a: int\n    "not a docstring"\n',
    "class MixedParams(typing.TypedDict, Base):\n    a: int\n",
    "class KeywordArgs(typing.NamedTuple, metaclass=Meta):\n    a: int\n",
    "@dataclass\nclass SlotOpts(metaclass=Meta):\n    a: int\n",
]
VAR_SOURCE = (
    "T = TypeVar('T', bound='RenderOptions')\nU = typing.TypeVar('U', int, str)\n"
    "V = Other('V')\nW = X = TypeVar('W')\n"
)


def unparsed(bounds: Mapping[str, tuple[ast.expr, ...]]) -> dict[str, tuple[str, ...]]:
    return {name: tuple(ast.unparse(node) for node in nodes) for name, nodes in bounds.items()}


@pytest.mark.parametrize(("source", "count"), SHAPE_CASES)
def test_a_declaration_counts_its_annotated_fields(source: str, count: int) -> None:
    bags = type_catalog(parse(HEAD + source).tree).bags
    assert list(bags.values()) == [Fields(count)]


@pytest.mark.parametrize("source", BAD_CASES)
def test_any_other_bag_is_uncountable(source: str) -> None:
    bags = type_catalog(parse(HEAD + source).tree).bags
    assert list(bags.values()) == [Uncountable()]


def test_only_module_level_classes_are_cataloged() -> None:
    source = "class Outer:\n    class HiddenOpts(TypedDict):\n        a: int\n"
    assert type_catalog(parse(source).tree).bags == {}


def test_a_typed_dict_without_the_suffix_is_cataloged_only_as_a_typed_dict() -> None:
    catalog = type_catalog(parse("class Upload(TypedDict):\n    a: int\n").tree)
    assert (catalog.bags, catalog.typed_dicts) == ({}, {"Upload": Fields(1)})


def test_type_vars_keep_their_bound_or_constraints() -> None:
    catalog = type_catalog(parse(VAR_SOURCE).tree)
    assert unparsed(catalog.type_vars) == {"T": ("'RenderOptions'",), "U": ("int", "str")}


def test_bag_catalog_shapes() -> None:
    catalog = type_catalog(corpus_module("bags").tree)
    assert (catalog.bags, catalog.typed_dicts) == (
        {
            "RenderOptions": Fields(3),
            "UploadParams": Fields(2),
            "PointArgs": Fields(2),
            "DerivedOpts": Uncountable(),
        },
        {"UploadParams": Fields(2)},
    )


def test_edge_catalog_shapes() -> None:
    catalog = type_catalog(corpus_module("param_edges").tree)
    assert (catalog.bags, catalog.typed_dicts, unparsed(catalog.type_vars)) == (
        {"RenderOptions": Fields(3), "GuardedOpts": Uncountable()},
        {"RenderOptions": Fields(3), "UploadFields": Fields(2)},
        {"BoundOptions": ("RenderOptions",), "Free": ()},
    )
