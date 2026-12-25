"""The maintainer's side: approve a cause, share a decision, check again, withdraw."""

from __future__ import annotations

import datetime
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from .case import Case
from .lab import again
from .meko import Link, MekoError
from .memory import GUESS, HEAD, get_case, paragraph, put_case, search, shared, shared_cause
from .scrub import scrub

Say = Callable[[str], None]


@dataclass(frozen=True)
class Shared:
    """`seconds`: how long until a search returned the entry. None: not within the wait."""

    case: Case
    memory: str
    proof: str
    seconds: float | None
    new: bool


def approve(
    link: Link,
    conversation: str,
    agent: str,
    c: Case,
    repo: Path,
    versions: dict[str, str],
    *,
    because: str = "",
    by: str = "",
    simulated: bool = False,
    on: str | None = None,
    wait: float = 60,
    say: Say = lambda _: None,
) -> Shared | None:
    """Runs the command again first. None: it did not pass there and then, so nothing is shared."""
    say(f"Running the command again on a clean checkout: 20 with {c.condition.text}, 20 without ...")
    cells, commit = again(repo, c, versions, on)
    say(f"  {cells}")
    if not cells.proven:
        return None
    now = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    c = replace(
        c,
        state="approved",
        version=c.version + 1,
        because=" ".join(scrub(because).split())[:200],
        approved={
            "by": scrub(by) or "the maintainer",
            "at": now,
            "commit": commit,
            "simulated": simulated,
            "cells": asdict(cells),
        },
    )
    old = shared_cause(link, c.key)
    if old is not None:
        head = HEAD.search(old["text"])
        proof = head[3] if head else ""
        kept = get_case(link, conversation, agent, proof) or c  # what the team reads stays what it was
        if not documents(link, c.key, c.key):  # an earlier approval stopped halfway
            link.upload(f"case-{kept.number}-{c.key}.md", old["text"].encode(), conversation)
        return Shared(kept, old["id"], proof, find(link, conversation, agent, c, wait), False)
    proof = put_case(link, conversation, agent, c)
    text = paragraph(c, proof)
    added = link.call(
        "memory_add", "the cause, to be shared", text=text, conversation_id=conversation, agent_id=agent
    )
    memory = str(added["results"][0]["id"])
    link.call(
        "memory_promote",
        "share the approved cause",
        conversation_id=conversation,
        memory_ids=[memory],
        agent_id=agent,
    )
    # Meko issue 548: context_search on Cloud does not return promoted memories, but it does return documents.
    link.upload(f"case-{c.number}-{c.key}.md", text.encode(), conversation)
    return Shared(c, memory, proof, find(link, conversation, agent, c, wait), True)


def until(there: Callable[[], bool], wait: float) -> float | None:
    """Asks until the answer is yes. Seconds it took, or None after the wait."""
    t0 = time.monotonic()
    while True:
        if there():
            return round(time.monotonic() - t0, 1)
        if time.monotonic() - t0 >= wait:
            return None
        time.sleep(min(3, wait))


def find(link: Link, conversation: str, agent: str, c: Case, wait: float) -> float | None:
    """How long until a search returns the entry. Until then nobody says "approved"."""

    def there() -> bool:
        found = search(link, conversation, agent, c.title, "can the new entry be found")
        return any(h.key == c.key for h in found)

    return until(there, wait)


def other_road(link: Link, conversation: str, agent: str, c: Case) -> bool:
    """Meko has two searches, and `context_search` once missed shared entries on Cloud (Meko issue 548)."""
    found = link.call(
        "context_search",
        "does the other search find it too",
        query=c.title,
        conversation_id=conversation,
        agent_id=agent,
        limit=5,
        force_source="knowledge_base",
    )
    return c.key in str(found)


def share(
    link: Link, conversation: str, agent: str, memory: str, approval: str, wait: float = 60
) -> float | None:
    """Shares a team decision, and says how long until a search returned it.

    `approval` says who approved, and is kept in the text.
    Refuses guesses and causes: a cause goes through `approve`.
    """
    got = link.call("memory_get_by_id", "read before sharing", memory_id=memory, conversation_id=conversation)
    text = str(got.get("memory") or got.get("data") or got.get("text") or "")
    if not text:
        raise MekoError("no such memory")
    if GUESS in text or HEAD.search(text) or "[shrug" in text:
        raise PermissionError("this is a guess or a cause, not a decision")
    link.call(
        "memory_promote",
        "share a team decision",
        conversation_id=conversation,
        memory_ids=[memory],
        agent_id=agent,
    )
    # A document as well, for the same reason as in `approve`.
    document = f"# Team decision\n\n{text}\n\n{approval} Meko memory {memory}.\n"
    link.upload(f"decision-{memory}.md", document.encode(), conversation)

    def there() -> bool:
        found = link.call(
            "knowledgebase_search",
            "can the decision be found",
            query=text[:200],
            conversation_id=conversation,
            agent_id=agent,
            limit=5,
        )
        return memory in str(found)

    return until(there, wait)


def take_back(link: Link, conversation: str, entries: list[str], document: str, mark: str) -> None:
    """Deletes shared entries, and the documents found by `document` whose name holds `mark`."""
    for i in entries:
        link.rest(
            "DELETE", f"/promoted-memories/{i}?datapack_id={link.datapack}", "withdraw the shared entry"
        )
    for i in documents(link, document, mark):
        link.call(
            "knowledgebase_delete_document",
            "withdraw the document",
            document_id=i,
            conversation_id=conversation,
        )


def documents(link: Link, start: str, mark: str) -> list[str]:
    """The ids of the documents that Meko finds under `start` and whose name holds `mark`."""
    path = f"/datapacks/{link.datapack}/knowledge-bases/documents?q={start}"
    items = link.rest("GET", path, "find its document")["items"]
    named = [d for d in items if mark in str(d.get("document_name") or d.get("filename") or d)]
    return [str(d.get("document_id") or d["id"]) for d in named]


def unshare(link: Link, conversation: str, agent: str, memory: str) -> bool | None:
    """Withdraws a team decision, then asks again. None: it was not shared. True: it is gone."""
    text = next((r["text"] for r in shared(link) if r["id"] == memory), None)
    if text is None or HEAD.search(text):
        return None
    take_back(link, conversation, [memory], f"decision-{memory}", memory)

    def gone() -> bool:
        found = link.call(
            "knowledgebase_search",
            "is the decision gone",
            query=text[:200],
            conversation_id=conversation,
            agent_id=agent,
            limit=5,
        )
        return memory not in str(found)

    return until(gone, 30) is not None


def retire(
    link: Link, conversation: str, agent: str, c: Case, say: Say = lambda _: None
) -> tuple[Case, bool]:
    """Deletes the shared entry and its document, then asks again. True: it is gone."""
    ids = [r["id"] for r in shared(link) if (h := HEAD.search(r["text"])) and h[2] == c.key]
    # By its key, not its number: a cause proven twice has two numbers and one entry.
    take_back(link, conversation, ids, c.key, c.key)
    c = replace(c, state="retired", version=c.version + 1)
    put_case(link, conversation, agent, c)
    say(f"Withdrawn: {len(ids)} shared entry.")
    for _ in range(10):
        found = search(link, conversation, agent, c.title, "is it gone")
        if not any(h.key == c.key for h in found):
            return c, True
        time.sleep(3)
    return c, False
