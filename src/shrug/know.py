"""What the next agent is told: at most five lines, from a fixed template."""

from __future__ import annotations

import time
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from .case import Case
from .engine.dominoes import fits
from .engine.failure import read
from .engine.pile import file_of, run_of
from .local import Kept
from .meko import Link, MekoAway, MekoError, MekoFull
from .memory import get_case, hits, search
from .names import plain
from .scrub import scrub

LOOKS_LIKE = 0.1  # Meko's rerank score below which a case that doesn't fit the card isn't worth a line
MOST = 3  # cases of this project looked at for one search


@dataclass(frozen=True)
class Answer:
    """`state`: known, looks like, new, unmatched, unread, away, slow or full.
    `found_by`: which of the two searches found it."""

    state: str
    case: Case | None = None
    test: str = ""
    also: int = 0
    found_by: str = ""
    seconds: float = 0.0
    unexplained: int = 0  # failing tests of the run that the case does not cover


def question(kept: Kept, test: str) -> str:
    """The failure and nothing else: error text, test name, file. No file that ran before it."""
    f = read(kept.messages.get(test, ""))
    return f"{f.type}: {f.line[:300]}\n{plain(test)}\n{file_of(test)}"


def earlier(kept: Kept, test: str) -> list[str]:
    """The files that ran before the test, in the same process."""
    for w in kept.card.workers:
        names = [r.test for r in kept.card.results(w)]
        if test in names:
            files = [file_of(t) for t in names[: names.index(test)]]
            return list(dict.fromkeys(f for f in files if f != file_of(test)))
    return []


def fitting(c: Case, kept: Kept) -> list[str]:
    """The failing tests of this run for which the whole pattern of the case is on the card."""
    if c.condition.kind != "test":
        return []
    run = run_of(kept.id, kept.card)
    suspect = [
        t for t in run.ran if any(t == n or file_of(t) == n or plain(t) == n for n in c.condition.names)
    ]
    return [r.test for r in kept.card.failures() if fits(c.pattern, suspect, run, r.test)]


def known(c: Case, kept: Kept, about: str, found_by: str, seconds: float) -> Answer | None:
    """The card decides: the case's whole pattern has to be on it, for this test if one is asked about."""
    if c.project != kept.card.project or c.state != "approved" or not c.cells.proven:
        return None
    match = fitting(c, kept)
    rest = sum(r.test not in match for r in kept.card.failures())
    if about:
        match = [about] if about in match else []
    if not match:
        return None
    return Answer("known", c, match[0], len(match) - 1, found_by, seconds, rest)


def among(cases: Iterable[Case], kept: Kept, about: str = "") -> Answer | None:
    """The approved causes themselves, for when the search was slow or missed. Same test as for a hit."""
    found = (known(c, kept, about, "the approved list", 0.0) for c in list(cases))
    return next((a for a in found if a), None)


def ask(
    link: Link,
    conversation: str,
    agent: str,
    kept: Kept,
    wait: float = 5.0,
    keep: Path | None = None,
    about: str = "",
) -> Answer:
    """Meaning proposes, the card filters. The command decides later, in `shrug check`.
    `about` picks the failing test to ask for; without it, the first one of the run."""
    t0 = time.monotonic()
    failing = [r.test for r in kept.card.failures()]
    test = about or failing[0]
    similar: Case | None = None
    try:
        for found_by in ("the failure alone", "the failure and the files before it"):
            text = question(kept, test)
            if found_by != "the failure alone":
                before = earlier(kept, test)
                if not before:
                    break
                text += "\nran before it: " + " ".join(before)
            purpose, opened = f"has anyone explained this ({found_by})", 0
            for hit in search(link, conversation, agent, text, purpose):
                c = get_case(link, conversation, agent, hit.proof, keep)
                if c is None or c.project != kept.card.project:  # two projects may have tests of one name
                    continue
                opened += 1
                if opened > MOST:
                    break
                if c.state != "approved" or not c.cells.proven or c.key != hit.key:
                    continue
                if a := known(c, kept, about, found_by, time.monotonic() - t0):
                    return a
                if similar is None and hit.score >= LOOKS_LIKE:
                    similar = c
            if time.monotonic() - t0 > wait:
                break
    except MekoFull:
        return Answer("full", test=test, seconds=time.monotonic() - t0)
    except MekoAway:
        return Answer("away", test=test, seconds=time.monotonic() - t0)
    except MekoError:
        return Answer("away", test=test, seconds=time.monotonic() - t0)
    state = "looks like" if similar else "new"
    return Answer(state, similar, test, seconds=time.monotonic() - t0)


def lines(a: Answer, pile: int | None = None, excuse: bool = False) -> list[str]:
    """The words the agent reads. No other agent's sentence, no brackets of a test id."""
    t = plain(a.test)
    if a.state == "known" and a.case is not None:
        c = a.case
        why = f" {c.because}" if c.because else ""
        also = f" (and {a.also} more here)" if a.also else ""
        sim = " (approval simulated)" if c.approved and c.approved.get("simulated") else ""
        many = "s are" if a.unexplained != 1 else " is"
        rest = f" {a.unexplained} other failure{many} not explained by it." if a.unexplained else ""
        return [
            f"shrug: KNOWN CAUSE, case {c.number}{sim}: {c.title}{why}",
            f"Your run matches: {c.condition.text} ran first, and {t} failed after it{also}.{rest}",
            f"Check it yourself (seconds): shrug check {c.number} --test {t}",
            *([f'To say "not my change", prove it: shrug excuse --test {t}'] if excuse else []),
            "Please don't press re-run, and don't edit the failing test.",
        ]
    if a.state == "looks like" and a.case is not None:
        return [
            f"shrug: Looks like case {a.case.number}, not confirmed: {a.case.title}",
            f"Run the check before you rely on it: shrug check {a.case.number} --test {t}",
        ]
    if a.state == "unmatched":
        return [
            "shrug: No approved cause matched this log. A search can miss: this is not proof that it is new."
        ]
    if a.state == "unread":
        return [
            "shrug: An approved cause could not be read from Meko, so this failure may not be new. "
            "You are on your own for this run."
        ]
    if a.state == "full":
        return ["shrug: Meko's allowance for searches is used up, so you are on your own for this run."]
    if a.state == "slow":
        return [
            f"shrug: Meko took longer than {a.seconds:g} seconds, so you are on your own for this run. "
            "You can still search the team's memory yourself. Your shrug is kept here and sent later."
        ]
    if a.state == "unset":
        return [
            "shrug: Meko is not set up here (no key or datapack), so nobody else's runs are known. "
            "Your shrug is saved in this folder."
        ]
    if a.state == "away":
        return [
            "shrug: Meko isn't answering, so you are on your own for this run. "
            "Your shrug is saved here and will be sent later."
        ]
    number = f" Your run is number {pile} in the pile." if pile else ""
    return [f"shrug: New. Nobody on the team has explained this one.{number}"]


def looks_like(link: Link, conversation: str, agent: str, log: str, project: str) -> Answer:
    """`shrug ask --log`: a pasted log has no card, so the answer is "looks like" at most."""
    found = link.call(
        "knowledgebase_search",
        "a pasted failure log",
        query=scrub(log)[:1500],
        conversation_id=conversation,
        agent_id=agent,
        limit=5,
    )
    for hit in hits(found):
        c = get_case(link, conversation, agent, hit.proof)
        if not c or c.project != project:
            continue
        if c.state == "approved" and c.cells.proven and hit.score >= LOOKS_LIKE:
            return Answer("looks like", c, "<the failing test>")
    return Answer("unmatched")  # one search, no run card, no list: not enough to say "new"
