import ast

from tests.support.architecture import fixture_tree, vendor_findings, vendor_problems

MODULE_PATH = "src/py_metz/domain/pyproject_reader.py"


def test_vendor_words_in_class_and_function_names_are_flagged() -> None:
    assert vendor_problems("m.py", fixture_tree("names_bad")) == (
        "vendor word ruff in m.py",
        "vendor word toml in m.py",
        "vendor word subprocess in m.py",
        "vendor word pyproject in m.py",
    )


def test_a_vendor_word_in_a_module_name_is_flagged() -> None:
    assert vendor_problems(MODULE_PATH, ast.parse("")) == (
        f"vendor word pyproject in {MODULE_PATH}",
    )


def test_a_vendor_word_in_a_package_name_is_flagged() -> None:
    path = "src/py_metz/domain/toml/reader.py"
    assert vendor_problems(path, ast.parse("")) == (f"vendor word toml in {path}",)


def test_a_vendor_word_in_an_application_package_is_flagged() -> None:
    path = "src/py_metz/application/ruff/__init__.py"
    assert vendor_problems(path, ast.parse("")) == (f"vendor word ruff in {path}",)


def test_a_vendor_word_above_the_layer_is_not_flagged() -> None:
    path = "src/ruff/domain/reader.py"
    assert vendor_problems(path, ast.parse("")) == ()


def test_vendor_free_names_pass() -> None:
    assert vendor_problems("m.py", fixture_tree("names_good")) == ()


def test_layers_hold_no_vendor_words() -> None:
    assert vendor_findings() == ()
