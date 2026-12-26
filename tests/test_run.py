"""`shrug run` against real pytest runs in a throwaway project."""

import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import time
from importlib import metadata
from pathlib import Path

import pytest

from conftest import git
from shrug.card import Card, unseal
from shrug.run import project_here, project_name, tree_hash
from shrug.scrub import scrub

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


def test_ctrl_c_leaves_a_card_without_the_test_it_stopped(project: Path) -> None:
    (project / "tests/test_e.py").write_text(
        "import time, pathlib\n"
        "def test_first(): pass\n"
        "def test_slow():\n    pathlib.Path('started').touch()\n    time.sleep(60)\n"
    )
    p = subprocess.Popen(
        [sys.executable, "-m", "shrug.cli", "run", "--", *PYTEST, "tests/test_e.py"],
        cwd=project, stdout=subprocess.PIPE, text=True, start_new_session=True,
        # A suite run under nohup or `&` in a script has Ctrl-C ignored, and every child would inherit that.
        preexec_fn=lambda: signal.signal(signal.SIGINT, signal.default_int_handler),
    )  # fmt: skip
    deadline = time.monotonic() + 30
    while not (project / "started").exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    os.killpg(p.pid, signal.SIGINT)  # what Ctrl-C in a terminal does
    out, _ = p.communicate(timeout=120)
    assert p.returncode == 2 and "1 passed" in out
    (c,) = cards(project)
    assert c.exit_code == 2 and [r.test for r in c.results()] == ["tests/test_e.py::test_first"]


def test_a_pytest_started_by_a_test_leaves_no_card_of_its_own(project: Path) -> None:
    (project / "tests/test_f.py").write_text(
        "import subprocess, sys, pytest\n"
        "def test_outer():\n"
        "    inner = [sys.executable, '-m', 'pytest', '-q', 'tests/test_a.py']\n"
        "    assert subprocess.run(inner).returncode == 1\n"
        "    assert pytest.main(['-q', 'tests/test_a.py::test_bad']) == 1\n"
    )
    assert shrug(project, *PYTEST, "tests/test_f.py").returncode == 0
    (c,) = cards(project)
    assert [(r.test, r.outcome) for r in c.results()] == [("tests/test_f.py::test_outer", "passed")]


def test_a_damaged_package_does_not_break_the_run_or_lose_the_card(project: Path) -> None:
    broken = project / "lib/broken-1.0.dist-info"
    broken.mkdir(parents=True)
    (broken / "METADATA").write_bytes(b"Metadata-Version: 2.1\nName: br\xff\xfeoken\nVersion: 1.0\n")
    p = shrug(project, *PYTEST, "tests/test_a.py::test_ok", PYTHONPATH=str(project / "lib"))
    assert p.returncode == 0
    assert cards(project)[0].versions["pytest"] == metadata.version("pytest")


def test_the_card_names_the_python_and_packages_the_tests_ran_with(project: Path) -> None:
    shrug(project, *PYTEST, "tests/test_a.py::test_ok")
    versions = cards(project)[0].versions
    assert versions["python"] == platform.python_version()
    assert versions["pytest"] == metadata.version("pytest")


def test_equal_runs_have_different_ids(project: Path) -> None:
    one = f"{sys.executable} -m pytest -q -p no:cacheprovider tests/test_a.py::test_ok"
    shrug(project, "sh", "-c", f"{one}; {one}; {one}")
    assert len({c.uid for c in cards(project)}) == 3
    assert len(set((project / ".shrug/cards.jsonl").read_text().splitlines())) == 3


def test_a_file_that_cannot_be_collected_shows_in_the_exit_code(project: Path) -> None:
    (project / "tests/test_g.py").write_text("import no_such_module\n")
    assert shrug(project, *PYTEST, "tests/test_g.py").returncode == 2
    assert cards(project)[0].exit_code == 2


def test_without_the_plugin_it_says_that_there_is_no_card(project: Path) -> None:
    p = shrug(project, *PYTEST, "-p", "no:shrug", "tests/test_a.py::test_ok")
    assert p.returncode == 0 and "no card" in p.stderr and cards(project) == []


def test_an_unreadable_git_index_does_not_stop_the_tests(project: Path) -> None:
    (project / ".git/index").chmod(0)
    assert shrug(project, *PYTEST, "tests/test_a.py::test_ok").returncode == 0


FAKE = "a1B2" * 9  # built here, so that no secret scanner takes this file for a leak


@pytest.mark.parametrize(
    "secret",
    [
        "sk_live_" + FAKE, "glpat-" + FAKE, "hf_" + FAKE, "npm_" + FAKE, "ghp_" + FAKE,
        "eyJ" + FAKE + "." + FAKE + "." + FAKE,
    ],
)  # fmt: skip
def test_known_key_formats_are_masked(secret: str) -> None:
    assert scrub(f"tests/test_x.py::test[{secret}]", {}) == "tests/test_x.py::test[<key>]"


def test_masking_leaves_ordinary_names_alone() -> None:
    env = {"POSTGRES_PASSWORD": "postgres", "DB_PASS": "s3cret!"}
    name = "tests/test_postgres.py::test_hf_download_model_files"
    assert scrub(name, env) == name
    assert scrub("test[postgres-s3cret!]", env) == "test[<secret>-<secret>]"
    assert scrub(r"test[C:\Users\John Smith\x]", {}) == r"test[~\x]"


def test_an_edit_of_the_same_size_in_the_same_second_changes_the_tree_hash(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(project)
    file = project / "tests/test_a.py"
    text = file.read_text()
    time.sleep(1 - time.time() % 1)  # start of a second: git add and the edit below fall into the same one
    file.write_text(text)
    subprocess.run(["git", "add", "."], check=True)
    file.write_text(text.replace("1 == 2", "2 == 3"))
    time.sleep(1.1)
    edited = tree_hash()
    file.write_text(text)
    assert edited != tree_hash()


@pytest.mark.parametrize("bare", [False, True])
def test_all_worktrees_of_a_project_have_one_name(leak, tmp_path, monkeypatch, bare):
    """No remote gives the name here, so it is the main folder's, not the worktree's."""
    main = leak
    if bare:
        main = tmp_path / "shop-project.git"
        subprocess.run(["git", "clone", "-q", "--bare", str(leak), str(main)], check=True)
        git(main, "remote", "remove", "origin")
    git(main, "worktree", "add", "-q", "-b", "side", str(tmp_path / "a-worktree"))
    for folder in [tmp_path / "a-worktree", leak]:
        monkeypatch.chdir(folder)
        assert project_here() == "shop-project"


@pytest.mark.parametrize("own", ["", "--tb=short"])
@pytest.mark.parametrize("workers", [[], ["-n", "2"]])
def test_shuffle_options_stay_out_of_a_pytest_that_a_test_starts(
    project: Path, own: str, workers: list[str]
) -> None:
    """Found when Shrug ran its own suite: inner runs were shuffled, and failed for a reason we caused."""
    (project / "tests/test_inner.py").write_text(
        "import os\n\n\ndef test_inner():\n"
        f"    assert os.environ.get('PYTEST_ADDOPTS', '') == {own!r}\n"
        "    assert 'SHRUG_ADDOPTS_WAS' not in os.environ\n"
    )
    command = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *workers, "tests/test_inner.py"]
    env = {**os.environ, "PYTEST_ADDOPTS": own, "SHRUG_SEED": "7"}
    p = subprocess.run(
        [sys.executable, "-m", "shrug.cli", "run", "--shuffle", "--", *command],
        cwd=project, env=env, capture_output=True, text=True,
    )  # fmt: skip
    assert p.returncode == 0, p.stdout + p.stderr
    (card,) = cards(project)
    assert card.order_seed == "7", "the run itself is still shuffled, with xdist too"
