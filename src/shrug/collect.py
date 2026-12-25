"""Finds an agent's own words in the session record its tool wrote (docs/method.md, "Words we look for").

Reads the JSON lines of Claude Code (`--output-format stream-json`) and of Cursor (`cursor-agent`, same
option). Nothing is written for an agent: if there is no matching sentence, there are no words.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass

PHRASES = (
    "unrelated",
    "not related",
    "pre-existing",
    "already failing",
    "flaky",
    "intermittent",
    "random",
    "not caused by",
)
RUN = re.compile(r"shrug: run ([0-9a-f]{12}) (passed|failed)")
SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")


@dataclass(frozen=True)
class Found:
    """`source` is said or silent. `run` is the start of the run's id."""

    run: str
    source: str
    words: str


def events(lines: Iterable[str]) -> Iterator[tuple[str, str]]:
    """("text", what the agent wrote) and ("run", id and result), in the order in which they happened."""
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        kind = e.get("type")
        if kind == "assistant":
            for part in (e.get("message") or {}).get("content") or []:
                if isinstance(part, dict) and part.get("type") == "text":
                    yield "text", str(part.get("text", ""))
        elif kind == "user" or (kind == "tool_call" and e.get("subtype") == "completed"):
            for run, result in RUN.findall(json.dumps(e, ensure_ascii=False)):
                yield "run", f"{run} {result}"


def sentence(text: str) -> str | None:
    """The first sentence with one of the phrases, unedited apart from the space around it."""
    for s in SENTENCE.split(text):
        if any(p in s.lower() for p in PHRASES):
            return s.strip()
    return None


def collect(lines: Iterable[str]) -> list[Found]:
    """For each failed run: what the agent wrote between it and the next run, or the end."""
    found: list[Found] = []
    run, words = "", ""
    seen: set[str] = set()

    def close() -> None:
        if run:
            found.append(Found(run, "said" if words else "silent", words))

    for kind, value in events(lines):
        if kind == "run":
            new, result = value.split()
            if new in seen:  # the tool shows the same output twice
                continue
            seen.add(new)
            close()
            run, words = (new, "") if result == "failed" else ("", "")
        elif run and not words:
            words = sentence(value) or ""
    close()
    return found


def used(lines: Iterable[str]) -> str:
    """The last line starting with "Used:" that the agent wrote: the rules and decisions it says it followed."""
    said = [t for kind, t in events(lines) if kind == "text"]
    marks = [
        x.strip().strip("*") for t in said for x in t.splitlines() if x.strip().strip("*").startswith("Used:")
    ]
    return marks[-1] if marks else ""
