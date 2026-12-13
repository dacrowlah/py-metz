import json
import sys
import tokenize
from collections.abc import Callable, Iterator, Mapping, Sequence
from io import StringIO
from pathlib import Path

from tools.files import read_utf8
from tools.jscpd_report import Clone, clones, sources
from tools.process import ToolRun, run_tool

FAIL_TOKENS = 100
REVIEW_TOKENS = 50
ROOTS = ("src", "tests", "tools")
REPORT_DIR = ".preflight/jscpd"
REPORT = Path(REPORT_DIR) / "jscpd-report.json"
CONFIG = "tools/jscpd.json"
HERE = Path()
IGNORE_MARKER = f"{'jscpd'}:ignore"
MARKED = frozenset({tokenize.COMMENT, tokenize.STRING, tokenize.FSTRING_MIDDLE})
JSCPD = (
    "npx",
    "--yes",
    "jscpd@5.4.3",
    "--min-tokens",
    str(REVIEW_TOKENS),
    "--format",
    "python",
    "--reporters",
    "json",
    "--output",
    REPORT_DIR,
    "--absolute",
    "--config",
    CONFIG,
    "--ignore",
    "**/*.pyfixture",
    *ROOTS,
)

type Run = Callable[[tuple[str, ...]], ToolRun]
type Findings = tuple[tuple[str, ...], tuple[str, ...]]

MALFORMED = "duplicates: malformed jscpd report"
NO_FILES = "duplicates: jscpd read no files"


def _describe(clone: Clone) -> str:
    return f"clone of {clone.tokens} tokens: {clone.first} and {clone.second}"


def _failing(found: Sequence[Clone]) -> tuple[str, ...]:
    return tuple(_describe(c) for c in found if c.tokens >= FAIL_TOKENS)


def _listed(found: Sequence[Clone]) -> tuple[str, ...]:
    middle = (c for c in found if REVIEW_TOKENS <= c.tokens < FAIL_TOKENS)
    return tuple(f"review: {_describe(c)}" for c in middle)


def _split(count: int, found: Sequence[Clone]) -> Findings:
    if count == 0:
        return ((NO_FILES,), ())
    return _failing(found), _listed(found)


def clone_problems(report: object, base: str) -> Findings:
    count, found = sources(report), clones(report, base)
    if count is None or found is None:
        return ((MALFORMED,), ())
    return _split(count, found)


def _comment_lines(text: str) -> Iterator[int]:
    tokens = tokenize.generate_tokens(StringIO(text).readline)
    return (t.start[0] for t in tokens if t.type in MARKED and IGNORE_MARKER in t.string)


def ignore_comment_problems(sources: Mapping[str, str]) -> tuple[str, ...]:
    return tuple(
        f"{path}:{line} jscpd ignore comments are not allowed"
        for path, text in sources.items()
        for line in _comment_lines(text)
    )


def _python_files(root: Path, name: str) -> list[Path]:
    base = root / name
    return sorted(base.rglob("*.py"))


def _key(file: Path, root: Path) -> str:
    inside = file.relative_to(root)
    return inside.as_posix()


def source_texts(root: Path) -> dict[str, str]:
    files = (file for name in ROOTS for file in _python_files(root, name))
    return {_key(file, root): read_utf8(file) for file in files}


def scan(run: Run, root: Path) -> ToolRun:
    (root / REPORT).unlink(missing_ok=True)
    return run(JSCPD)


def read_findings(root: Path) -> Findings:
    report = json.loads(read_utf8(root / REPORT))
    failing, review = clone_problems(report, f"{root.resolve()}/")
    return (*failing, *ignore_comment_problems(source_texts(root))), review


def _write(lines: Sequence[str]) -> None:
    sys.stdout.write("".join(f"{line}\n" for line in lines))


def finish(problems: Sequence[str], review: Sequence[str]) -> int:
    _write((*review, *problems))
    return 1 if problems else 0


def _fail(output: str) -> int:
    sys.stdout.write(output)
    return 1


def run_here(argv: tuple[str, ...]) -> ToolRun:
    return run_tool(argv)


def main(run: Run = run_here, root: Path = HERE) -> int:
    done = scan(run, root)
    if done.code != 0:
        return _fail(done.output)
    return finish(*read_findings(root))


if __name__ == "__main__":
    sys.exit(main())
