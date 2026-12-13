from tests.support.architecture import jscpd_problems, repo_jscpd_problems

PINNED = '{"minTokens": 50}'
STRAY = ("src/.jscpd.json", ".jscpd.json")


def test_a_pinned_config_and_no_strays_pass() -> None:
    assert jscpd_problems((), PINNED) == ()


def test_a_stray_config_anywhere_is_reported() -> None:
    assert jscpd_problems(STRAY, PINNED) == (
        ".jscpd.json is not allowed: jscpd reads only tools/jscpd.json",
        "src/.jscpd.json is not allowed: jscpd reads only tools/jscpd.json",
    )


def test_an_edited_pinned_config_is_reported() -> None:
    edited = '{"minTokens": 50, "ignore": ["**/*.py"]}'
    assert jscpd_problems((), edited) == ("tools/jscpd.json changed",)


def test_the_repository_has_no_stray_jscpd_config() -> None:
    assert repo_jscpd_problems() == ()
