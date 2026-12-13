from pathlib import Path

from tools.check_toolchain import lock_problems, read_pin, toolchain_problems


def test_read_pin_returns_the_file_text(tmp_path: Path) -> None:
    pin = tmp_path / ".python-version"
    pin.write_text("3.13\n", encoding="utf-8")
    assert read_pin(pin) == "3.13\n"


def test_a_matching_toolchain_has_no_problems() -> None:
    assert toolchain_problems((3, 13), "3.13\n") == ()


def test_a_wrong_running_version_is_a_problem() -> None:
    assert toolchain_problems((3, 15), "3.13\n") == (
        "toolchain: running CPython 3.15, expected 3.13",
    )


def test_a_wrong_pin_is_a_problem() -> None:
    assert toolchain_problems((3, 13), "3.12\n") == (
        "toolchain: .python-version pins 3.12, expected 3.13",
    )


def test_a_current_lock_has_no_problems() -> None:
    assert lock_problems(0) == ()


def test_a_stale_lock_is_a_problem() -> None:
    assert lock_problems(1) == ("toolchain: uv.lock is out of date; run uv lock",)
