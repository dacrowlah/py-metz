import pytest
from tools.prove_gates.plant import Plant, load_plant, plant_outcome

FAIL_PLANT = {
    "target": "src/x.py",
    "mode": "create",
    "content": "x=1\n",
    "find": "",
    "stage": "format",
    "expect": "fail",
    "message": "--> src/x.py:1:2",
}
PASS_PLANT = {
    "target": "src/x.py",
    "mode": "create",
    "content": "x = 1\n",
    "stage": "*",
    "expect": "pass",
}
LOADED = Plant(
    "p", "src/x.py", "create", "x=1\n", "", "format", "fail", "--> src/x.py:1:2", "latin-1"
)


def test_every_field_is_read() -> None:
    assert load_plant("p", {**FAIL_PLANT, "encoding": "latin-1"}) == LOADED


def test_encoding_defaults_to_utf_8() -> None:
    assert load_plant("p", FAIL_PLANT).encoding == "utf-8"


def test_a_pass_plant_needs_no_message_and_the_star_stage_is_allowed() -> None:
    assert load_plant("p", PASS_PLANT).stage == "*"


@pytest.mark.parametrize("field", ["target", "mode", "stage", "expect"])
def test_a_missing_required_field_is_rejected(field: str) -> None:
    document = {key: value for key, value in FAIL_PLANT.items() if key != field}
    with pytest.raises(ValueError, match=f"plant field {field}"):
        load_plant("p", document)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("target", 3),
        ("content", None),
        ("message", None),
        ("mode", "rename"),
        ("stage", "preflight"),
        ("expect", "maybe"),
        ("encoding", "ascii"),
    ],
)
def test_a_mistyped_or_unknown_field_is_rejected(field: str, value: object) -> None:
    with pytest.raises(ValueError, match=f"plant field {field}"):
        load_plant("p", {**FAIL_PLANT, field: value})


def test_a_fail_plant_without_a_message_is_rejected() -> None:
    with pytest.raises(ValueError, match="plant p: a failing plant needs a message"):
        load_plant("p", {**FAIL_PLANT, "message": ""})


def test_a_failing_plant_with_its_message_is_as_expected() -> None:
    output = "unformatted: File would be reformatted\n --> src/x.py:1:2"
    assert plant_outcome(load_plant("p", FAIL_PLANT), 1, output) is None


def test_a_failing_plant_that_fails_for_another_reason_is_a_problem() -> None:
    assert (
        plant_outcome(load_plant("p", FAIL_PLANT), 1, "something else")
        == "plant p: expected fail, exit 1, message missing"
    )


def test_a_failing_plant_that_passes_is_a_problem() -> None:
    assert (
        plant_outcome(load_plant("p", FAIL_PLANT), 0, "--> src/x.py:1:2")
        == "plant p: expected fail, exit 0, message found"
    )


def test_a_failing_plant_that_passes_without_its_message_is_a_problem() -> None:
    assert (
        plant_outcome(load_plant("p", FAIL_PLANT), 0, "")
        == "plant p: expected fail, exit 0, message missing"
    )


def test_a_pass_plant_that_passes_is_as_expected() -> None:
    assert plant_outcome(load_plant("p", PASS_PLANT), 0, "") is None


def test_a_pass_plant_that_fails_is_a_problem() -> None:
    assert (
        plant_outcome(load_plant("p", PASS_PLANT), 1, "boom")
        == "plant p: expected pass, exit 1, message missing"
    )


@pytest.mark.parametrize("target", ["/etc/x", "../x", "a/../../x", ".venv/lib/x.py"])
def test_a_target_outside_the_copy_or_inside_the_virtual_environment_is_rejected(
    target: str,
) -> None:
    with pytest.raises(ValueError, match="the target must stay inside the copy"):
        load_plant("p", {**FAIL_PLANT, "target": target})


def test_a_replace_plant_without_a_find_text_is_rejected() -> None:
    with pytest.raises(ValueError, match="plant p: a replace plant needs a find text"):
        load_plant("p", {**FAIL_PLANT, "mode": "replace", "find": ""})
