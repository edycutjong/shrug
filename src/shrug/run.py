"""`shrug run -- <test command>`: runs the command unchanged and leaves a run card."""

from __future__ import annotations

import datetime
import json
import os
import platform
import subprocess
import tempfile
import time
from importlib import metadata
from pathlib import Path

from .card import Card, Result, group, seal
from .plugin import RESULTS_ENV


def git(*args: str) -> str:
    p = subprocess.run(["git", *args], capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else ""


def tree_hash() -> str:
    """Hash of the tracked files as they are now. Works on a copy of the index, never on the user's own."""
    index = git("rev-parse", "--git-path", "index")
    if not index or not Path(index).exists():
        return ""
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "index"
        copy.write_bytes(Path(index).read_bytes())
        env = {**os.environ, "GIT_INDEX_FILE": str(copy)}
        subprocess.run(["git", "add", "-u", ":/"], env=env, capture_output=True)
        p = subprocess.run(["git", "write-tree"], env=env, capture_output=True, text=True)
        return p.stdout.strip()


def project_name() -> str:
    """The last part of the remote's address, else the folder name. Never a full path."""
    remote = git("remote", "get-url", "origin")
    name = remote or git("rev-parse", "--show-toplevel") or os.getcwd()
    return name.rstrip("/").rsplit("/", 1)[-1].removesuffix(".git")


def versions() -> dict[str, str]:
    found = {d.metadata["Name"].lower(): d.version for d in metadata.distributions() if d.metadata["Name"]}
    return {"python": platform.python_version(), **dict(sorted(found.items()))}


def run(command: list[str], store: Path) -> int:
    """Runs the command with its output untouched and returns its own exit code."""
    tree = tree_hash()
    started = datetime.datetime.now(datetime.timezone.utc)
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "results.json"
        code = subprocess.run(command, env={**os.environ, RESULTS_ENV: str(out)}).returncode
        seconds = time.monotonic() - t0
        recorded = json.loads(out.read_text("utf-8")) if out.exists() else None
    if recorded is None:
        return code  # not a pytest run with the plugin: nothing to record
    workers = recorded["workers"]
    card = Card(
        project=project_name(),
        commit=git("rev-parse", "HEAD"),
        tree=tree,
        branch=git("rev-parse", "--abbrev-ref", "HEAD"),
        tool=os.environ.get("SHRUG_TOOL", "unknown"),
        agent=os.environ.get("SHRUG_AGENT", "unknown"),
        started=started.isoformat(timespec="seconds"),
        seconds=round(seconds, 2),
        workers={w: group(Result(t, o) for t, o in rows) for w, rows in workers.items()},
        order_seed=recorded["order_seed"],
        conditions={
            "workers": str(max(len(workers), 1)),
            "tz": time.strftime("%z"),
            "hash_seed": os.environ.get("PYTHONHASHSEED", "random"),
        },
        versions=versions(),
    )
    store.mkdir(parents=True, exist_ok=True)
    with (store / "cards.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"card": seal(card)}, ensure_ascii=False) + "\n")
    return code
