from collections.abc import Sequence


class PyMetzError(Exception):
    pass


class MissingPathError(PyMetzError):
    def __init__(self, path: str) -> None:
        super().__init__(f"no such file or directory: {path}")


class NotPythonFileError(PyMetzError):
    def __init__(self, path: str) -> None:
        super().__init__(f"not a Python file: {path}")


class NoPythonFilesError(PyMetzError):
    def __init__(self, roots: Sequence[str]) -> None:
        super().__init__(f"no Python files under: {' '.join(roots)}")


class FormatterUnavailableError(PyMetzError):
    def __init__(self, detail: str) -> None:
        super().__init__(f"cannot run the formatter: {detail}")


class ConfigError(PyMetzError):
    def __init__(self, detail: str) -> None:
        super().__init__(f"invalid [tool.py-metz] in pyproject.toml: {detail}")


class UnreadablePathError(PyMetzError):
    def __init__(self, path: str, detail: str) -> None:
        super().__init__(f"cannot read {path}: {detail}")
