from tests.support.architecture import fixture_tree, mock_findings, mock_problems


def test_mock_checker_flags_each_form() -> None:
    assert mock_problems("m.py", fixture_tree("mocks_bad")) == (
        "m.py:1 uses unittest.mock",
        "m.py:2 uses unittest.mock",
        "m.py:5 uses monkeypatch",
        "m.py:9 uses mocker",
        "m.py:13 uses monkeypatch",
    )


def test_mock_checker_passes_plain_tests() -> None:
    assert mock_problems("m.py", fixture_tree("mocks_good")) == ()


def test_tests_use_no_monkeypatch_mocker_or_unittest_mock() -> None:
    assert mock_findings() == ()
