import unicodedata

from py_metz.application.finding import Finding


def finding_line(finding: Finding) -> str:
    problem = finding.problem
    where = f"{finding.path}:{problem.location.line}:{problem.location.column}"
    return f"{where} {problem.rule} {problem.message}"


def summary_line(count: int, noun: str) -> str:
    return f"{count} {noun}(s)"


BMP_DIGITS = 4
ESCAPED_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})


def _escape(char: str) -> str:
    code = ord(char)
    return f"\\U{code:08x}" if len(f"{code:x}") > BMP_DIGITS else f"\\u{code:04x}"


def _shown(char: str) -> str:
    escaped = unicodedata.category(char) in ESCAPED_CATEGORIES
    return _escape(char) if escaped else char


def printable(text: str) -> str:
    return "".join(map(_shown, text))
