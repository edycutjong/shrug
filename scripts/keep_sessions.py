#!/usr/bin/env python3
"""Keeps agent sessions as evidence: what the agent wrote, ran and got back.
Home folders, the account name and keys are masked.

    keep_sessions.py <work folder> <target folder> <session> ...

Per session one file: first the counted facts, then one line per step. Long answers are cut, and say so.
The thinking of the model and the system text of its tool are left out.
"""

import getpass
import json
import re
import sys
from pathlib import Path
from typing import Any

from session_facts import calls, facts

from shrug.scrub import scrub

LONG = 3000
ACCOUNT = re.compile(rf"(?<![A-Za-z0-9]){re.escape(getpass.getuser())}(?![A-Za-z0-9])")  # as in `ls -l`


def cut(text: str) -> str:
    return text if len(text) <= LONG else f"{text[:LONG]} […cut, {len(text) - LONG} more characters]"


def steps(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    waiting = iter(calls(events))
    seen: set[str] = set()
    for e in events:
        parts = (e.get("message") or {}).get("content") or [] if e.get("type") == "assistant" else []
        for p in parts:
            if p.get("type") == "text" and p["text"].strip():
                out.append({"wrote": p["text"]})
            elif p.get("type") == "tool_use" and p["id"] not in seen:
                seen.add(p["id"])
                out.append(call(next(waiting)))
        if e.get("type") == "tool_call" and (key := str(e.get("call_id"))) not in seen:
            seen.add(key)
            if (c := next(waiting, None)) is not None:
                out.append(call(c))
    return out + [call(c) for c in waiting]


def call(c: dict[str, Any]) -> dict[str, Any]:
    asked = {k: cut(v) if isinstance(v, str) else v for k, v in c["asked"].items() if k != "toolCallId"}
    return {"used": c["tool"], "with": asked, "got": cut(c["answer"])}


def clean(x: Any) -> Any:
    """Masks each text by itself: a mask over finished JSON can break its line."""
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    if not isinstance(x, str):
        return x
    return "\\n".join(
        ACCOUNT.sub("<user>", scrub(part)) for part in x.split("\\n")
    )  # an answer may hold JSON itself


def keep(folder: Path, target: Path) -> dict[str, Any]:
    state = folder.with_name(folder.name + ".state")
    lines = (state / "session.jsonl").read_text("utf-8").splitlines()
    got = facts(folder)
    rows = [got, *steps([json.loads(x) for x in lines if x.startswith("{")])]
    text = "".join(json.dumps(clean(r), ensure_ascii=False) + "\n" for r in rows)
    (target / f"{folder.name}.jsonl").write_text(text, "utf-8")
    answers = folder / ".shrug" / "answers.jsonl"
    if answers.exists():
        (target / f"{folder.name}.answers.jsonl").write_text(scrub(answers.read_text("utf-8")), "utf-8")
    if (folder / ".git").exists() and (patch := state / "change.patch").exists() and patch.stat().st_size:
        (target / f"{folder.name}.patch").write_text(scrub(patch.read_text("utf-8")), "utf-8")
    return got


if __name__ == "__main__":
    work, target = Path(sys.argv[1]).expanduser().resolve(), Path(sys.argv[2])
    target.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[3:]:
        d = keep(work / name, target)
        print(
            name,
            "runs",
            d["runs"],
            "failed",
            d["failed_runs"],
            "re-runs",
            d["reruns_without_an_edit"],
            d["used"][:80],
        )
