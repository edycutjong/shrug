"""What B2's scripts share: the local Meko, the two causes, and the team's documents.

Local open-source Meko runs in a container without internet; `~/.config/meko/local-bench.env` holds its
address and token (SHRUG_MEKO_ENV). Nothing here talks to Meko Cloud.
"""

from __future__ import annotations

import os
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[1]
sys.path[:0] = [str(HERE.parent), str(BUILD / "src")]

from cases import CASES  # noqa: E402

from shrug.case import Case, loads  # noqa: E402

LOCAL = Path.home() / ".config" / "meko" / "local-bench.env"
SOURCES = Path.home() / ".cache" / "shrug" / "bench"
WORK = SOURCES / "b2"
PROJECTS = ("freezegun", "crom", "odinweb")  # every project with a proven cause in B1
KB = ("testing-rules.md", "adr-001.md", "causes.md", "freezegun-tests.md")


def use_local() -> None:
    env = dict(line.split("=", 1) for line in LOCAL.read_text("utf-8").splitlines() if "=" in line)
    assert env["MEKO_MCP_URL"].startswith("http://127.0.0.1"), "B2 runs on the local Meko"
    os.environ.update(env)
    os.environ["SHRUG_MEKO_ENV"] = str(LOCAL)
    os.environ.setdefault("SHRUG_MEKO_LOG", str(BUILD / "evidence" / "meko-calls.jsonl"))


def proven() -> list[tuple[str, Case]]:
    """Every proven cause of B1, numbered 1.. in a fixed order."""
    import json

    out: list[tuple[str, Case]] = []
    for project in PROJECTS:
        d = json.loads((HERE.parent / "results" / "b1-prove" / f"{project}.json").read_text("utf-8"))
        for c in d["cases"]:
            if c["state"] == "proven":
                c = {k: v for k, v in c.items() if k != "nominated_by"}  # the benchmark's own note
                out.append((project, replace(loads(json.dumps(c)), number=len(out) + 1)))
    return out


__all__ = ["BUILD", "CASES", "HERE", "KB", "SOURCES", "WORK", "proven", "use_local"]
