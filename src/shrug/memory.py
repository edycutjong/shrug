"""What Shrug writes to Meko and reads back. Meko holds everything; other places only hold copies."""

from __future__ import annotations

import base64
import contextlib
import hashlib
import itertools
import json
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from . import case as cases
from .card import MARK, BadCard, Card, seal, unseal
from .case import Case
from .engine.pile import Run, run_of
from .local import Local
from .meko import Link, MekoAway, MekoError
from .names import plain
from .scrub import scrub

WORDS = "shrug-words/1"
GUESS = "[shrug guess]"
HEAD = re.compile(r"\[shrug cause/1\] case (\d+) · key (\w+) · proof (\w+)")
SOURCES = ("said", "asked", "silent")
PAGE = 100
MOST_IN_ONE = 48_000  # characters. Meko Cloud gave a turn of 64 KB back unchanged; longer ones were not tried
PART = "shrug-part/1"
PART_HEAD = re.compile(rf"\A[^\n]*\n{PART} (\w{{64}}) (\d+)/(\d+)\n")  # not one that somebody quotes


# --- writing ---


def run_entries(card: Card, command: str) -> list[dict[str, Any]]:
    """The card of one run, for the outbox. One record, or numbered parts if a big suite makes it too long."""
    failed = len(card.failures())
    total = sum(len(card.results(w)) for w in card.workers)
    line = f"{failed} of {total} tests failed." if failed else f"All {total} tests passed or were skipped."
    text = seal(card)
    run, asked = text.split()[1], scrub(f"shrug run -- {command}")
    if len(text) <= MOST_IN_ONE:
        return [{"kind": "run", "input": asked, "output": f"{line}\n{text}", "seed": run}]
    parts = [text[i : i + MOST_IN_ONE] for i in range(0, len(text), MOST_IN_ONE)]
    return [
        {
            "kind": "run",
            "input": asked,
            "output": f"{line}\n{PART} {run} {n}/{len(parts)}\n{part}",
            "seed": f"{run}-{n}",
        }
        for n, part in enumerate(parts, 1)
    ]


def words_entry(run: str, source: str, words: str) -> dict[str, Any]:
    clean = scrub(words)
    return {
        "kind": "words",
        "input": f"{WORDS} {run}",
        "output": f"{source}\n{clean}" if clean else source,
        "masked": clean != words,
    }


def guess_entry(run: str, guess: str) -> dict[str, Any]:
    return {"kind": "guess", "text": f"{GUESS} about run {run[:12]}: {scrub(guess)}"}


def decision_entry(asked: str, answer: str, reasoning: str) -> dict[str, Any]:
    """An experiment, a check or a refusal. The reasoning is written by code, and says so."""
    why = f"Written by Shrug, not by a model. {reasoning}"
    return {"kind": "decision", "input": scrub(asked), "output": scrub(answer), "reasoning": scrub(why)}


def used_entry(session: str, line: str) -> dict[str, Any]:
    """What an agent says it followed. Its own line, word for word, so that the trace shows it."""
    return {
        "kind": "decision",
        "input": scrub(f"session {session}: which rules, decisions and cases did the agent follow?"),
        "output": scrub(line),
        "reasoning": scrub(f"The agent's own last line, not checked by Shrug: {line}"),
    }


def open_conversation(link: Link, session: str, agent: str, title: str = "") -> str:
    """The same session id gives the same conversation again."""
    made = link.call(
        "conversation_create",
        "open the session's conversation",
        agent_id=agent,
        session_id=scrub(session),
        title=scrub(title) or f"shrug: {agent}",
    )
    return str(made["id"])


def held_as(link: Link, agent: str, session: str) -> str:
    return f"{link.datapack} {session} {agent}"


def forget(link: Link, local: Local, agent: str, session: str) -> None:
    """Drops the remembered conversation, so that the next send asks Meko for it again."""
    here = held_as(link, agent, session)
    kept = [e for e in local.lines("conversations.jsonl") if e["for"] != here]
    (local.folder / "conversations.jsonl").unlink(missing_ok=True)
    for e in kept:
        local.append("conversations.jsonl", e)


def conversation_of(link: Link, local: Local, agent: str, session: str = "") -> str:
    """The session's conversation. Meko is asked for it once per session, not once per run."""
    session = session or local.session
    here = held_as(link, agent, session)
    for e in local.lines("conversations.jsonl"):
        if e["for"] == here:
            return str(e["id"])
    made = open_conversation(link, session, agent)
    local.append("conversations.jsonl", {"for": here, "id": made})
    return made


def together(todo: list[dict[str, Any]], hold: bool) -> list[tuple[dict[str, Any], list[str]]]:
    """What to send, and which waiting entries each record settles.

    Meko counts turns, and a silent shrug is one word. So they travel in one record: when somebody asks for
    everything to be sent, or as soon as there are five.
    """
    silent = [e for e in todo if e["kind"] == "words" and e["output"] == "silent"]
    rest = [(e, [str(e["seed"])]) for e in todo if e not in silent]
    if not silent or (hold and len(silent) < 5):
        return rest
    runs = [e["input"].split()[1] for e in silent]
    one = words_entry(" ".join(runs), "silent", "")
    seed = hashlib.sha256(one["input"].encode()).hexdigest()
    return [*rest, ({**one, "seed": seed}, [e["seed"] for e in silent])]


def send(link: Link, local: Local, agent: str, hold: bool = False) -> int:
    """Sends the outbox, oldest first. Without a connection the rest stays for the next time.

    A record that Meko refuses while it takes others blocks nothing. It is tried three times in all, then it
    is set aside: `refused.jsonl` says why.
    """
    made: dict[tuple[str, str], list[dict[str, Any]]] = {}  # by who made them, and in which session
    for e in local.waiting():
        made.setdefault((e.get("agent") or agent, e.get("session") or local.session), []).append(e)
    if sum(e.get("output") == "silent" for theirs in made.values() for e in theirs) >= 5:
        hold = False  # five silent shrugs are enough to go out, whoever made them
    todo = [(by, e, seeds) for by, theirs in made.items() for e, seeds in together(theirs, hold)]
    if not todo:
        return 0
    refused: list[tuple[tuple[str, str], list[str], MekoError]] = []
    taken: set[tuple[str, str]] = set()
    for maker, e, seeds in todo:
        try:
            conversation = conversation_of(link, local, *maker)
            message = put(link, conversation, maker[0], e)
        except MekoAway:
            raise
        except MekoError as why:
            refused.append((maker, seeds, why))
            continue
        taken.add(maker)
        for seed in seeds:
            local.append(
                "sent.jsonl",
                {"seed": seed, "kind": e["kind"], "conversation": conversation, "message": message},
            )
    if len(refused) == len(todo):  # then it is not the record: the conversation may be gone
        raise refused[0][2]
    for maker in {maker for maker, _, _ in refused} - taken:  # all of theirs: their conversation may be gone
        forget(link, local, *maker)
    for _, seeds, reason in refused:
        for seed in seeds:
            local.append("refused.jsonl", {"seed": seed, "why": str(reason)})
    return len(todo) - len(refused)


def put(link: Link, conversation: str, agent: str, e: dict[str, Any]) -> str:
    """One record of the outbox. Returns Meko's id for it, if there is one."""
    if e["kind"] == "guess":
        link.call(
            "memory_add",
            "keep a private guess",
            text=e["text"],
            conversation_id=conversation,
            agent_id=agent,
        )
        got = {}
    else:
        got = link.call(
            "conversation_add_message",
            f"store a {e['kind']}",
            conversation_id=conversation,
            input=e["input"],
            output=e["output"],
            agent_id=agent,
            seed=e["seed"],
            reasoning=e.get("reasoning"),
        )
    return str((got or {}).get("message_id", ""))


# --- reading everything back ---


@dataclass
class Harvest:
    """The whole pile as Meko holds it, with the counts a rebuild prints."""

    cards: dict[str, Card] = field(default_factory=dict)
    where: dict[str, tuple[str, str]] = field(default_factory=dict)  # run id -> conversation, message
    words: dict[str, tuple[str, str]] = field(default_factory=dict)  # run id -> source, words
    said_in: dict[str, tuple[str, str]] = field(default_factory=dict)  # run id -> where the words are
    conversations: int = 0
    turns: int = 0
    duplicates: int = 0
    rejected: int = 0
    parts: dict[str, dict[int, str]] = field(default_factory=dict)  # of cards that are not whole yet

    def add(self, conversation: str, message: str, asked: str, answer: str) -> None:
        self.turns += 1
        if asked.startswith(WORDS + " "):
            source, _, words = answer.partition("\n")
            for run in asked.split()[1:]:
                old = self.words.get(run)
                if source in SOURCES and (old is None or SOURCES.index(source) < SOURCES.index(old[0])):
                    self.words[run] = (source, words)
                    self.said_in[run] = (conversation, message)
            return
        if head := PART_HEAD.search(answer):
            run, n, of = head[1], int(head[2]), int(head[3])
            if run in self.cards:
                return
            parts = self.parts.setdefault(run, {})
            parts.setdefault(n, answer[head.end() :])
            if len(parts) < of or not all(i in parts for i in range(1, of + 1)):
                return
            del self.parts[run]
            answer = "".join(parts[i] for i in range(1, of + 1))
        if "shrug-card/" not in answer:
            return
        try:
            card = unseal(answer)
        except (BadCard, ValueError, TypeError, KeyError):
            self.rejected += 1
            return
        run = answer.partition(MARK + " ")[2].split("\n", 1)[0].strip()
        if run in self.cards:
            self.duplicates += 1
            return
        self.cards[run], self.where[run] = card, (conversation, message)

    def runs(self, project: str | None = None) -> list[Run]:
        """In the order in which they were made. Same runs, same order, same answer."""
        picked = [(c.started, i, c) for i, c in self.cards.items() if project in (None, c.project)]
        return [run_of(i, c) for _, i, c in sorted(picked, key=lambda p: p[:2])]

    def shrugs(self) -> dict[str, tuple[str, str]]:
        """Runs with a failure that somebody waved away, and how."""
        return {i: w for i, w in self.words.items() if i in self.cards and self.cards[i].failures()}

    def __str__(self) -> str:
        return (
            f"{self.conversations} conversations, {self.turns} turns, {len(self.cards)} cards, "
            f"{self.duplicates} duplicates, {self.rejected} rejected"
            + (f", {len(self.parts)} cards with a part missing" if self.parts else "")
        )


def harvest(link: Link) -> Harvest:
    """Reads every page of every conversation of the datapack over REST."""
    found, base = Harvest(), f"/datapacks/{link.datapack}/conversations"
    ids: list[str] = []
    while True:
        page = link.rest("GET", f"{base}?limit={PAGE}&offset={len(ids)}", "list conversations")
        ids += [r["id"] for r in page["conversations"]]
        if not page.get("has_more") or not page["conversations"]:
            break
    found.conversations = len(ids)
    for c in ids:
        seen = 0
        while True:
            q = f"messages_limit={PAGE}&messages_offset={seen}"
            got = link.rest("GET", f"{base}/{c}?{q}", "read a conversation")["conversation"]
            for m in got["thread"]:
                found.add(c, m["message_id"], m.get("input") or "", m.get("output") or "")
            seen += len(got["thread"])
            if not got.get("thread_has_more") or not got["thread"]:
                break
    return found


# --- causes ---


@dataclass(frozen=True)
class Hit:
    """One cause that a search brought back. `score` is Meko's own rerank score."""

    number: int
    key: str
    proof: str
    score: float


def hits(answer: Any) -> list[Hit]:
    """Only entries with the cause marker count. Anything else a search returns is ignored."""
    best: dict[str, Hit] = {}
    for r in (answer or {}).get("results", []) if isinstance(answer, dict) else []:
        head = HEAD.search(str(r.get("chunk_text", "")))
        if head:
            h = Hit(int(head[1]), head[2], head[3], float(r.get("rerank_score") or 0.0))
            if h.key not in best or h.score > best[h.key].score:
                best[h.key] = h
    return sorted(best.values(), key=lambda h: -h.score)


def search(link: Link, conversation: str, agent: str, text: str, purpose: str) -> list[Hit]:
    """Asks shared knowledge only. Private memory and conversations are never searched."""
    return hits(
        link.call(
            "knowledgebase_search",
            purpose,
            query=scrub(text),
            conversation_id=conversation,
            agent_id=agent,
            limit=5,
        )
    )


def put_case(link: Link, conversation: str, agent: str, c: Case) -> str:
    """Stores the case file as an artifact and returns its hash."""
    content = c.dumps().encode()
    link.call(
        "artifact_put",
        f"store case {c.number} version {c.version}",
        filename=f"case-{c.number}.v{c.version}.json",
        content_base64=base64.b64encode(content).decode(),
        content_type="application/json",
        conversation_id=conversation,
        agent_id=agent,
    )
    return hashlib.sha256(content).hexdigest()


def opened(content: bytes, proof: str) -> Case | None:
    """The case in this file, if the file is what its hash says."""
    if hashlib.sha256(content).hexdigest() != proof:
        return None
    with contextlib.suppress(ValueError, KeyError, TypeError):
        return cases.loads(content.decode())
    return None


def get_case(link: Link, conversation: str, agent: str, proof: str, keep: Path | None = None) -> Case | None:
    """Opens a case file by its hash. None if it isn't there or isn't what the hash says.

    `keep` is a folder for copies. A file never changes under its hash, so a copy needs no second call.
    """
    copy = keep / proof if keep else None
    if copy and copy.exists() and (c := opened(copy.read_bytes(), proof)):
        return c
    try:
        got = link.call(
            "artifact_get",
            "open the case file",
            content_hash=proof,
            conversation_id=conversation,
            agent_id=agent,
        )
    except MekoAway:
        raise
    except MekoError:
        return None
    try:
        content = base64.b64decode(got.get("content_base64") or got.get("content") or "")
    except ValueError:
        return None
    c = opened(content, proof)
    if copy and c:
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(content)
    return c


def next_number(link: Link) -> int:
    rows = link.rest(
        "GET", f"/datapacks/{link.datapack}/artifacts?q=case-&page_size=100", "which cases exist"
    )
    found = re.findall(r"case-(\d+)\.v\d+\.json", json.dumps(rows))
    return max(map(int, found), default=0) + 1


def shared(link: Link) -> list[dict[str, str]]:
    """All shared entries of the datapack: id and text."""
    rows: list[dict[str, str]] = []
    for page in itertools.count(1):
        q = f"datapack_id={link.datapack}&page={page}&page_size={PAGE}"
        got = link.rest("GET", f"/promoted-memories?{q}", "list shared entries")
        rows += [{"id": r["id"], "text": r.get("data") or ""} for r in got["promoted_memories"]]
        if page >= int(got.get("total_pages") or 1):
            break
    return rows


def shared_cause(link: Link, key: str) -> dict[str, str] | None:
    for r in shared(link):
        head = HEAD.search(r["text"])
        if head and head[2] == key:
            return r
    return None


def shared_cases(link: Link, conversation: str, agent: str, keep: Path | None = None) -> Iterator[Case]:
    """The case files behind the shared entries as they are now. A withdrawn cause has no entry."""
    for r in shared(link):
        head = HEAD.search(r["text"])
        if head and (c := get_case(link, conversation, agent, head[3], keep)) and c.key == head[2]:
            yield c


def why_line(c: Case) -> str:
    """The reason given at the approval. It is only "the maintainer's words" when a maintainer said it."""
    if (c.approved or {}).get("simulated"):
        return f"Why, as written at the approval: {c.because}"
    return f"Why, in the maintainer's words: {c.because}"


def paragraph(c: Case, proof: str) -> str:
    """The shared text. Code writes it from the case file; only the *why* comes from the approval."""
    files: dict[str, set[str]] = {}
    for t in c.pattern:
        files.setdefault(t.split("::")[0], set()).add(plain(t))
    seen = ", ".join(f"{f} ({len(ts)})" for f, ts in sorted(files.items(), key=lambda x: (-len(x[1]), x[0])))
    lines = [
        f"[shrug cause/1] case {c.number} · key {c.key} · proof {proof}",
        f"Known cause of failing tests in {c.project}: {c.title}",
    ]
    if c.because:
        lines.append(why_line(c))
    lines.append("What it looks like: a test fails in a full run and passes when it runs alone.")
    if seen:
        lines.append(f"Failing tests seen so far, by file: {seen}.")
    if c.looks_like:
        test, kind, text = c.looks_like[0]
        lines.append(f"Test output, quoted: {plain(test)} failed with {kind}: “{quote(text)}”")
    if c.approved:  # whoever reads the entry in Meko itself has to see who said yes
        how = ", simulated: a script said yes, no person did" if c.approved.get("simulated") else ""
        lines.append(f"Approved by {c.approved['by']} on {c.approved['at'][:10]}{how}.")
    lines.append(
        f"Check it: shrug check {c.number} --test <the failing test>. True while that command fails."
    )
    return "\n".join(lines)


def quote(text: str) -> str:
    """One line of test output: scrubbed, numbers masked, at most 200 characters."""
    flat = " ".join(re.sub(r"\d+(?:\.\d+)?", "#", scrub(text)).split())
    return flat if len(flat) <= 200 else flat[:199] + "…"


def attach(c: Case, h: Harvest, runs: Iterable[str]) -> Case:
    """Names the shrugs behind a case by their ids in Meko. The words stay in Meko."""
    rows = []
    for i in runs:
        if i in h.shrugs():
            conversation, message = h.said_in[i]
            rows.append({"run": i, "source": h.words[i][0], "conversation": conversation, "message": message})
    return replace(c, shrugs=tuple(rows))
