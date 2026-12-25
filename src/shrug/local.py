"""The `.shrug` folder: this working folder's runs, and what still has to be sent."""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import uuid
from collections.abc import Generator, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .card import Card, unseal


@dataclass(frozen=True)
class Kept:
    """A run as it is kept on this machine: the card, the error texts, and the command as typed."""

    id: str
    card: Card
    messages: dict[str, str]
    command: str


class Local:
    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def make(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        ignore = self.folder / ".gitignore"
        if not ignore.exists():
            ignore.write_text("*\n", "utf-8")

    def append(self, name: str, entry: dict[str, Any]) -> None:
        self.make()
        with (self.folder / name).open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

    def lines(self, name: str) -> Iterator[dict[str, Any]]:
        path = self.folder / name
        if path.exists():
            for line in path.read_text("utf-8").splitlines():
                with contextlib.suppress(ValueError):  # a line cut short by a crash
                    yield json.loads(line)

    def runs(self) -> list[Kept]:
        found = []
        for e in self.lines("cards.jsonl"):
            text = e["card"]
            found.append(Kept(text.split()[1], unseal(text), e.get("messages", {}), e.get("command", "")))
        return found

    def find(self, test: str | None = None, run: str | None = None) -> Kept | None:
        """The last failed run (of this test), or the run whose id starts with `run`."""
        for k in reversed(self.runs()):
            if run is not None:
                if k.id.startswith(run):
                    return k
            elif any(test is None or r.test == test for r in k.card.failures()):
                return k
        return None

    @property
    def session(self) -> str:
        """One id for one agent session: SHRUG_SESSION, else one made up for this folder."""
        if os.environ.get("SHRUG_SESSION"):
            return os.environ["SHRUG_SESSION"]
        path = self.folder / "session"
        if not path.exists():
            self.make()
            path.write_text(uuid.uuid4().hex, "utf-8")
        return path.read_text("utf-8").strip()

    def queue(self, entry: dict[str, Any]) -> None:
        """Puts a record into the outbox. Its seed is fixed, so sending it twice leaves one."""
        entry.setdefault("seed", hashlib.sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest())
        self.append("outbox.jsonl", entry)

    def waiting(self) -> list[dict[str, Any]]:
        sent = {e["seed"] for e in self.lines("sent.jsonl")}
        left: dict[str, dict[str, Any]] = {}
        for e in self.lines("outbox.jsonl"):
            if e["seed"] not in sent:
                left.setdefault(e["seed"], e)
        return list(left.values())

    @contextlib.contextmanager
    def sending(self) -> Generator[bool, None, None]:
        """Only one process sends at a time. False: somebody else is at it and will take ours too."""
        self.make()
        with (self.folder / "lock").open("w") as f:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                yield False
                return
            yield True
