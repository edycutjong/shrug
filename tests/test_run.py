"""`shrug run` against real pytest runs in a throwaway project."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from shrug.card import Card, unseal

SUITE = {
    "tests/test_a.py": """
import time, pytest
def test_ok(): pass
def test_bad(): assert 1 == 2
@pytest.fixture
def broken(): raise RuntimeError("setup")
def test_setup(broken): pass
@pytest.mark.skip
def test_skipped(): pass
""",
    "tests/test_b.py": """
import time
def test_leaves_a_frozen_clock():
    time.time = time.monotonic = time.perf_counter = lambda: 1326499200.0
def test_after(): pass
""",
}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    for name, text in SUITE.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(text)
    for args in (
        ["init", "-q"],
        ["add", "."],
        ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"],
    ):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)
    return tmp_path


def shrug(cwd: Path, *command: str, **env: str) -> subprocess.CompletedProcess[str]:
    import os

    return subprocess.run(
        [sys.executable, "-m", "shrug.cli", "run", "--", *command],
        cwd=cwd, env={**os.environ, **env}, capture_output=True, text=True,
    )  # fmt: skip


def cards(cwd: Path) -> list[Card]:
    file = cwd / ".shrug/cards.jsonl"
    return (
        [unseal(json.loads(line)["card"]) for line in file.read_text().splitlines()] if file.exists() else []
    )


PYTEST = (sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:random_order")


def test_a_failing_run_keeps_pytests_exit_code_and_leaves_one_card(project: Path) -> None:
    p = shrug(project, *PYTEST, "tests")
    assert p.returncode == 1
    assert "1 failed" in p.stdout and "1 error" in p.stdout
    (c,) = cards(project)
    assert [(r.test, r.outcome) for r in c.results()] == [
        ("tests/test_a.py::test_ok", "passed"),
        ("tests/test_a.py::test_bad", "failed"),
        ("tests/test_a.py::test_setup", "error"),
        ("tests/test_a.py::test_skipped", "skipped"),
        ("tests/test_b.py::test_leaves_a_frozen_clock", "passed"),
        ("tests/test_b.py::test_after", "passed"),
    ]
    assert len(c.commit) == 40 and c.project == project.name


def test_output_and_exit_code_equal_plain_pytest(project: Path) -> None:
    command = [*PYTEST, "tests/test_a.py", "--tb=short"]
    plain = subprocess.run(command, cwd=project, capture_output=True, text=True)
    ours = shrug(project, *command)

    def without_time(text: str) -> str:
        return text.rsplit(" in ", 1)[0]

    assert (ours.returncode, without_time(ours.stdout)) == (plain.returncode, without_time(plain.stdout))


def test_a_passing_run_leaves_a_card_too(project: Path) -> None:
    assert shrug(project, *PYTEST, "tests/test_a.py::test_ok").returncode == 0
    assert cards(project)[0].failures() == []


def test_a_test_that_freezes_the_clock_does_not_spoil_the_measured_time(project: Path) -> None:
    shrug(project, *PYTEST, "tests/test_b.py")
    assert 0 < cards(project)[0].seconds < 60


def test_no_secret_and_no_home_path_on_the_card(project: Path) -> None:
    shrug(project, *PYTEST, "tests", MY_TOKEN="hunter2-secret")
    text = (project / ".shrug/cards.jsonl").read_text()
    assert "hunter2" not in text and str(project.parent) not in text and str(Path.home()) not in text


def test_the_tree_hash_changes_with_an_edit_and_the_index_stays_untouched(project: Path) -> None:
    shrug(project, *PYTEST, "tests/test_a.py")
    (project / "tests/test_a.py").write_text("def test_ok(): pass\n")
    shrug(project, *PYTEST, "tests/test_a.py")
    before, after = cards(project)
    assert before.commit == after.commit and before.tree != after.tree
    staged = subprocess.run(
        ["git", "diff", "--cached", "--name-only"], cwd=project, capture_output=True, text=True
    )
    assert staged.stdout == ""


def test_the_order_seed_is_kept_when_a_shuffler_is_on(project: Path) -> None:
    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "-p",
        "no:cacheprovider",
        "--random-order-seed=42",
        "tests",
    ]
    shrug(project, *command)
    assert cards(project)[0].order_seed == "42"


def test_a_command_that_is_not_pytest_runs_and_leaves_nothing(project: Path) -> None:
    p = shrug(project, sys.executable, "-c", "print('hi'); raise SystemExit(5)")
    assert (p.returncode, p.stdout) == (5, "hi\n")
    assert cards(project) == []
