#!/usr/bin/env python3
"""The numbers on the pictures, counted from the agents' recorded runs in evidence/p1b/pile.jsonl.

picture_numbers.py > evidence/p2a/picture-numbers.log
"""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web" / "scripts"))
from make_data import load

FILE = "tests/test_utils.py"


def failures(run: dict) -> list[bool]:
    """One entry for each failed test of a run: did it come after FILE on the same worker?"""
    out = []
    for worker in run["card"].workers:
        after = False
        for test in run["card"].results(worker):
            own = test.test.startswith(FILE)
            after = after or own
            if test.broke:
                out.append(after and not own)
    return out


def say(what: str, runs: list[dict]) -> None:
    broke = [f for run in runs for f in failures(run)]
    agents, red, n = len({r["agent"] for r in runs}), sum(bool(failures(r)) for r in runs), len(broke)
    print(
        f"{what}: {len(runs)} runs of {agents} agent sessions, {red} runs with a failure, {n} test failures;",
        end=" ",
    )
    print(f"{sum(broke)} of {n} came after {FILE}, {n - sum(broke)} did not")


rows = load()
say("all", rows)
say("one agent alone (cu2)", [r for r in rows if r["agent"] == "cu2"])
print("test failures for each agent session:", dict(Counter(r["agent"] for r in rows for _ in failures(r))))
