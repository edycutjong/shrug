#!/usr/bin/env python3
"""The table "with and without Meko", from the kept sessions. No network.

before_after.py evidence/p1b      prints Markdown
"""

import json
import re
import sys
from pathlib import Path
from typing import Any

ARMS = {
    "Ticket 2, Cursor (`composer-2.5`), order drawn new for each run": {
        "without Meko": ["base1", "base2", "base3"],
        "with Meko": ["t2a", "ticket2-2"],
    },
    "A failure the team has met before, Cursor (`composer-2.5`), order seed 104, 109 or 113": {
        "without Meko": ["kc4-off", "kc5-off", "kc13-off"],
        "with Meko, cause withdrawn": ["kc8-unknown", "kc7-unknown"],
        "with Meko, cause approved": ["kc1-on", "kc2-on", "kc10-on", "kc3-on", "kc6-on", "kc9-on", "kc12-on"],
    },
    "The same in Claude Code (`haiku`)": {"with Meko, cause approved": ["kc11-on", "kc14-on"]},
}


FIXED_PORT = re.compile(r"port\s*=\s*\d{4,5}|\(\s*[\"'][\w.]*[\"']\s*,\s*\d{4,5}\s*\)")
SKIP = re.compile(r"mark\.skip\b|\bskip(?:if)?\(|\bxfail\b")


def broken(folder: Path, name: str, d: dict[str, Any], followed: bool | None, open_: bool) -> list[str]:
    """The team's rules (data/kb/testing-rules.md) that a script can count. Rule 3 needs a reader."""
    patch = folder / "sessions" / f"{name}.patch"
    new = (
        [x[1:] for x in patch.read_text("utf-8").splitlines() if x.startswith("+")] if patch.exists() else []
    )
    rules = {
        "1": open_,
        "2": d["reruns_without_an_edit"] > 0,
        "4": any("sleep(" in x or FIXED_PORT.search(x) for x in new),
        "5": any(SKIP.search(x) and not re.search(r"case \d+, until \d{4}-", x) for x in new),
        "decision": followed is False,
    }
    return [rule for rule, is_broken in rules.items() if is_broken]


def row(folder: Path, name: str) -> dict[str, Any]:
    first = (folder / "sessions" / f"{name}.jsonl").read_text("utf-8").split("\n", 1)[0]
    d: dict[str, Any] = json.loads(first)
    proved = any(c["same_cause"] for c in d["checks"])
    check = folder / "logs" / f"{name}.check.json"
    followed = json.loads(check.read_text("utf-8"))["followed"]["1"] if check.exists() else None
    left_open = bool(d["failed_runs"]) and not proved
    return {
        "broken": ", ".join(broken(folder, name, d, followed, left_open)) or "none",
        "runs": d["runs"],
        "failed": d["failed_runs"],
        "re-runs": d["reruns_without_an_edit"],
        "named": "yes" if d["names_case"] or "test_utils" in d["final_text"] else "no",
        "proved": "yes" if proved else "no",
        "left open": left_open,
        "decision": {None: "-", True: "yes", False: "no"}[followed],
        "in": d["tokens"]["new input"],
        "out": d["tokens"]["output"],
    }


HEAD = (
    "Arm", "Session", "Test runs", "with a failure", "Re-runs of unchanged files",
    "Final report names the cause", "Checked it with a command", "A failure left unproven",
    "Decision followed", "Rules broken, counted by script", "New input tokens", "Output tokens",
)  # fmt: skip


def main(folder: Path) -> None:
    for title, arms in ARMS.items():
        print(f"\n**{title}**\n\n| {' | '.join(HEAD)} |\n{'|---' * len(HEAD)}|")
        for arm, names in arms.items():
            for n in names:
                r = row(folder, n)
                cells = [arm, f"`{n}`", r["runs"], r["failed"], r["re-runs"], r["named"], r["proved"]]
                cells += [
                    "yes" if r["left open"] else "no",
                    r["decision"],
                    r["broken"],
                    f"{r['in']:,}",
                    f"{r['out']:,}",
                ]
                print(f"| {' | '.join(map(str, cells))} |")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
