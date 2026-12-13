from tests.support.architecture import demeter_findings, demeter_violations, fixture_tree


def test_demeter_checker_flags_each_violation() -> None:
    assert demeter_violations(fixture_tree("demeter_bad")) == (1, 2, 3, 4, 5, 6)


def test_demeter_checker_passes_allowed_forms() -> None:
    assert demeter_violations(fixture_tree("demeter_good")) == ()


def test_source_tree_obeys_demeter() -> None:
    assert demeter_findings(["src", "tests", "tools"]) == ()
