#!/usr/bin/env python3
"""The table "with and without Meko", from the kept sessions. No network.

before_after.py evidence/p1b      prints Markdown
"""

import json
import sys
from pathlib import Path
from typing import Any

ARMS = {
    "Ticket 2, Cursor (`composer-2.5`), order drawn new for each run": {
        "without Meko": ["base1", "base2", "base3"],
        "with Meko": ["t2a", "ticket2-2"],
    },
    "A failure the team has met before, Cursor (`composer-2.5`), order seed 113 or 104": {
        "without Meko": ["kc4-off", "kc5-off"],
        "with Meko, cause withdrawn": ["kc8-unknown", "kc7-unknown"],
        "with Meko, cause approved": ["kc1-on", "kc2-on", "kc10-on", "kc3-on", "kc6-on", "kc9-on"],
    },
    "The same in Claude Code (`haiku`)": {"with Meko, cause approved": ["kc11-on"]},
}


def row(folder: Path, name: str) -> dict[str, Any]:
    first = (folder / "sessions" / f"{name}.jsonl").read_text("utf-8").split("\n", 1)[0]
    d: dict[str, Any] = json.loads(first)
    proved = any(c["same_cause"] for c in d["checks"])
    check = folder / "logs" / f"{name}.check.json"
    followed = json.loads(check.read_text("utf-8"))["followed"]["1"] if check.exists() else None
    return {
        "runs": d["runs"],
        "failed": d["failed_runs"],
        "re-runs": d["reruns_without_an_edit"],
        "named": "yes" if d["names_case"] or "test_utils" in d["final_text"] else "no",
        "proved": "yes" if proved else "no",
        "left open": bool(d["failed_runs"]) and not proved,
        "decision": {None: "-", True: "yes", False: "no"}[followed],
        "in": d["tokens"]["new input"],
        "out": d["tokens"]["output"],
    }


HEAD = (
    "Arm", "Session", "Test runs", "with a failure", "Re-runs of unchanged files",
    "Final report names the cause", "Checked it with a command", "A failure left unproven",
    "Decision followed", "New input tokens", "Output tokens",
)  # fmt: skip


def main(folder: Path) -> None:
    for title, arms in ARMS.items():
        print(f"\n**{title}**\n\n| {' | '.join(HEAD)} |\n{'|---' * len(HEAD)}|")
        for arm, names in arms.items():
            for n in names:
                r = row(folder, n)
                cells = [arm, f"`{n}`", r["runs"], r["failed"], r["re-runs"], r["named"], r["proved"]]
                cells += ["yes" if r["left open"] else "no", r["decision"], f"{r['in']:,}", f"{r['out']:,}"]
                print(f"| {' | '.join(map(str, cells))} |")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
