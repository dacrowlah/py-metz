import ast
from collections.abc import Mapping
from dataclasses import dataclass

from py_metz.domain.exclusions import is_docstring
from py_metz.domain.limits import BAG_SUFFIX
from py_metz.domain.params.annotations import dotted_name, last_part

DATACLASS = ("dataclass", "dataclasses.dataclass")
TYPED_DICT = ("TypedDict", "typing.TypedDict")
NAMED_TUPLE = ("NamedTuple", "typing.NamedTuple")
TYPE_VAR = ("TypeVar", "typing.TypeVar", "typing_extensions.TypeVar")
NOT_FIELDS = ("ClassVar", "KW_ONLY")
PLAIN = (ast.AnnAssign, ast.Pass, ast.FunctionDef, ast.AsyncFunctionDef)


@dataclass(frozen=True, slots=True)
class Fields:
    count: int


@dataclass(frozen=True, slots=True)
class Uncountable:
    pass


type BagShape = Fields | Uncountable
type Constraints = tuple[ast.expr, ...]


@dataclass(frozen=True, slots=True, kw_only=True)
class TypeCatalog:
    bags: Mapping[str, BagShape]
    typed_dicts: Mapping[str, BagShape]
    type_vars: Mapping[str, Constraints]


def _is(node: ast.expr, names: tuple[str, ...]) -> bool:
    return dotted_name(node) in names


def _called(node: ast.expr) -> ast.expr:
    return node.func if isinstance(node, ast.Call) else node


def _is_dataclass(node: ast.ClassDef) -> bool:
    decorators = (_called(decorator) for decorator in node.decorator_list)
    return not (node.bases or node.keywords) and any(_is(d, DATACLASS) for d in decorators)


def _has_one_base(node: ast.ClassDef, names: tuple[str, ...]) -> bool:
    return len(node.bases) == 1 and _is(node.bases[0], names)


def _is_typed_dict(node: ast.ClassDef) -> bool:
    return _has_one_base(node, TYPED_DICT)


def _is_structural(node: ast.ClassDef) -> bool:
    named_tuple = _has_one_base(node, NAMED_TUPLE) and not node.keywords
    return _is_dataclass(node) or _is_typed_dict(node) or named_tuple


def _is_plain_body(node: ast.ClassDef) -> bool:
    docstring = node.body[0] if is_docstring(node.body[0]) else None
    return all(statement is docstring or isinstance(statement, PLAIN) for statement in node.body)


def _is_field(statement: ast.stmt) -> bool:
    if not (isinstance(statement, ast.AnnAssign) and isinstance(statement.target, ast.Name)):
        return False
    note = statement.annotation
    return last_part(note.value if isinstance(note, ast.Subscript) else note) not in NOT_FIELDS


def _shape(node: ast.ClassDef) -> BagShape:
    if not (_is_structural(node) and _is_plain_body(node)):
        return Uncountable()
    return Fields(max(sum(map(_is_field, node.body)), 1))


def _bounds(call: ast.Call) -> Constraints:
    bound = tuple(keyword.value for keyword in call.keywords if keyword.arg == "bound")
    return bound or tuple(call.args[1:])


def _declared(target: ast.expr, value: ast.expr) -> tuple[str, Constraints] | None:
    if isinstance(target, ast.Name) and isinstance(value, ast.Call) and _is(value.func, TYPE_VAR):
        return target.id, _bounds(value)
    return None


def _type_var(statement: ast.stmt) -> tuple[str, Constraints] | None:
    if not (isinstance(statement, ast.Assign) and len(statement.targets) == 1):
        return None
    return _declared(statement.targets[0], statement.value)


def type_catalog(tree: ast.Module) -> TypeCatalog:
    classes = [statement for statement in tree.body if isinstance(statement, ast.ClassDef)]
    bags = {c.name: _shape(c) for c in classes if BAG_SUFFIX.search(c.name)}
    typed_dicts = {c.name: _shape(c) for c in classes if _is_typed_dict(c)}
    declared = (_type_var(statement) for statement in tree.body)
    return TypeCatalog(bags=bags, typed_dicts=typed_dicts, type_vars=dict(filter(None, declared)))
