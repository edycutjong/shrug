"""Turns each case's pile into a proven command, or says that it can't (the answer keys of B1 and B2).

    python bench/prove_cases.py <case> ...      needs Docker; see bench/README.md

The pile is all 60 shuffled runs of the recording. The pool nominates, the paired experiment decides.
Where the
pool names nothing that holds, the answer key is nominated by the shortening script instead
(logs/ddmin-<case>.log), and the same experiment decides.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from cases import CASES, HERE, Project, kept, runs

from shrug.case import Condition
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


def shortened(name: str) -> list[Condition]:
    """What the shortening script says is needed, the most frequent answer first."""
    log = HERE / "logs" / f"ddmin-{name}.log"
    rows = [json.loads(x) for x in log.read_text("utf-8").splitlines()] if log.exists() else []
    found = Counter(tuple(r["needed"]) for r in rows if r.get("needed"))
    return [Condition("test", names) for names, _ in found.most_common(3) if len(names) <= 3]


def rival(name: str) -> list[Condition]:
    """What detect-test-pollution named most often. Added after the first proofs, so that a case the rival
    solved and we did not is checked by the same experiment and counted for the rival."""
    log = HERE / "logs" / f"dtp-{name}.log"
    rows = [json.loads(x) for x in log.read_text("utf-8").splitlines()] if log.exists() else []
    mark = "-> the polluting test is: "
    found = Counter(r["last"].removeprefix(mark) for r in rows if str(r.get("last", "")).startswith(mark))
    return [Condition("test", (t,)) for t, _ in found.most_common(1)]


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
    nominated = []
    if not any(c["state"] == "proven" for c in found):
        nominated = shortened(name)
        say("nominated by the shortening script: " + ("; ".join(c.text for c in nominated) or "nothing"))
        for condition in nominated:
            try:
                c = prove(repo, cards, pile, condition, on=project.commit, say=say)
            except CantReplay as e:
                say(f"No verdict for {condition.text}: {e}")
                continue
            spent += c.experiment.get("runs", 0)
            found.append(json.loads(c.dumps()) | {"nominated_by": "shortening script"})
            say(f"{c.state}: {c.condition.text}")
    if not any(c["state"] == "proven" for c in found):
        for condition in rival(name):
            say(f"nominated by detect-test-pollution (checked afterwards): {condition.text}")
            try:
                c = prove(repo, cards, pile, condition, on=project.commit, say=say)
            except CantReplay as e:
                say(f"No verdict for {condition.text}: {e}")
                continue
            spent += c.experiment.get("runs", 0)
            found.append(json.loads(c.dumps()) | {"nominated_by": "detect-test-pollution"})
            say(f"{c.state}: {c.condition.text}")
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
