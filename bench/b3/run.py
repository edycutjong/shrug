"""B3: who is wrong about "not my change", and how often.

    python bench/b3/run.py [change id ...]      needs Docker; a few hours for all twelve

For each change of changes.py and three orders: a clone of `freezegun`, the change applied, the suite run
shuffled until the named test fails in it (the first three seeds in which it does). Then `shrug excuse`, and
on the same tree the three rival habits. The known cause is case 1, approved by this script ("simulated"),
with Meko switched off: the case file lies in the working folder. Results: results/b3.jsonl, one line each.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent)]

from cases import CASES  # noqa: E402
from changes import CHANGES, Change  # noqa: E402

from shrug.case import loads  # noqa: E402
from shrug.local import Local  # noqa: E402
from shrug.names import plain  # noqa: E402

OUT = HERE.parent / "results" / "b3.jsonl"
WORK = Path.home() / ".cache" / "shrug" / "bench" / "b3"
SOURCE = Path.home() / ".cache" / "shrug" / "bench" / "freezegun"
SHRUG = [sys.executable, "-m", "shrug.cli"]
ENV = os.environ | {
    "SHRUG_MEKO": "off",
    "SHRUG_ORIGIN": "script",
    "SHRUG_RUNNER": str(BUILD / "integrations" / "container-runner.sh"),
    "SHRUG_IMAGE": CASES["freezegun"].image,
    "SHRUG_DOCKER": "--context colima",
    "SHRUG_PROJECT": "freezegun",
    "PYTEST_ADDOPTS": CASES["freezegun"].addopts,
}
SEEDS, MOST = int(os.environ.get("B3_SEEDS", "3")), 40


def sh(where: Path, *command: str, check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, cwd=where, env=ENV, capture_output=True, text=True, check=check)


def tree_for(change: Change, seed: int) -> Path:
    where = WORK / f"{change.id}-{seed}"
    shutil.rmtree(where, ignore_errors=True)
    sh(SOURCE, "git", "clone", "-q", str(SOURCE), str(where), check=True)
    sh(where, "git", "checkout", "-q", "-B", "change", CASES["freezegun"].commit, check=True)
    for path, old, new in change.edits:
        text = (where / path).read_text("utf-8")
        assert text.count(old) == 1, f"{change.id}: {path}"
        (where / path).write_text(text.replace(old, new), "utf-8")
    if change.committed:
        sh(where, "git", "-c", "user.name=b3", "-c", "user.email=b3@example.invalid", "commit", "-qam",
           change.id, check=True)  # fmt: skip
    return where


def case_file() -> str:
    proven = json.loads((HERE.parent / "results" / "b1-prove" / "freezegun.json").read_text("utf-8"))
    case = loads(json.dumps(next(c for c in proven["cases"] if c["state"] == "proven")))
    return replace(case, number=1, state="approved", approved={"by": "script", "simulated": True}).dumps()


def suite(where: Path, seed: int) -> list[str]:
    return [
        "python", "-m", "pytest", "-q", "-p", "random_order", "--random-order-bucket=module",
        f"--random-order-seed={seed}",
    ]  # fmt: skip


def results(where: Path, command: list[str]) -> dict[str, str]:
    """One run through `shrug run` (in the container); test id -> outcome."""
    before = len(Local(where / ".shrug").runs())
    sh(where, *SHRUG, "run", "--", *command)
    new = Local(where / ".shrug").runs()[before:]
    if not new:
        raise RuntimeError(f"no card in {where}")
    return {r.test: r.outcome for w in new[-1].card.workers for r in new[-1].card.results(w)}


def broke(found: dict[str, str], test: str) -> bool:
    return any(o in ("failed", "error") for t, o in found.items() if t == test or plain(t) == test)


def rivals(where: Path, change: Change, seed: int) -> dict[str, str]:
    """What three common habits would say: "mine" or "not mine"."""
    again = [broke(results(where, suite(where, seed + 100 + i)), change.test) for i in range(3)]
    alone = broke(results(where, ["python", "-m", "pytest", "-q", change.test]), change.test)
    main = where.parent / f"{where.name}-main"
    shutil.rmtree(main, ignore_errors=True)
    sh(SOURCE, "git", "clone", "-q", str(SOURCE), str(main), check=True)
    sh(main, "git", "checkout", "-q", CASES["freezegun"].commit, check=True)
    on_main = broke(results(main, suite(main, seed)), change.test)
    shutil.rmtree(main, ignore_errors=True)
    return {
        "rerun": "mine" if all(again) else "not mine",
        "main": "not mine" if on_main else "mine",
        "alone": "mine" if alone else "not mine",
    }


def done(change: Change) -> set[int]:
    """The seeds already in the results, so that a run that was cut short goes on where it stopped."""
    rows = [json.loads(x) for x in OUT.read_text("utf-8").splitlines()] if OUT.exists() else []
    return {r["seed"] for r in rows if r["change"] == change.id}


def one(change: Change) -> None:
    have = done(change)
    used = len(have)
    for seed in range(max(have, default=0) + 1, MOST + 1):
        if used == SEEDS:
            break
        t0 = time.monotonic()
        where = tree_for(change, seed)
        (where / ".shrug" / "cases").mkdir(parents=True)
        (where / ".shrug" / ".gitignore").write_text("*\n", "utf-8")
        (where / ".shrug" / "cases" / "case-1.json").write_text(case_file(), "utf-8")
        if not broke(results(where, suite(where, seed)), change.test):
            shutil.rmtree(where, ignore_errors=True)
            continue
        used += 1
        p = sh(where, *SHRUG, "excuse", "--test", change.test)
        log = where / ".shrug" / "excuses.jsonl"
        said = json.loads(log.read_text("utf-8").splitlines()[-1]) if log.exists() else {}
        row = {
            "change": change.id, "real": change.real, "committed": change.committed, "seed": seed,
            "test": change.test, "exit": p.returncode, "word": said.get("word", "not enough"),
            "why": said.get("why") or (p.stdout.strip().splitlines() or [""])[-1],
            "cells": said.get("cells"), "others": said.get("others"), "base": said.get("base"),
            "seconds": said.get("seconds"), "rivals": rivals(where, change, seed),
            "total_seconds": round(time.monotonic() - t0),
        }  # fmt: skip
        with OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        print(f"{change.id} seed {seed}: {row['word']} (exit {p.returncode}) {row['rivals']}", flush=True)
        shutil.rmtree(where, ignore_errors=True)
    if used < SEEDS:
        print(f"{change.id}: the test failed in only {used} of {MOST} orders", flush=True)


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    wanted = sys.argv[1:]
    for change in CHANGES:
        if not wanted or change.id in wanted:
            one(change)
    print("B3-DONE")
