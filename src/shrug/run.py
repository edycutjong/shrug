"""`shrug run -- <test command>`: runs the command with its own output and exit code, leaves a run card."""

from __future__ import annotations

import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

from .card import Card, Result, group, seal
from .plugin import RESULTS_ENV
from .scrub import scrub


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
        git("add", "-u", ":/", env=env)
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


def make_card(recorded: dict[str, Any], tree: str, started: str, seconds: float) -> Card:
    workers = recorded["workers"]
    root = Path(git("rev-parse", "--show-toplevel") or os.getcwd())
    return Card(
        project=scrub(project_name(git("remote", "get-url", "origin"), root)),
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
        conditions={
            "workers": str(max(len(workers), 1)),
            "tz": time.strftime("%z"),
            "hash_seed": os.environ.get("PYTHONHASHSEED", "random"),
        },
        versions=recorded["versions"],
    )


def run(command: list[str], store: Path) -> int:
    """One card for each pytest run in the command. A failure to write one never changes the exit code."""
    tree = tree_hash()
    started = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "results.jsonl"
        try:
            code = execute(command, {**os.environ, RESULTS_ENV: str(out)})
        except OSError as e:
            print(f"shrug: can't start {command[0]}: {e.strerror}", file=sys.stderr)
            return 127
        seconds = time.monotonic() - t0
        lines = out.read_text("utf-8").splitlines() if out.exists() else []
    try:
        cards = [make_card(json.loads(line), tree, started, seconds) for line in lines]
        if cards:
            store.mkdir(parents=True, exist_ok=True)
            with (store / "cards.jsonl").open("a", encoding="utf-8") as f:
                f.writelines(json.dumps({"card": seal(c)}) + "\n" for c in cards)
    except (OSError, ValueError) as e:
        print(f"shrug: this run was not recorded: {scrub(str(e))}", file=sys.stderr)
    if not lines and any("pytest" in part for part in command):
        print("shrug: no card. If tests ran, install shrug in the environment they run in.", file=sys.stderr)
    return code
