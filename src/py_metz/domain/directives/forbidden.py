import re

GAP = r"[\s\ufeff]*"
TOOLS = "pyright|basedpyright|ruff|pylint|fmt|yapf|mypy|flake8|isort|pragma|jscpd|ty|pyrefly|pytype"
JSCPD = re.compile(rf"jscpd{GAP}:{GAP}ignore", re.IGNORECASE)
PATTERNS: tuple[tuple[re.Pattern[str], str | None], ...] = (
    (re.compile(rf"#{GAP}noqa", re.IGNORECASE), "# noqa"),
    (re.compile(rf"#{GAP}type{GAP}:{GAP}ignore\b", re.IGNORECASE), "# type: ignore"),
    (re.compile(rf"\b({TOOLS}){GAP}:", re.IGNORECASE), None),
    (JSCPD, "# jscpd:"),
    (re.compile(rf"#{GAP}pragma[:\s]?{GAP}no{GAP}(?:cover|branch)", re.IGNORECASE), "# pragma:"),
    (re.compile(r"\bpyre-(?:ignore|fixme)", re.IGNORECASE), "# pyre-ignore"),
    (re.compile(rf"#{GAP}nosec", re.IGNORECASE), "# nosec"),
)


def _named(pattern: re.Pattern[str], label: str | None, text: str) -> str | None:
    found = pattern.search(text)
    if found is None:
        return None
    groups = found.groups()
    return label or f"# {groups[0].lower()}:"


def forbidden_form(text: str) -> str | None:
    named = (_named(pattern, label, text) for pattern, label in PATTERNS)
    return next((form for form in named if form), None)


def forbidden_marker(text: str) -> str | None:
    return _named(JSCPD, "# jscpd:", text)
