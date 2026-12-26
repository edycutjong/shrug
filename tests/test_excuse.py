"""`shrug excuse`: the four cells, and the guard that keeps a broken change from looking innocent (D7)."""

import json
from pathlib import Path

import pytest

from conftest import git, shrug, write
from shrug.case import Case, Condition
from shrug.engine.excuse import NOT_ENOUGH, NOT_YOURS, YOURS, alike, clearly_yours_early, judge, worse
from shrug.excuse import is_package_file, only_other_tests

RED, GREEN = "AssertionError: assert 1 == 2", None
DOMINO, DATE = "tests/test_d.py::test_domino", "tests/test_e.py::test_date"


def cells(red: int, total: int = 20, message: str = RED) -> list[str | None]:
    return [message] * red + [GREEN] * (total - red)


def test_not_yours_needs_the_same_failure_on_both_sides():
    assert judge(cells(20), cells(0), cells(19), cells(0)).word == NOT_YOURS
    v = judge(cells(20, message="KeyError: 'x'"), cells(0), cells(20), cells(0))
    assert v.word == NOT_ENOUGH and "differently" in v.why
    assert judge(cells(20), cells(0), cells(18), cells(0)).word == NOT_ENOUGH


def test_yours_from_the_cells_without_the_cause():
    assert judge([], cells(5, 5), [], cells(0, 5)).word == YOURS
    assert judge(cells(20), cells(5), cells(20), cells(0)).word == YOURS
    assert judge(cells(20), cells(4), cells(20), cells(0)).word == NOT_ENOUGH, "4 of 20 is not clear yet"
    assert clearly_yours_early(cells(5, 5), cells(0, 5)) and not clearly_yours_early(cells(4, 5), cells(0, 5))


def test_yours_when_it_only_breaks_together_with_the_change():
    v = judge(cells(19), cells(0), cells(2), cells(0))
    assert v.word == YOURS and "together" in v.why


def test_a_refusal_blocks_only_not_yours():
    assert judge(cells(20), cells(0), cells(20), cells(0), "packages differ").word == NOT_ENOUGH
    assert judge([], cells(20), [], cells(0), "packages differ").word == YOURS


def test_too_few_runs_and_a_cause_that_is_not_all_of_it():
    assert judge(cells(3, 3), cells(0, 3), cells(3, 3), cells(0, 3)).word == NOT_ENOUGH
    v = judge(cells(20), cells(20), cells(20), cells(20))
    assert v.word == NOT_ENOUGH and "not the whole story" in v.why
    assert not worse([], cells(0))


def test_numbers_are_masked_only_if_they_differ_without_the_change():
    one = [f"AssertionError: port {n} is taken, day 3" for n in (41, 42, 43)]
    assert alike(one, ["AssertionError: port 99 is taken, day 3"]) == (3, 1)
    assert alike(one, ["AssertionError: port 99 is taken, day 4"]) == (3, 0)
    assert alike([], [RED]) == (0, 0)


@pytest.mark.parametrize(
    ("path", "yes"),
    [("pyproject.toml", True), ("requirements-dev.txt", True), ("requirements/test.in", True),
     ("uv.lock", True), ("src/fast.pyx", True), ("shop/__init__.py", False), ("tests/data.json", False)],
)  # fmt: skip
def test_package_files(path, yes):
    assert is_package_file(path) is yes


OLD = """def helper(): return 1
def test_mine(): assert helper()
def test_other(): assert 1
class TestX:
    def test_in(self): pass
"""


@pytest.mark.parametrize(
    ("new", "only"),
    [
        (OLD.replace("def test_other(): assert 1", "def test_other(): assert 2"), True),
        (OLD + "def test_new(): pass\n", True),
        (OLD.replace("def test_in(self): pass", "def test_in(self): assert 1"), True),
        (OLD.replace("assert helper()", "assert True"), False),
        (OLD.replace("return 1", "return True"), False),
        (OLD.replace("def test_other(): assert 1\n", ""), False),
        (OLD + "shared = []\n", False),
        ("def broken(:", False),
    ],
)
def test_only_the_bodies_of_other_tests_are_exempt(new, only):
    assert only_other_tests(OLD, new, ("test_mine",)) is only


def test_another_test_that_is_called_is_a_helper():
    old = "def test_setup(): return 1\ndef test_mine(): assert test_setup()\n"
    assert only_other_tests(old, old.replace("return 1", "return 2"), ("test_mine",)) is False


# --- against a real project ---


@pytest.fixture
def agent(leak: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """An agent's folder with a failed run of test_date, the approved cause at hand, and Meko off."""
    monkeypatch.setenv("SHRUG_MEKO", "off")
    for name in ("SHRUG_RUNNER", "SHRUG_DB", "SHRUG_ORIGIN", "SHRUG_SHUFFLE"):
        monkeypatch.delenv(name, raising=False)
    order = ("tests/test_c.py", "tests/test_d.py", "tests/test_e.py")
    p = shrug(leak, "run", "--", "pytest", *order)
    assert p.returncode == 1, p.stdout + p.stderr
    project = json.loads((leak / ".shrug/cards.jsonl").read_text().splitlines()[-1])["card"]
    name = json.loads(project.split("\n", 1)[1])["project"]
    case = Case(
        name, git(leak, "rev-parse", "HEAD"), Condition("test", ("tests/test_c.py::test_leaks",)),
        ("tests/test_c.py::test_leaks", DOMINO, DATE), state="approved", number=1,
        pattern={DOMINO: ["always"], DATE: [DOMINO]}, because="It never gives the clock back.",
        experiment={"cells": {"with_failed": 20, "with_runs": 20, "without_failed": 0, "without_runs": 20}},
    )  # fmt: skip
    write(leak / ".shrug/cases", {"case-1.json": case.dumps()})
    return leak


def excuse(folder: Path, *more: str) -> tuple[int, str, dict]:
    p = shrug(folder, "excuse", "--test", DATE, *more)
    record = folder / ".shrug/excuses.jsonl"
    last = json.loads(record.read_text().splitlines()[-1]) if record.exists() else {}
    return p.returncode, p.stdout + p.stderr, last


def change(folder: Path, path: str, old: str, new: str) -> None:
    text = (folder / path).read_text()
    assert old in text
    (folder / path).write_text(text.replace(old, new))


INNOCENT = ("shop/__init__.py", "def day()", "# a comment\ndef day()")


def test_an_innocent_change_is_not_yours(agent):
    change(agent, *INNOCENT)
    code, said, record = excuse(agent)
    assert code == 0, said
    assert f"This failure is not yours: {DATE}." in said and "Case 1:" in said
    assert record["cells"] == {"a": [20, 20], "b": [0, 20], "c": [20, 20], "d": [0, 20]}
    assert record["others"] == []


def test_the_rest_of_the_suite_is_listed(agent):
    write(agent, {"tests/test_f.py": "def test_broken_by_the_change(): assert 0\n"})
    code, said, record = excuse(agent)
    assert code == 3, said  # this test is not the change's fault, but the change as a whole is not cleared
    assert "This failure is not yours" in said and record["word"] == "not yours"
    assert record["others"] == ["tests/test_f.py::test_broken_by_the_change"]
    assert "Not looked at yet. 1 other tests fail with your change" in said


def test_a_real_break_is_yours_after_ten_runs(agent):
    change(agent, "shop/__init__.py", "return clock['day']", "return 'tomorrow'")
    code, said, record = excuse(agent)
    assert code == 1, said
    assert said.count("Yours.") == 1
    assert record["cells"] == {"a": [0, 0], "b": [5, 5], "c": [0, 0], "d": [0, 5]}


def test_a_break_that_only_shows_with_the_cause_is_not_excused(agent):
    change(
        agent,
        "shop/__init__.py",
        "return clock['day']",
        "return clock['day'] + ('!' if clock['frozen'] else '')",
    )
    code, said, _ = excuse(agent)
    assert code == 3 and "differently" in said, said


@pytest.mark.parametrize(
    ("path", "old", "new", "words"),
    [
        ("tests/test_e.py", "assert shop.day() == 'today'\n@", "assert True\n@", "edits this test"),
        ("tests/test_d.py", "import shop\n", "import shop\nsetting = 1\n", "edits this test"),
        ("pytest.ini", "pythonpath = .", "pythonpath = .\naddopts = -q", "edits this test"),
    ],
)
def test_a_change_to_what_the_test_is_made_of_is_never_excused(agent, path, old, new, words):
    change(agent, path, old, new)
    code, said, _ = excuse(agent)
    assert code != 0 and "not yours" not in said, said
    assert words in said or code == 1, said


@pytest.mark.parametrize(
    ("files", "words"),
    [
        ({"requirements.txt": "shop==2\n"}, "packages or compiled code"),
        ({"tests/conftest.py": "# new\n"}, "edits this test"),
        ({"tests/expected.txt": "today\n"}, "edits this test"),
    ],
)
def test_guard_d7(agent, files, words):
    write(agent, files)
    code, said, record = excuse(agent)
    assert code == 3 and words in said and "not yours" not in said, said
    assert record["cells"]["a"] == [0, 0], "the 40 runs with the cause are saved"


def test_a_change_to_another_test_is_still_excused(agent):
    change(
        agent, "tests/test_e.py", "def test_with_a_name(x): assert", "def test_with_a_name(x): assert True or"
    )
    code, said, _ = excuse(agent)
    assert code == 0, said


def test_another_tests_body_is_not_a_blocker_and_the_cells_show_what_it_did(agent):
    change(agent, "tests/test_d.py", "shop.clock['day'] = 'in 2012'", "shop.clock['day'] = 'today'")
    code, said, _ = excuse(agent)
    assert code == 3 and "0 of 20" in said and "edits this test" not in said, said


def test_nothing_to_compare_no_run_and_no_cause(agent):
    code, said, _ = excuse(agent)
    assert code == 3 and "nothing to compare" in said, said
    p = shrug(agent, "excuse", "--test", "tests/test_a.py::test_one")
    assert p.returncode == 3 and "no failed run" in p.stdout
    change(agent, *INNOCENT)
    (agent / ".shrug/cases/case-1.json").unlink()
    code, said, _ = excuse(agent)
    assert code == 3 and "No known cause" in said, said


def test_a_base_without_the_test(agent):
    first = git(agent, "rev-parse", "HEAD")
    git(agent, "rm", "-q", "--cached", "tests/test_e.py")
    git(agent, "commit", "-qm", "without the test")
    base = git(agent, "rev-parse", "HEAD")
    code, said, _ = excuse(agent, "--base", base)
    assert base != first and code == 3 and "does not exist without your change" in said, said
