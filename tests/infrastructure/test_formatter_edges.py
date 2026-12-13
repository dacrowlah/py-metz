from pathlib import Path

import pytest

from py_metz.application.errors import FormatterUnavailableError
from py_metz.infrastructure.ruff.formatter import RuffFormatter, decode_lossy


def test_bytes_that_are_not_utf_8_decode_to_replacement_characters() -> None:
    assert decode_lossy(b"a\xffb") == "a\ufffdb"


def test_a_missing_binary_reports_the_operating_system_error(tmp_path: Path) -> None:
    formatter = RuffFormatter(tmp_path, tmp_path / "no-ruff")
    with pytest.raises(FormatterUnavailableError) as raised:
        formatter.format("m.py", "x = 1\n")
    assert str(raised.value) == (
        f"cannot run the formatter: [Errno 2] No such file or directory: '{tmp_path / 'no-ruff'}'"
    )
