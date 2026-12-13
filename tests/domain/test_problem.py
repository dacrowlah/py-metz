from py_metz.domain.problem import WAIVABLE_RULES, Location, RuleId

ORDERED = [Location(1, 3), Location(1, 9), Location(2, 1)]


def test_locations_sort_by_line_then_column() -> None:
    assert sorted([Location(2, 1), Location(1, 9), Location(1, 3)]) == ORDERED


def test_waivable_rules_are_the_two_countable_rules() -> None:
    assert frozenset({RuleId.MAX_COUNTED_LINES, RuleId.MAX_PARAMS}) == WAIVABLE_RULES


def test_rule_id_prints_as_its_value() -> None:
    assert str(RuleId.MAX_PARAMS) == "max-params"
