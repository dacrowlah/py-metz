from tools.preflight import STAGES, main, run_stages, select_stages
from tools.process import ToolRun


class Written:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def __call__(self, text: str) -> None:
        self.lines.append(text)


def passing(_argv: tuple[str, ...]) -> ToolRun:
    return ToolRun(code=0, output="")


def failing(_argv: tuple[str, ...]) -> ToolRun:
    return ToolRun(code=1, output="x")


def test_the_stages_run_in_order() -> None:
    assert tuple(STAGES) == (
        "toolchain",
        "format",
        "lint",
        "metz",
        "types",
        "architecture",
        "duplicates",
        "tests",
    )


def test_the_duplicates_stage_runs_the_duplicate_gate() -> None:
    assert STAGES["duplicates"] == (("python", "-m", "tools.check_duplicates"),)


def test_the_metz_stage_lints_then_checks_directives() -> None:
    assert STAGES["metz"] == (
        ("py-metz", "lint", "src", "tests", "tools"),
        ("py-metz", "directives", "src", "tests", "tools"),
    )


def test_an_unknown_stage_is_a_usage_error() -> None:
    assert main(["--stage", "nope"]) == 2


def test_passing_stages_end_with_the_success_line() -> None:
    write = Written()
    assert run_stages({"lint": (("ruff",),)}, passing, write) == 0
    assert write.lines[-1] == "preflight: all stages passed\n"


def test_a_failing_stage_stops_the_run() -> None:
    write = Written()
    assert run_stages({"lint": (("ruff",),), "types": (("basedpyright",),)}, failing, write) == 1
    assert write.lines == ["x", "preflight: stage lint failed\n"]


def test_no_arguments_select_every_stage() -> None:
    assert select_stages([]) == STAGES


def test_stage_flag_selects_one_stage() -> None:
    assert select_stages(["--stage", "lint"]) == {"lint": (("ruff", "check", "."),)}


def test_an_unknown_stage_selects_nothing() -> None:
    assert select_stages(["--stage", "nope"]) is None


def test_a_wrong_flag_selects_nothing() -> None:
    assert select_stages(["--other", "lint"]) is None


def test_a_stage_flag_without_a_name_selects_nothing() -> None:
    assert select_stages(["--stage"]) is None


def test_extra_arguments_select_nothing() -> None:
    assert select_stages(["--stage", "lint", "x"]) is None
