"""Replays: the right order, the right code, and only the suspect missing (guards D1 and D2)."""

import subprocess
from pathlib import Path

import pytest

from conftest import LEAK, git, make_project, shrug, write
from shrug.case import Case, Condition
from shrug.engine.failure import Failure
from shrug.engine.pile import run_of
from shrug.lab import Lab, again, arm, prove
from shrug.local import Local
from shrug.replay import Arm, CantReplay, Checkout, replay, target_commit, usable

C, D, E = "tests/test_c.py", "tests/test_d.py::test_domino", "tests/test_e.py::test_date"


def test_the_order_is_ours_and_only_the_suspect_is_missing(leak):
    with_it = replay(leak, [C, D, E], Arm(), {})
    without = replay(leak, [C, D, E], Arm(drop=(C,)), {})
    assert with_it.failure == Failure("AssertionError", "assert 'in 2012' == 'today'")
    assert set(with_it.broke) == {D, E}
    assert without.ran and without.failure is None and not without.broke
    late = replay(leak, [E, D, C, "tests/test_a.py::test_one"], Arm(), {})
    assert late.failure is None, "the order of the list decides, not the order of the files"


def test_a_test_that_is_not_there(leak):
    gone = replay(leak, [C, "tests/test_z.py::test_x"], Arm(), {})
    assert not gone.ran
    with pytest.raises(CantReplay, match="failing test is not there"):
        usable(gone, (C,))
    with pytest.raises(CantReplay, match="suspect is not there"):
        usable(replay(leak, ["tests/test_z.py", E], Arm(), {}), ("tests/test_z.py",))
    other = replay(leak, ["tests/test_z.py", "tests/test_a.py::test_nope", C, D], Arm(), {})
    assert other.failure and set(other.missing) == {"tests/test_z.py", "tests/test_a.py::test_nope"}


NAMES = {
    "pytest.ini": "[pytest]\npythonpath = .\n",
    "shop.py": "seen = []\n",
    "tests/test_a.py": """import pytest, shop
def test_a(): shop.seen.append('a')
def test_a_more(): shop.seen.append('a_more')
@pytest.mark.parametrize('x', ['1', 'two words'])
def test_b(x): shop.seen.append('b')
""",
    "tests/test_z.py": "import shop\ndef test_z(): assert not shop.seen, ' '.join(shop.seen)\n",
}


@pytest.mark.parametrize(
    ("drop", "left"),
    [
        ("tests/test_a.py::test_a", "a_more b b"),
        ("tests/test_a.py::test_b", "a a_more"),
        ("tests/test_a.py::test_b[1]", "a a_more b"),
    ],
)
def test_whole_names_are_dropped(tmp_path, drop, left):
    p = make_project(tmp_path / "names", NAMES)
    o = replay(p, ["tests/test_a.py", "tests/test_z.py::test_z"], Arm(drop=(drop,)), {})
    assert (o.failure and o.failure.line == left) or o.failure.line.startswith(left)


def test_a_cause_at_import_time_is_not_proven(tmp_path, monkeypatch):
    """Both sides import the same modules, so what an import does can't be blamed on a test."""
    p = make_project(
        tmp_path / "at-import",
        {
            "pytest.ini": "[pytest]\npythonpath = .\n",
            "shop.py": "day = 'today'\n",
            "tests/test_a.py": "import shop\nshop.day = 'other'\ndef test_a(): pass\n",
            "tests/test_z.py": "import shop\ndef test_z(): assert shop.day == 'today'\n",
        },
    )
    cells, _ = Lab(p, {}).experiment(
        ["tests/test_a.py", "tests/test_z.py::test_z"], Condition("test", ("tests/test_a.py",)), 3
    )
    assert (cells.with_failed, cells.without_failed) == (3, 3) and not cells.confirmed


SRC = {
    "src/shop/__init__.py": "where = 'its own copy'\n",
    "tests/test_a.py": "import shop\ndef test_a(): assert shop.where == 'its own copy', shop.where\n",
}


def test_a_replay_loads_its_own_copy(tmp_path, monkeypatch):
    """Installed from another tree, as with `pip install -e`: the replay must not use that one."""
    p = make_project(tmp_path / "own", SRC)
    write(tmp_path / "installed", {"shop/__init__.py": "where = 'somebody elses'\n"})
    monkeypatch.setenv("PYTHONPATH", str(tmp_path / "installed"))
    o = replay(p, ["tests/test_a.py::test_a"], Arm(), {})
    assert o.ran and o.failure is None and not o.outside


def test_no_verdict_if_code_came_from_elsewhere(tmp_path):
    outside = tmp_path / "installed"
    write(outside, {"shop/__init__.py": "where = 'its own copy'\n"})
    forced = f"import sys\nsys.path.insert(0, {str(outside)!r})\nimport shop\n"
    p = make_project(tmp_path / "forced", {**SRC, "conftest.py": forced})
    o = replay(p, ["tests/test_a.py::test_a"], Arm(), {})
    assert o.outside == ("shop",)
    with pytest.raises(CantReplay, match="outside its own tree"):
        usable(o, ())


def test_the_target_commit_and_a_clean_copy(leak):
    first = git(leak, "rev-parse", "HEAD")
    git(leak, "checkout", "-qb", "work")
    write(leak, {"tests/test_b.py": "def test_innocent(): assert 0\n"})
    git(leak, "commit", "-qam", "y")
    write(leak, {"tests/test_a.py": "not committed"})
    assert target_commit(leak, None) == first, "the target branch, not the branch we are on"
    assert target_commit(leak, "work") == git(leak, "rev-parse", "work")
    with Checkout(leak, first) as tree:
        assert (tree / "tests/test_b.py").read_text() == "def test_innocent(): pass\n"
        assert "import shop" in (tree / "tests/test_a.py").read_text()
    assert not tree.exists() and git(leak, "worktree", "list").count("\n") == 0
    with pytest.raises(CantReplay):
        target_commit(leak, "nowhere")


def a_case(repo: Path) -> Case:
    cond = Condition("test", (C,))
    failure = {"failure": ["AssertionError", "assert 'in #' == 'today'"]}
    return Case("shop-project", git(repo, "rev-parse", "HEAD"), cond, (C, D, E), experiment=failure)


def test_a_renamed_test_withdraws_nothing(leak):
    c = a_case(leak)
    text = (leak / "tests/test_e.py").read_text()
    write(leak, {"tests/test_e.py": text.replace("test_date", "test_the_date")})
    git(leak, "commit", "-qam", "rename")
    with pytest.raises(CantReplay, match="not there"):
        again(leak, c, {})


def test_two_tests_that_do_the_same_damage(leak):
    """The pool may name only one of them. Dropping that one changes nothing, so both become the suspect."""
    write(
        leak,
        {
            "tests/test_c.py": LEAK["tests/test_c.py"].replace(
                "def test_harmless(): pass", "def test_too(): test_leaks()"
            )
        },
    )
    git(leak, "commit", "-qam", "both leak")
    shrug(leak, "run", "--", "pytest", C, "tests/test_a.py", "tests/test_d.py", SHRUG_MEKO="off")
    kept = Local(leak / ".shrug").runs()
    runs, said = [run_of(k.id, k.card) for k in kept], []
    c = prove(leak, kept, runs, Condition("test", (C + "::test_too",)), say=said.append)
    assert c.state == "proven" and c.condition == Condition("test", (C,)), said
    assert c.experiment["widened_from"] == [C + "::test_too"] and c.command[-1] == D


def test_a_fault_on_a_branch_only_is_not_reproduced(leak, monkeypatch):
    """The runs come from a branch that leaks. On the target branch nothing fails: nothing to share."""
    git(leak, "checkout", "-qb", "work")
    fixed = (leak / "tests/test_c.py").read_text().replace("= True", "= False")
    git(leak, "checkout", "-q", "main")
    write(leak, {"tests/test_c.py": fixed})
    git(leak, "commit", "-qam", "main does not leak")
    git(leak, "checkout", "-q", "work")
    shrug(leak, "run", "--", "pytest", "tests/test_c.py", "tests/test_d.py", SHRUG_MEKO="off")
    kept = Local(leak / ".shrug").runs()
    c = prove(leak, kept, [run_of(k.id, k.card) for k in kept], Condition("test", (C,)))
    assert c.state == "not proven" and "not reproduced on commit" in c.experiment["why"]
    assert c.experiment["runs"] >= 40, "the runs count against the limit"


def test_switching_other_conditions():
    with pytest.raises(CantReplay, match="can't switch workers"):
        arm(Condition("workers", (), "2"), True, 0)
    assert arm(Condition("tz", (), "+0700"), True, 0).env == {"TZ": "<+0700>-07:00"}
    assert arm(Condition("tz", (), "-0330"), True, 0).env == {"TZ": "<-0330>+03:30"}
    assert arm(Condition("tz", (), "+0000"), False, 0).env == {"TZ": "<+0700>-07:00"}
    seeds = {arm(Condition("hash_seed", (), "7"), False, i).env["PYTHONHASHSEED"] for i in range(20)}
    assert len(seeds) == 20 and "7" not in seeds
    assert arm(Condition("tz", (), "Asia/Jakarta"), False, 0).env == {"TZ": "UTC"}
    with pytest.raises(CantReplay, match="can't switch load"):
        arm(Condition("load", (), "high"), True, 0)


def test_a_runner_goes_in_front(leak, monkeypatch, tmp_path):
    script = tmp_path / "runner.sh"
    script.write_text(f'#!/bin/sh\necho "$PWD" >> {tmp_path}/seen\nexec "$@"\n')
    script.chmod(0o755)
    monkeypatch.setenv("SHRUG_RUNNER", str(script))
    monkeypatch.setenv("SHRUG_PYTHON", subprocess.sys.executable)
    assert replay(leak, [C, D], Arm(), {}).failure
    assert (tmp_path / "seen").read_text().strip().endswith("shop-project")
