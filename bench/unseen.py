"""Projects the rule has never seen: the pool and the paired experiment, once, on a list fixed beforehand.

    uv run python bench/unseen.py            needs Docker; goes down the list until five projects are usable

The list, the rule that made it and what counts were committed before the first run (docs/method.md, "27 December
2026"). `src/shrug/engine` stays as it was in 05038f2. Every project tried is in results/unseen.jsonl, also those
that can't be used and why; nothing is tried twice with other settings.
"""

from __future__ import annotations

import gzip
import json
import os
import subprocess
import sys
import time
from collections import Counter
from dataclasses import asdict

from cases import CASES, HERE, Project, kept, runs
from prove_cases import clone

from shrug.engine.pool import judge
from shrug.lab import prove
from shrug.maintainer_side import nominations
from shrug.replay import CantReplay

WANTED = 5
RUNS = 60
AT_LEAST = 5  # runs in which a test failed that did not fail always
OUT = HERE / "results" / "unseen.jsonl"
FILES = (
    "requirements.txt requirements-dev.txt requirements_dev.txt dev-requirements.txt requirements-test.txt"
)
MORE = "test-requirements.txt requirements/test.txt"

# From the IDoFT list of flaky Python tests (https://github.com/TestingResearchIllinois/idoft): repositories by the number
# of tests listed as victims of another test (OD-Vic), most first, 7 or more. Left out: the projects this repository
# had tried before (eppy, crom, pymq, flask-smorest, freezegun, pyradigm, odinweb, config-better, accessify, webssh),
# two that no longer exist (tukio, twice) and qer, the same code as req-compile.
LISTED = [
    ("cloudnetpy", "tukiains/cloudnetpy", "26f2607b8", 48),
    ("easypy", "weka-io/easypy", "9501c3ee0", 44),
    ("pykicad", "dvc94ch/pykicad", "cdebcaeb4", 28),
    ("flask-multi-redis", "max-k/flask-multi-redis", "fa781d359", 26),
    ("mythx-cli", "dmuhs/mythx-cli", "defc59e2a", 14),
    ("saga", "saga-vcs/saga", "7beaae883", 12),
    ("domain2idna", "PyFunceble/domain2idna", "39a1c4e1e", 12),
    ("tunacell", "LeBarbouze/tunacell", "837d57e1e", 11),
    ("req-compile", "sputt/req-compile", "c77e67779", 9),
    ("krllint", "d4nuu8/krllint", "2f9376cda", 9),
    ("h5nav", "clapeyre/h5nav", "1c866a508", 9),
    ("knack", "microsoft/knack", "dc7b7d857", 8),
    ("dynamic-conf", "jnoortheen/dynamic-conf", "42257f06a", 8),
    ("mdutils", "didix21/mdutils", "9cc2a5cfc", 8),
    ("coinbase-commerce-python", "coinbase/coinbase-commerce-python", "d306fc562", 8),
    ("py-autodoc", "heavenshell/py-autodoc", "001d5ff03", 7),
    ("ljson", "daknuett/ljson", "1d3dc1300", 7),
    ("python-httpproblem", "cbornet/python-httpproblem", "0b0813927", 7),
    ("plcx", "Cognexa/plcx", "2756c0ba7", 7),
]


def docker(*args: str, limit: int) -> tuple[int, str]:
    name = next((args[i + 1] for i, a in enumerate(args) if a == "--name"), None)
    try:
        r = subprocess.run(
            ["docker", "--context", "colima", *args], capture_output=True, text=True, timeout=limit
        )
    except subprocess.TimeoutExpired:
        if name:
            subprocess.run(["docker", "--context", "colima", "rm", "-f", name], capture_output=True)
        return 124, "the time limit was reached"
    return r.returncode, (r.stdout + r.stderr).strip()


def install(p: Project) -> str:
    """The same steps as for the first projects of the list. Returns what went wrong, or nothing."""
    steps = (
        f"set -e; git clone -q {p.url} /p; cd /p; git checkout -q {p.commit}; set +e; "
        "pip -q install 'pytest<8' pytest-random-order pytest-timeout mock; "
        f"for r in {FILES} {MORE}; do [ -f $r ] && pip -q install -r $r; done; pip -q install -e ."
    )
    box = f"shrug-u-{p.name}"
    docker("rm", "-f", box, limit=60)
    code, said = docker(
        "run", "--name", box, "--label", "shrug", "python:3.9", "bash", "-c", steps, limit=600
    )
    if code == 0:
        code, said = docker("commit", box, p.image, limit=300)
    docker("rm", "-f", box, limit=60)
    return "" if code == 0 else f"install: {said[-300:]}"


def record(p: Project) -> str:
    """One run in the suite's own order and 60 with shuffled files, no network. Returns what went wrong, or nothing."""
    name, out = f"shrug-u-{p.name}", HERE / "recordings" / f"{p.name}.jsonl"
    out.unlink(missing_ok=True)
    one = "python -m pytest -q --timeout 20 -p no:cacheprovider -p recp"
    script = (
        f"export PYTHONPATH=/p:/s REC_OUT=/out/{out.name}; REC_LABEL=default {one} 2>&1 | tail -3; "
        f"for i in $(seq 1 {RUNS}); do REC_LABEL=$i {one} --random-order-bucket=module --random-order-seed=$i >/dev/null 2>&1; done"
    )
    spike = HERE.parent / "evidence" / "spike"
    _, said = docker(
        "run", "--name", name, "--rm", "--label", "shrug", "--network", "none", "-v", f"{spike}:/s:ro",
        "-v", f"{out.parent}:/out", "-w", "/p", p.image, "bash", "-c", script, limit=1500,
    )  # fmt: skip
    rows = out.read_text("utf-8").splitlines() if out.exists() else []
    out.unlink(missing_ok=True)
    full = [r for r in rows if json.loads(r)["r"]]
    if len(full) < RUNS + 1:
        return f"recording: {len(full)} of {RUNS + 1} runs ran tests; {said[-300:]}"
    with gzip.open(HERE / "recordings" / f"{p.name}.jsonl.gz", "wt", encoding="utf-8") as f:
        f.write("\n".join(rows) + "\n")
    return ""


def tried(p: Project, victims: int) -> dict[str, object]:
    CASES[p.name] = p
    t0 = time.monotonic()
    told: dict[str, object] = {"project": p.name, "url": p.url, "commit": p.commit, "listed_victims": victims}
    wrong = install(p) or record(p)
    if wrong:
        return told | {"usable": False, "why": wrong, "seconds": round(time.monotonic() - t0)}
    pile = runs(p.name)
    ran: Counter[str] = Counter()
    broke: Counter[str] = Counter()
    for r in pile:
        for rows in r.workers.values():
            for test, failed in rows:
                ran[test] += 1
                broke[test] += bool(failed)
    now_and_then = {t for t in broke if 0 < broke[t] < ran[t]}
    hit = sum(any(f and t in now_and_then for rows in r.workers.values() for t, f in rows) for r in pile)
    told |= {
        "tests": len(ran),
        "fail_now_and_then": len(now_and_then),
        "fail_always": sum(0 < broke[t] == ran[t] for t in broke),
        "runs_with_such_a_failure": hit,
    }
    if hit < AT_LEAST:
        return told | {
            "usable": False,
            "why": f"such a failure in {hit} of {RUNS} runs, fewer than {AT_LEAST}",
            "seconds": round(time.monotonic() - t0),
        }
    v = judge(pile)
    todo = nominations(None, v, [], kept(p.name))[:3]
    told |= {"usable": True, "pool": v.state, "suspects": [asdict(s) for s in v.suspects], "proofs": []}
    os.environ.update(SHRUG_IMAGE=p.image, PYTEST_ADDOPTS=p.addopts)
    log: list[str] = []
    for condition, _ in todo:
        try:
            c = prove(clone(p), kept(p.name), pile, condition, on=p.commit, say=log.append)
        except CantReplay as e:
            told["proofs"].append({"suspect": condition.text, "state": f"no verdict: {e}"})  # type: ignore[attr-defined]
            continue
        told["proofs"].append(json.loads(c.dumps()) | {"suspect": condition.text})  # type: ignore[attr-defined]
        if c.state == "proven":
            break
    return told | {"log": log, "seconds": round(time.monotonic() - t0)}


if __name__ == "__main__":
    os.environ.setdefault("SHRUG_RUNNER", str(HERE.parent / "integrations" / "container-runner.sh"))
    os.environ.setdefault("SHRUG_DOCKER", "--context colima")
    done = [json.loads(x) for x in OUT.read_text("utf-8").splitlines()] if OUT.exists() else []
    seen, usable = {d["project"] for d in done}, sum(bool(d["usable"]) for d in done)
    for name, repo, commit, victims in LISTED:
        if usable >= WANTED:
            break
        if name in seen:
            continue
        project = Project(name, f"https://github.com/{repo}", commit, f"shrug-unseen-{name}")
        result = tried(project, victims)
        docker("rmi", "-f", project.image, limit=120)
        usable += bool(result["usable"])
        with OUT.open("a", encoding="utf-8") as f:
            f.write(json.dumps(result) + "\n")
        print(
            name,
            {k: result.get(k) for k in ("usable", "why", "pool", "runs_with_such_a_failure", "seconds")},
            flush=True,
        )
    sys.exit(0)
