import pytest

from py_metz.domain.params.annotations import type_names
from tests.support.corpus import expr

NAME_CASES = [
    ('"A" | Optional[B] | Annotated[C, 1] | list[D]', ("A", "B", "C")),
    ("mod.RenderOptions | typing.Optional[E]", ("mod.RenderOptions", "E")),
    ("Union[A, B]", ("A", "B")),
    ('typing.Union[A, "B"]', ("A", "B")),
    ("Union[A]", ("A",)),
    ("Optional[Annotated[X, 1]]", ("X",)),
    ("Annotated[A | B, 'meta']", ("A", "B")),
    ('"A | B"', ("A", "B")),
    ("(A, mod.B)", ("A", "mod.B")),
    ("Dict[A, B]", ()),
    ("RenderOptions[int]", ("RenderOptions",)),
    ("mod.Opts[int]", ("mod.Opts",)),
    ("None", ()),
    ("1", ()),
    ("A + B", ()),
    ("make().Options", ()),
    ('"not a type ("', ()),
]


@pytest.mark.parametrize(("text", "names"), NAME_CASES)
def test_type_names_resolve_unions_strings_and_wrappers(text: str, names: tuple[str, ...]) -> None:
    assert type_names(expr(text)) == names


def test_a_missing_annotation_has_no_names() -> None:
    assert type_names(None) == ()


def test_a_long_union_does_not_exhaust_the_stack() -> None:
    assert type_names(expr(" | ".join(["A"] * 400))) == ("A",) * 400


def test_a_string_annotation_too_deep_to_parse_has_no_names() -> None:
    assert type_names(expr('"' + "|".join(["A"] * 20000) + '"')) == ()
