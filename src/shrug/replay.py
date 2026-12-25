"""Runs a fixed list of tests in a fixed order in a given tree, through the same runner as every other run.

SHRUG_RUNNER is a command put in front of the test command, for example a script that runs it in a container.
It must keep the working folder, and pass on the SHRUG_ variables and the folder that SHRUG_RESULTS is in.
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from .engine.failure import Failure, read
from .engine.pile import file_of
from .names import covered
from .plugin import REPLAY_ENV, RESULTS_ENV
from .scrub import scrub_from

CACHE = Path(os.environ.get("SHRUG_CACHE", Path.home() / ".cache" / "shrug"))


class CantReplay(Exception):
    """No verdict: a test is not there, or the code came from somewhere else. The text says which."""


@dataclass(frozen=True)
class Outcome:
    """What happened to the target test in one replay."""

    ran: bool
    failure: Failure | None
    missing: tuple[str, ...] = ()
    outside: tuple[str, ...] = ()
    broke: Mapping[str, Failure] = field(default_factory=dict)  # every test that failed in this replay
    message: str = ""  # the target's whole error message
    loaded: tuple[str, ...] = ()  # files of the tree that were imported
    testpaths: tuple[str, ...] = ()


@dataclass(frozen=True)
class Arm:
    """One side of an experiment: what is dropped, and what the environment looks like."""

    drop: tuple[str, ...] = ()
    env: Mapping[str, str] = field(default_factory=dict)
    options: tuple[str, ...] = ()


def runner() -> list[str]:
    return shlex.split(os.environ.get("SHRUG_RUNNER", ""))


def python() -> str:
    """The interpreter for replays. In a container it is that container's own."""
    return os.environ.get("SHRUG_PYTHON") or ("python" if runner() else sys.executable)


def replay(
    tree: Path,
    order: Sequence[str],
    arm: Arm,
    versions: Mapping[str, str],
    timeout: float = 600,
    everything: Sequence[str] = (),
) -> Outcome:
    """`order` ends with the target test. Both arms collect the same files; only the execution differs.
    `everything` names the paths of the whole suite: what `order` does not list then runs after it."""
    files = list(dict.fromkeys(file_of(t) for t in order))
    there = [f for f in files if (tree / f).exists()]
    gone = tuple(f for f in files if f not in there)
    if file_of(order[-1]) in gone:
        return Outcome(False, None, gone)
    quiet = ["-q", "--no-header", "--maxfail=0", "-p", "no:cacheprovider"]
    if "pytest-xdist" in versions and not any(o.startswith("-n") for o in arm.options):
        quiet.append("-n0")
    if "pytest-rerunfailures" in versions:
        quiet.append("--reruns=0")
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE, prefix="replay-") as tmp:
        out, plan = Path(tmp) / "results.jsonl", Path(tmp) / "replay.json"
        rest = bool(everything)
        plan.write_text(json.dumps({"order": list(order), "drop": list(arm.drop), "rest": rest}), "utf-8")
        env = {k: v for k, v in os.environ.items() if k != "MEKO_API_KEY"}
        env |= {**arm.env, RESULTS_ENV: str(out), REPLAY_ENV: str(plan)}
        command = [*runner(), python(), "-m", "pytest", *quiet, *arm.options, *(everything or there)]
        try:
            p = subprocess.run(command, cwd=tree, env=env, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            text = f"Timeout: no end after {timeout:.0f} s"
            return Outcome(True, read(text), message=text)
        if not out.exists():
            last = (p.stderr or p.stdout).strip().splitlines()[-3:]
            raise CantReplay("the replay left no result: " + " | ".join(last))
        got = json.loads(out.read_text("utf-8").splitlines()[-1])
    rows = [r for part in got["workers"].values() for r in part]
    target = [(t, o) for t, o in rows if covered(t, [order[-1]])]
    broke = {
        t: read(scrub_from(got["messages"].get(t, ""), tree)) for t, o in rows if o in ("failed", "error")
    }
    hit = next((t for t, _ in target if t in broke), None)
    return Outcome(
        bool(target),
        broke[hit] if hit else None,
        tuple(got["missing"]) + gone,
        tuple(got["outside"]),
        broke,
        scrub_from(got["messages"].get(hit, ""), tree) if hit else "",
        tuple(got.get("loaded", ())),
        tuple(got.get("testpaths", ())),
    )


def git(tree: Path, *args: str) -> str:
    p = subprocess.run(["git", "-C", str(tree), *args], capture_output=True, text=True)
    if p.returncode:
        raise CantReplay(
            f"git {args[0]}: {p.stderr.strip().splitlines()[-1] if p.stderr.strip() else 'failed'}"
        )
    return p.stdout.strip()


def target_commit(repo: Path, on: str | None) -> str:
    """The commit named with --on, else the head of the target branch."""
    if on:
        return git(repo, "rev-parse", "--verify", f"{on}^{{commit}}")
    for name in ("origin/HEAD", "main", "master", "HEAD"):
        try:
            return git(repo, "rev-parse", "--verify", "-q", f"{name}^{{commit}}")
        except CantReplay:
            continue
    raise CantReplay("no commit found")


# plugins that run tests side by side or again; a replay switches them off
SWITCHED_OFF = {"pytest-xdist", "pytest-rerunfailures"}


class Checkout:
    """A clean copy of one commit, away from anybody's working folder."""

    def __init__(self, repo: Path, commit: str) -> None:
        self.repo, self.commit = repo.resolve(), commit
        (CACHE / "trees").mkdir(parents=True, exist_ok=True)
        self.path = Path(tempfile.mkdtemp(dir=CACHE / "trees", prefix=commit[:10] + "-"))

    def __enter__(self) -> Path:
        git(self.repo, "worktree", "add", "--detach", "--force", str(self.path), self.commit)
        return self.path

    def __exit__(self, *_: object) -> None:
        subprocess.run(
            ["git", "-C", str(self.repo), "worktree", "remove", "--force", str(self.path)],
            capture_output=True,
        )
        shutil.rmtree(self.path, ignore_errors=True)


def usable(o: Outcome, suspect: Collection[str]) -> None:
    """Raises if this replay can't be judged."""
    if o.outside:
        raise CantReplay(f"the replay loaded code from outside its own tree: {', '.join(o.outside[:3])}")
    if not o.ran:
        raise CantReplay("the failing test is not there")
    lost = [t for t in o.missing if t in suspect]
    if lost:
        raise CantReplay(f"the suspect is not there: {', '.join(lost)}")
