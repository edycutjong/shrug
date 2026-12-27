"""Shared by all commands: exit codes, who is speaking, the case files of this folder."""

from __future__ import annotations

import contextlib
import os
import sys
from pathlib import Path

from . import memory
from .case import Case, loads
from .local import Local
from .meko import MekoError, connect
from .scrub import scrub

NOT_PROVEN, REFUSED, GONE, NOT_FINDABLE, NO_VERDICT = 3, 4, 5, 6, 7
STORE = Path(".shrug")
FILES = STORE / "files"  # case files by their hash
WAIT = 5.0  # seconds. One search on Meko Cloud took 1.2 at the median and 2.9 at most (15 searches)


def say(text: str) -> None:
    print(text, flush=True)


def aside(text: str) -> None:
    """For what a program must not find between the lines it reads."""
    print(text, file=sys.stderr, flush=True)


def agent() -> str:
    return scrub(os.environ.get("SHRUG_AGENT", "unknown"))


def as_maintainer() -> str:
    return scrub(os.environ.get("SHRUG_AGENT", "shrug.maintainer.1"))


def keep_case(local: Local, c: Case) -> Path:
    folder = local.folder / "cases"
    local.make()
    folder.mkdir(exist_ok=True)
    path = folder / f"case-{c.number}.json"
    path.write_text(c.dumps(), "utf-8")
    return path


def cases_here(local: Local, project: str) -> list[Case]:
    """The approved case files in the folder. Without Meko nobody knows if one was withdrawn since."""
    found = []
    for path in sorted((local.folder / "cases").glob("case-*.json")):
        with contextlib.suppress(ValueError, KeyError, TypeError):
            c = loads(path.read_text("utf-8"))
            if c.project == project and c.state == "approved" and c.cells.proven:
                found.append(c)
    return found


def case_here(local: Local, number: int) -> Case | None:
    """The copy that came with the answer, else the newest version from Meko."""
    path = local.folder / "cases" / f"case-{number}.json"
    if path.exists():
        return loads(path.read_text("utf-8"))
    with contextlib.suppress(MekoError), connect() as link:
        c = memory.conversation_of(link, local, agent())
        for r in memory.shared(link):
            head = memory.HEAD.search(r["text"])
            if head and int(head[1]) == number:
                return memory.get_case(link, c, agent(), head[3], FILES)
    return None
