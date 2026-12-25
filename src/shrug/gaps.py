"""Failures nobody could explain, in Meko's own list of what its memory is missing (self-learning).

Meko counts only open searches (`context_search`). So a new failure is asked once more that way, in the
background, and nothing of the answer is shown to anyone: an open search may also return the guess of another
agent. When a cause is approved, the same questions are asked again, and Meko says how good the answer was
before and is now.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

from .case import Case
from .know import question
from .local import Local
from .meko import Link, MekoError
from .memory import conversation_of

PAGES = 5  # of 10 searches each, newest first


@dataclass(frozen=True)
class Gap:
    log: str
    question: str
    band: str  # Meko's word for how good the answer was: low, mid or high

    @property
    def test(self) -> str:
        return self.question.split("\n")[1]


def report(link: Link, local: Local, agent: str) -> int:
    """Asks Meko once about each test that failed here for an unknown reason."""
    asked = {g["test"] for g in local.lines("gaps.jsonl")}
    n = 0
    for a in local.lines("answers.jsonl"):
        if a["state"] != "new" or a["test"] in asked or (kept := local.find(run=a["run"])) is None:
            continue
        asked.add(a["test"])
        text = question(kept, a["test"])
        link.call(
            "context_search",
            "an unexplained failure, for Meko's list of gaps",
            query=text,
            conversation_id=conversation_of(link, local, agent),
            agent_id=agent,
            limit=5,
        )
        local.append("gaps.jsonl", {"test": a["test"], "run": a["run"], "question": text})
        n += 1
    return n


def open_gaps(link: Link, conversation: str) -> list[Gap]:
    """What Meko lists as answered badly, the same question once."""
    found: dict[str, Gap] = {}
    for row in rows(link, conversation):
        q = str(row.get("query") or "")
        if row.get("band") in ("low", "mid") and q.count("\n") == 2 and "::" in q:
            found.setdefault(q, Gap(str(row.get("log_id") or row.get("id")), q, row["band"]))
    return list(found.values())


def rows(link: Link, conversation: str) -> Iterator[dict[str, Any]]:
    for page in range(1, PAGES + 1):
        got = link.call(
            "selflearning_query_log",
            "which failures did nobody explain",
            conversation_id=conversation,
            band="all",
            page=page,
        )
        yield from got["rows"]
        if not got.get("has_more"):
            break


def close(link: Link, conversation: str, c: Case) -> list[str]:
    """Meko asks the old questions about this case's tests again. One line for each."""
    said = []
    for g in open_gaps(link, conversation):
        if g.test not in c.tests:
            continue
        try:
            got = link.call(
                "selflearning_verify",
                "the same question after the approval",
                log_id=g.log,
                conversation_id=conversation,
            )
        except MekoError as e:
            said.append(f"{g.test}: Meko could not ask again ({e})")
            continue
        said.append(
            f"{g.test}: {got['before']['band']} before, {got['after']['band']} now ({got['outcome']})"
        )
    return said
