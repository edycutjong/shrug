"""`shrug run -- <test command>`: runs the command with its own output and exit code, leaves a run card."""

from __future__ import annotations

import datetime
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

from .card import Card, Result, group, run_id, seal
from .local import Local
from .memory import run_entries, words_entry
from .plugin import ADDOPTS_WAS_ENV, RESULTS_ENV
from .replay import runner
from .scrub import scrub, scrub_from


def git(*args: str, env: dict[str, str] | None = None) -> str:
    try:
        p = subprocess.run(["git", *args], env=env, capture_output=True, text=True)
    except OSError:  # no git on this machine
        return ""
    return p.stdout.strip() if p.returncode == 0 else ""


def tree_hash() -> str:
    """Hash of the tracked files as they are now. Works on a copy of the index, never on the user's own."""
    index = git("rev-parse", "--git-path", "index")
    if not index or not Path(index).exists():
        return ""
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "index"
        try:
            shutil.copy2(index, copy)  # with its time: git needs it to notice an edit made in the same second
        except OSError:
            return ""
        env = {**os.environ, "GIT_INDEX_FILE": str(copy)}
        git("add", "-A", ":/", ":(exclude,glob)**/__pycache__/**", env=env)
        return git("write-tree", env=env)


def project_name(remote: str, folder: Path) -> str:
    """The last part of the remote's address, else the folder's name. Never a path, never the user's name."""
    name = re.split(r"[/\\:]", remote.rstrip("/"))[-1].removesuffix(".git") if remote else ""
    return name or ("unnamed" if folder == Path.home() else folder.name)


def execute(command: list[str], env: dict[str, str]) -> int:
    """Runs the command. On Ctrl-C it waits, so that pytest can print its own summary."""
    p = subprocess.Popen(command, env=env)
    while True:
        try:
            code = p.wait()
            return code if code >= 0 else 128 - code  # killed by a signal: what a shell would report
        except KeyboardInterrupt:
            continue


def project_here() -> str:
    """The project's name as it stands on the cards made in this folder."""
    root = Path(git("rev-parse", "--show-toplevel") or os.getcwd())
    shared = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir") or root / ".git")
    if shared.suffix == ".git" or shared.name == ".git":  # all worktrees of a project have one name
        root = shared.parent if shared.name == ".git" else shared.with_suffix("")
    return scrub(os.environ.get("SHRUG_PROJECT") or project_name(git("remote", "get-url", "origin"), root))


def make_card(recorded: dict[str, Any], tree: str, started: str, seconds: float) -> Card:
    workers = recorded["workers"]
    return Card(
        project=project_here(),
        commit=git("rev-parse", "HEAD"),
        tree=tree,
        branch=scrub(git("rev-parse", "--abbrev-ref", "HEAD")),
        tool=scrub(os.environ.get("SHRUG_TOOL", "unknown")),
        agent=scrub(os.environ.get("SHRUG_AGENT", "unknown")),
        started=started,
        seconds=round(seconds, 2),
        uid=uuid.uuid4().hex,
        exit_code=recorded["exit_code"],
        workers={w: group(Result(scrub(t), o) for t, o in rows) for w, rows in workers.items()},
        order_seed=recorded["order_seed"],
        conditions={"workers": str(max(len(workers), 1)), **recorded["conditions"]},
        versions=recorded["versions"],
        whole=recorded.get("whole"),
    )


def shuffle_options(seed: str) -> str:
    """Files in a random order, tests inside a file together. Added to what pytest already gets."""
    ours = f"-p random_order --random-order-bucket=module --random-order-seed={seed}"
    return f"{os.environ.get('PYTEST_ADDOPTS', '')} {ours}".strip()


def run(command: list[str], store: Path, shuffle: bool = False) -> tuple[int, list[str]]:
    """Exit code and the ids of the new cards, one for each pytest run in the command.

    A failure to write a card never changes the exit code.
    """
    local, typed = Local(store), shlex.join(command)
    tree = tree_hash()
    started = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    env = dict(os.environ)
    if shuffle:
        seed = os.environ.get("SHRUG_SEED") or str(int.from_bytes(os.urandom(4), "big"))
        env[ADDOPTS_WAS_ENV] = env.get("PYTEST_ADDOPTS", "")  # the plugin hands it back before any test runs
        env["PYTEST_ADDOPTS"] = shuffle_options(seed)
    t0 = time.monotonic()
    where = store if runner() else None  # a container sees this folder, but not the system's temporary one
    if where:
        local.make()
    with tempfile.TemporaryDirectory(dir=where and where.resolve()) as tmp:
        out = Path(tmp) / "results.jsonl"
        try:
            code = execute([*runner(), *command], {**env, RESULTS_ENV: str(out)})
        except OSError as e:
            print(f"shrug: can't start {(runner() or command)[0]}: {e.strerror}", file=sys.stderr)
            return 127, []
        seconds = time.monotonic() - t0
        lines = out.read_text("utf-8").splitlines() if out.exists() else []
    ids: list[str] = []
    try:
        recorded = [json.loads(line) for line in lines]
        cards = [make_card(r, tree, started, seconds) for r in recorded]
        if cards:
            note_silent(local, typed, tree)
        for card, r in zip(cards, recorded, strict=True):
            messages = {scrub(t): scrub_from(m, Path.cwd()) for t, m in r.get("messages", {}).items()}
            local.append("cards.jsonl", {"card": seal(card), "messages": messages, "command": scrub(typed)})
            for part in run_entries(card, typed):
                local.queue(part)
            ids.append(run_id(card))
    except (OSError, ValueError) as e:
        print(f"shrug: this run was not recorded: {scrub(str(e))}", file=sys.stderr)
    if not lines and any("pytest" in part for part in command):
        print("shrug: no card. If tests ran, install shrug in the environment they run in.", file=sys.stderr)
    return code, ids


def note_silent(local: Local, typed: str, tree: str) -> None:
    """The same command again on unchanged files, after a failure: a shrug without words."""
    last = next(reversed(local.runs()), None)
    if last and last.card.failures() and tree and last.card.tree == tree and last.command == scrub(typed):
        local.queue(words_entry(last.id, "silent", ""))
