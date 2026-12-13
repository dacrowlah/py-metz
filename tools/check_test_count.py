import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as ET

from tools.files import read_utf8

REPORT = Path(".preflight/pytest.xml")
FLOOR = Path("tools/test-floor.json")
SKIPS = Path("tools/test-skips.json")
MIN_REASON_LENGTH = 20


@dataclass(frozen=True, slots=True)
class SuiteResult:
    tests: int
    failures: int
    errors: int
    skipped: tuple[str, ...]


def _total(root: ET.Element, attribute: str) -> int:
    return sum(int(suite.get(attribute, "0")) for suite in root.iter("testsuite"))


def _skipped_ids(root: ET.Element) -> tuple[str, ...]:
    return tuple(
        f"{case.get('classname')}::{case.get('name')}"
        for case in root.iter("testcase")
        if case.find("skipped") is not None
    )


def _suite_result(root: ET.Element) -> SuiteResult:
    return SuiteResult(
        tests=_total(root, "tests"),
        failures=_total(root, "failures"),
        errors=_total(root, "errors"),
        skipped=_skipped_ids(root),
    )


def read_junit(xml_text: str) -> SuiteResult:
    return _suite_result(ET.fromstring(xml_text))


def _floor_problems(tests: int, floor: int) -> tuple[str, ...]:
    if tests >= floor:
        return ()
    return (f"test count: {tests} tests ran, below the floor of {floor} in {FLOOR}",)


def _failure_problems(result: SuiteResult) -> tuple[str, ...]:
    bad = result.failures + result.errors
    return (f"test count: {bad} failures or errors in the run",) if bad else ()


def _unlisted(skipped: Sequence[str], allowed: Mapping[str, str]) -> tuple[str, ...]:
    return tuple(
        f"test count: {name} is skipped but not listed in {SKIPS}"
        for name in skipped
        if name not in allowed
    )


def _unskipped(skipped: Sequence[str], allowed: Mapping[str, str]) -> tuple[str, ...]:
    return tuple(
        f"test count: {name} is listed in {SKIPS} but was not skipped"
        for name in allowed
        if name not in skipped
    )


def _short_reasons(allowed: Mapping[str, str]) -> tuple[str, ...]:
    return tuple(
        f"test count: the reason for {name} in {SKIPS} needs "
        f"at least {MIN_REASON_LENGTH} letters or digits"
        for name, reason in allowed.items()
        if sum(char.isalnum() for char in reason) < MIN_REASON_LENGTH
    )


def _skip_problems(skipped: Sequence[str], allowed: Mapping[str, str]) -> tuple[str, ...]:
    return (*_unlisted(skipped, allowed), *_unskipped(skipped, allowed))


def count_problems(
    result: SuiteResult, floor: int, allowed_skips: Mapping[str, str]
) -> tuple[str, ...]:
    return (
        *_floor_problems(result.tests, floor),
        *_failure_problems(result),
        *_skip_problems(result.skipped, allowed_skips),
        *_short_reasons(allowed_skips),
    )


def _read_floor(root: Path) -> int:
    return int(json.loads(read_utf8(root / FLOOR))["floor"])


def _read_skips(root: Path) -> dict[str, str]:
    return dict[str, str](json.loads(read_utf8(root / SKIPS)))


def problems_at(root: Path) -> tuple[str, ...]:
    report = root / REPORT
    if not report.is_file():
        return (f"test count: {REPORT} is missing; run pytest first",)
    result = read_junit(read_utf8(report))
    return count_problems(result, _read_floor(root), _read_skips(root))


def raise_floor(root: Path) -> None:
    tests = read_junit(read_utf8(root / REPORT)).tests
    floor = max(tests, _read_floor(root))
    (root / FLOOR).write_bytes((json.dumps({"floor": floor}) + "\n").encode())


def finish(root: Path, argv: Sequence[str], problems: Sequence[str]) -> int:
    if problems:
        return 1
    if "--raise-floor" in argv:
        raise_floor(root)
    return 0


def main(argv: Sequence[str]) -> int:
    root = Path.cwd()
    problems = problems_at(root)
    sys.stdout.write("".join(f"{problem}\n" for problem in problems))
    return finish(root, argv, problems)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
