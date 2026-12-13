import os

from tests.support.architecture.files import ROOT

PRE_PUSH = (
    "#!/bin/sh\nset -eu\ntools/preflight\nuv run --locked python -m tools.prove_gates --if-needed\n"
)


def test_the_pre_push_hook_runs_preflight_then_the_plants_when_needed() -> None:
    assert (ROOT / ".githooks" / "pre-push").read_text(encoding="utf-8") == PRE_PUSH


def test_the_pre_push_hook_is_executable() -> None:
    assert os.access(ROOT / ".githooks" / "pre-push", os.X_OK)
