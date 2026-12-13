from collections.abc import Sequence
from typing import TypeGuard


def is_table(value: object) -> TypeGuard[dict[str, object]]:
    return isinstance(value, dict)


def is_list(value: object) -> TypeGuard[list[object]]:
    return isinstance(value, list)


def dig(node: object, keys: Sequence[str]) -> object:
    for key in keys:
        node = node.get(key) if is_table(node) else None
    return node
