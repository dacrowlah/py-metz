from tests.support.architecture import (
    fixture_tree,
    import_problems,
    layer_import_findings,
    module_imports,
)

GOOD_MODULES = frozenset(
    {
        "__future__",
        "collections.abc",
        "typing",
        "py_metz.domain.problem",
        "dataclasses",
        "functools",
    }
)
BAD_MODULES = frozenset(
    {
        "astroid",
        "subprocess",
        ".",
        ".problem",
        "py_metz.domainx",
        "py_metz.infrastructure.ruff",
        "json",
    }
)
BAD_MESSAGES = (
    "p.py: domain imports .",
    "p.py: domain imports .problem",
    "p.py: domain imports astroid",
    "p.py: domain imports json",
    "p.py: domain imports py_metz.domainx",
    "p.py: domain imports py_metz.infrastructure.ruff",
    "p.py: domain imports subprocess",
)


def test_module_imports_read_every_import_form() -> None:
    assert module_imports(fixture_tree("imports_good")) == GOOD_MODULES


def test_module_imports_keep_relative_dots_as_written() -> None:
    assert module_imports(fixture_tree("imports_bad")) == BAD_MODULES


def test_allowed_imports_pass_for_domain() -> None:
    assert import_problems("p.py", "domain", fixture_tree("imports_good")) == ()


def test_each_unlisted_import_is_reported() -> None:
    assert import_problems("p.py", "domain", fixture_tree("imports_bad")) == BAD_MESSAGES


def test_application_may_import_pathlib_and_itself() -> None:
    assert import_problems("p.py", "application", fixture_tree("imports_application")) == ()


def test_domain_may_not_import_pathlib_or_application() -> None:
    assert import_problems("p.py", "domain", fixture_tree("imports_application")) == (
        "p.py: domain imports pathlib",
        "p.py: domain imports py_metz.application.lint",
    )


def test_domain_modules_import_only_allowed_modules() -> None:
    assert layer_import_findings("domain") == ()


def test_application_modules_import_only_allowed_modules() -> None:
    assert layer_import_findings("application") == ()
