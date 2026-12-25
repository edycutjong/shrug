"""Turns each case's pile into a proven command, or says that it can't (the answer keys of B1 and B2).

    python bench/prove_cases.py <case> ...      needs Docker; see bench/README.md

The pile is all 60 shuffled runs of the recording. The pool nominates, the paired experiment decides.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path

from cases import CASES, HERE, Project, kept, runs

from shrug.engine.pool import judge
from shrug.lab import prove
from shrug.maintainer_side import nominations
from shrug.replay import CACHE, CantReplay

OUT = HERE / "results" / "b1-prove"


def clone(project: Project) -> Path:
    to = CACHE / "bench" / project.name
    if not to.exists():
        to.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", project.url, str(to)], check=True)
    subprocess.run(["git", "-C", str(to), "checkout", "-q", project.commit], check=True)
    return to


def one(name: str) -> None:
    project = CASES[name]
    os.environ.update(SHRUG_IMAGE=project.image, PYTEST_ADDOPTS=project.addopts)
    repo, cards, pile = clone(project), kept(name), runs(name)
    log: list[str] = []

    def say(text: str) -> None:
        log.append(text)
        print(f"[{name}] {text}", flush=True)

    t0 = time.monotonic()
    v = judge(pile)
    say(f"{v.runs} runs, {len(v.failing_tests)} different tests failed: {v.state}")
    todo = nominations(None, v, [], cards)
    say("suspects: " + ("; ".join(c.text for c, _ in todo) or "none"))
    found, spent = [], 0
    for condition, _ in todo[:3]:
        try:
            c = prove(repo, cards, pile, condition, on=project.commit, say=say, spent=spent)
        except CantReplay as e:
            say(f"No verdict for {condition.text}: {e}")
            continue
        spent = c.experiment.get("runs", spent)
        found.append(json.loads(c.dumps()))
        say(f"{c.state}: {c.condition.text}; command: pytest {' '.join(c.command)}")
    OUT.mkdir(parents=True, exist_ok=True)
    result = {
        "case": name, "runs": v.runs, "failing_tests": list(v.failing_tests), "pool_state": v.state,
        "suspects": [asdict(s) for s in v.suspects], "second": [asdict(s) for s in v.second],
        "cases": found, "replays": spent, "seconds": round(time.monotonic() - t0), "log": log,
    }  # fmt: skip
    (OUT / f"{name}.json").write_text(json.dumps(result, indent=1) + "\n", "utf-8")


if __name__ == "__main__":
    here = HERE.parent
    os.environ.setdefault("SHRUG_RUNNER", str(here / "integrations" / "container-runner.sh"))
    os.environ.setdefault("SHRUG_DOCKER", "--context colima")
    for case in sys.argv[1:]:
        one(case)
