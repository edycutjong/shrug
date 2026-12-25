"""`shrug run` against real pytest runs in a throwaway project."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from shrug.card import Card, unseal
from shrug.run import project_name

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


def test_a_secret_or_a_home_folder_inside_a_test_id_is_masked(project: Path) -> None:
    (project / "tests/test_c.py").write_text(
        "import os, pytest\n"
        "ids = [os.environ['MY_TOKEN'], '/home/alice/data.json', 'bob@example.com']\n"
        "@pytest.mark.parametrize('x', ids)\n"
        "def test_ids(x): pass\n"
    )
    shrug(project, *PYTEST, "tests/test_c.py", MY_TOKEN="hunter2-secret")
    names = " ".join(r.test for r in cards(project)[0].results())
    assert "hunter2" not in names and "alice" not in names and "bob@" not in names
    assert "<secret>" in names and "~/data.json" in names and "<email>" in names


def test_two_pytest_runs_in_one_command_leave_two_cards(project: Path) -> None:
    one = f"{sys.executable} -m pytest -q -p no:cacheprovider tests/test_a.py::test_ok"
    shrug(project, "sh", "-c", f"{one}; {one}")
    assert [len(c.results()) for c in cards(project)] == [1, 1]


def test_with_a_rerun_plugin_the_first_attempt_counts(project: Path) -> None:
    (project / "tests/test_d.py").write_text(
        "tries = []\ndef test_second_time_lucky():\n    tries.append(1)\n    assert len(tries) == 2\n"
    )
    p = shrug(project, *PYTEST, "--reruns", "1", "tests/test_d.py")
    assert p.returncode == 0 and "1 rerun" in p.stdout
    assert [r.outcome for r in cards(project)[0].results()] == ["failed"]


def test_with_several_workers_each_keeps_its_own_order(project: Path) -> None:
    p = shrug(project, *PYTEST, "-n", "2", "tests/test_a.py")
    assert p.returncode == 1
    (c,) = cards(project)
    assert set(c.workers) <= {"gw0", "gw1"} and c.conditions["workers"] == str(len(c.workers))
    assert sorted(r.test for w in c.workers for r in c.results(w)) == [
        "tests/test_a.py::test_bad",
        "tests/test_a.py::test_ok",
        "tests/test_a.py::test_setup",
        "tests/test_a.py::test_skipped",
    ]


def test_without_git_the_tests_still_run(project: Path) -> None:
    p = shrug(project, *PYTEST, "tests/test_a.py::test_ok", PATH=str(project / "empty"))
    assert p.returncode == 0
    assert cards(project)[0].commit == ""


def test_a_card_that_cannot_be_written_never_changes_the_exit_code(project: Path) -> None:
    (project / ".shrug").write_text("a file is in the way")
    p = shrug(project, *PYTEST, "tests/test_a.py::test_ok")
    assert p.returncode == 0 and "not recorded" in p.stderr and "Traceback" not in p.stderr


def test_a_command_killed_by_a_signal_reports_what_a_shell_would(project: Path) -> None:
    assert shutil.which("sh")
    assert shrug(project, "sh", "-c", "kill -9 $$").returncode == 137


@pytest.mark.parametrize(
    ("remote", "folder", "name"),
    [
        ("https://user:secret@example.com/team/app.git", "/x/y", "app"),
        ("alice@myserver:app", "/x/y", "app"),
        ("C:\\Users\\alice\\repos\\app", "/x/y", "app"),
        ("", "/x/app", "app"),
        ("", str(Path.home()), "unnamed"),
    ],
)
def test_the_project_name_is_never_a_path_or_an_address(remote: str, folder: str, name: str) -> None:
    assert project_name(remote, Path(folder)) == name
