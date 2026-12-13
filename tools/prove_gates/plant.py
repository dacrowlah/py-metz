from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Literal

from tools.preflight import STAGES

type Mode = Literal["create", "append", "replace", "delete"]
type Expect = Literal["fail", "pass"]
type Encoding = Literal["utf-8", "latin-1"]

MODES: tuple[Mode, ...] = ("create", "append", "replace", "delete")
EXPECTS: tuple[Expect, ...] = ("fail", "pass")
ENCODINGS: tuple[Encoding, ...] = ("utf-8", "latin-1")
EVERY_STAGE = "*"
VENV = ".venv"


@dataclass(frozen=True, slots=True)
class Plant:
    name: str
    target: str
    mode: Mode
    content: str
    find: str
    stage: str
    expect: Expect
    message: str
    encoding: Encoding

    def encoded(self, text: str) -> bytes:
        return text.encode(self.encoding)

    def decoded(self, raw: bytes) -> str:
        return raw.decode(self.encoding)


def _text(document: Mapping[str, object], key: str, default: str | None = None) -> str:
    value = document.get(key, default)
    if isinstance(value, str):
        return value
    raise ValueError(f"plant field {key} must be text")


def _choice[T: str](
    document: Mapping[str, object], key: str, options: tuple[T, ...], default: T | None = None
) -> T:
    value = _text(document, key, default)
    for option in options:
        if option == value:
            return option
    raise ValueError(f"plant field {key} must be one of {', '.join(options)}")


def _stage(document: Mapping[str, object]) -> str:
    value = _text(document, "stage")
    if value == EVERY_STAGE or value in STAGES:
        return value
    raise ValueError(f"plant field stage must be {EVERY_STAGE} or a preflight stage")


def _where(document: Mapping[str, object]) -> tuple[str, Mode, str, str]:
    return (
        _text(document, "target"),
        _choice(document, "mode", MODES),
        _text(document, "content", ""),
        _text(document, "find", ""),
    )


def _expectation(document: Mapping[str, object]) -> tuple[str, Expect, str, Encoding]:
    return (
        _stage(document),
        _choice(document, "expect", EXPECTS),
        _text(document, "message", ""),
        _choice(document, "encoding", ENCODINGS, "utf-8"),
    )


def _escapes(target: str) -> bool:
    path = PurePosixPath(target)
    return path.is_absolute() or ".." in path.parts or path.parts[:1] == (VENV,)


def _message_problem(plant: Plant) -> str | None:
    if plant.expect == "fail" and not plant.message:
        return "a failing plant needs a message"
    return None


def _problem(plant: Plant) -> str | None:
    if _escapes(plant.target):
        return "the target must stay inside the copy and outside .venv"
    if plant.mode == "replace" and not plant.find:
        return "a replace plant needs a find text"
    return _message_problem(plant)


def load_plant(name: str, document: Mapping[str, object]) -> Plant:
    plant = Plant(name, *_where(document), *_expectation(document))
    problem = _problem(plant)
    if problem:
        raise ValueError(f"plant {name}: {problem}")
    return plant


def _behaved(plant: Plant, exit_code: int, *, found: bool) -> bool:
    if plant.expect == "fail":
        return exit_code != 0 and found
    return exit_code == 0


def _word(*, found: bool) -> str:
    return "found" if found else "missing"


def plant_outcome(plant: Plant, exit_code: int, output: str) -> str | None:
    found = bool(plant.message) and plant.message in output
    if _behaved(plant, exit_code, found=found):
        return None
    return f"plant {plant.name}: expected {plant.expect}, exit {exit_code}, message {_word(found=found)}"
