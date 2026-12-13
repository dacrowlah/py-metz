import ast

from py_metz.domain.syntax import ParsedModule, last_line

DOCUMENTED = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
IMPORTS = (ast.Import, ast.ImportFrom)


def is_docstring(statement: ast.stmt) -> bool:
    value = statement.value if isinstance(statement, ast.Expr) else None
    return isinstance(value, ast.Constant) and isinstance(value.value, str)


def _docstring(node: ast.AST) -> tuple[ast.stmt, ...]:
    leading = node.body[:1] if isinstance(node, DOCUMENTED) else []
    return tuple(statement for statement in leading if is_docstring(statement))


def _never_counted(node: ast.AST) -> tuple[ast.stmt, ...]:
    if isinstance(node, IMPORTS):
        return (node,)
    return _docstring(node)


def excluded_lines(module: ParsedModule) -> frozenset[int]:
    found = (statement for node in ast.walk(module.tree) for statement in _never_counted(node))
    return frozenset(line for node in found for line in range(node.lineno, last_line(node) + 1))
