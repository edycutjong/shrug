"""The benchmark's cases (docs/method.md, frozen on 25 December 2026) and their recorded runs.

A recording is 60 shuffled runs of the whole suite plus one in the suite's own order, one JSON line per
run: `{"label": "<seed or default>", "s": seconds, "r": [[test, outcome, first error line], ...]}`. It
was made by a script in a container without network (evidence/spike/recp.py), not by coding agents.
"""

from __future__ import annotations

import gzip
import json
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from shrug.card import Card, Result, group
from shrug.engine.pile import Run, run_of
from shrug.local import Kept

HERE = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Project:
    name: str
    url: str
    commit: str
    image: str
    addopts: str = "--timeout 20"
    python: str = "3.9"
    seen: str = ""  # "developed" or "changed": this project shaped the pooling rule, so it is no unseen test


CASES = {
    c.name: c
    for c in (
        Project(
            "freezegun", "https://github.com/spulec/freezegun",
            "92d61b3f5c31942a1039713574487bdcfcdbbfff", "shrug-py312", "--timeout 5", "3.12", "developed",
        ),
        Project("crom", "https://github.com/thegetty/crom", "755f726", "shrug-py312", python="3.12"),
        Project(
            "config-better", "https://github.com/kade-robertson/config-better",
            "c14638da3fe95a669a04db2602e1f6ea15591c36", "shrug-idoft-config-better",
        ),
        Project(
            "odinweb", "https://github.com/python-odin/odinweb",
            "198424133584acc18cb41c8d18d91f803abc810f", "shrug-idoft-odinweb",
            seen="changed",
        ),
        Project(
            "accessify", "https://github.com/dmytrostriletskyi/accessify",
            "6b7cf8657ffe18cd6a43c6cfb73b071084f0331e", "shrug-idoft-accessify",
        ),
    )
}  # fmt: skip


def rows(case: str) -> list[dict[str, Any]]:
    with gzip.open(HERE / "recordings" / f"{case}.jsonl.gz", "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def kept(case: str, default_order: bool = False) -> list[Kept]:
    """The shuffled runs as run cards; with `default_order`, the one run in the suite's own order instead."""
    project = CASES[case]
    found = []
    for row in rows(case):
        if (row["label"] == "default") != default_order:
            continue
        results = [Result(t, "failed" if o == "error" else o) for t, o, _ in row["r"]]
        card = Card(
            project=case, commit=project.commit, tree="", branch="main", tool="script", agent="recording",
            started="2026-12-25T00:00:00+00:00", seconds=row["s"], uid=f"{case}-{row['label']}",
            exit_code=int(any(r.broke for r in results)), workers={"main": group(results)},
            order_seed=row["label"], conditions={"workers": "1"},
            versions={"python": project.python or platform.python_version()}, whole=True,
        )  # fmt: skip
        messages = {t: m for t, o, m in row["r"] if o in ("failed", "error") and m}
        found.append(Kept(f"{case}-{row['label']}".ljust(12, "0"), card, messages, "pytest"))
    return found


def runs(case: str) -> list[Run]:
    return [run_of(k.id, k.card) for k in kept(case)]
