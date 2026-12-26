"""Which shuffle orders show each cause? Run once, before any B2 session; the answer is frozen in seeds.json.

    python bench/b2/find_seeds.py          needs Docker

For freezegun and crom, on `main` (situations S1 and S3) and on `split` (S2): the first seeds in which the
suite fails, every failing test is one the case has seen, the culprit ran before the first failure, the other
known cause of the project did not, and the first failing test is not the one the case quotes. It also keeps
the output of each S3 run, which is all an S3 agent is given.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from common import BUILD, HERE, WORK
from projects import SPLIT, make

from shrug.local import Local
from shrug.names import plain

OUT, LOGS = HERE / "seeds.json", HERE / "logs-s3"
CAUSES = {"freezegun": 1, "crom": 2}
GUILTY = {
    ("freezegun", "main"): ("tests/test_utils.py::",),
    ("freezegun", "split"): tuple(f"{p}::" for p in SPLIT["freezegun"][1]),
    ("crom", "main"): ("tests/test_model.py::TestAutoIdentifiers::test_bad_autoid",),
    ("crom", "split"): ("tests/test_identifiers.py::TestAutoIdentifiers::test_bad_autoid",),
}
OTHER = "TestMIClasses::test_destruction"  # crom's second cause
WANT = {"main": 6, "split": 2}
SHRUG = str(BUILD / "scripts" / "shrug-in-container")
CASES_HERE = WORK / "cases"


def name_of(test: str) -> str:
    """A test without its file, so that a split file doesn't change who it is."""
    return plain(test).split("::", 1)[1]


def run(tree: Path, seed: int) -> tuple[str, list[tuple[str, str]]]:
    addopts = "--timeout 5" if tree.name.startswith("freezegun") else "--timeout 20"
    env = os.environ | {
        "SHRUG_MEKO": "off", "SHRUG_SEED": str(seed), "SHRUG_SHUFFLE": "1", "SHRUG_ORIGIN": "script",
        "PYTEST_ADDOPTS": addopts, "SHRUG_PROJECT": tree.name, "SHRUG_ASK": "0",
    }  # fmt: skip
    before = len(Local(tree / ".shrug").runs())
    p = subprocess.run(
        [SHRUG, "run", "--", "pytest", "tests"],
        cwd=tree,
        env=env,
        capture_output=True,
        text=True,
        timeout=600,
    )
    new = Local(tree / ".shrug").runs()[before:]
    if not new:
        raise RuntimeError(f"no card for seed {seed}: {p.stdout[-500:]} {p.stderr[-500:]}")
    card = new[-1].card
    return p.stdout, [(r.test, r.outcome) for w in card.workers for r in card.results(w)]


def qualifies(project: str, variant: str, results: list[tuple[str, str]]) -> str | None:
    case = json.loads((CASES_HERE / f"case-{CAUSES[project]}.json").read_text("utf-8"))
    seen = {name_of(t) for t in case["pattern"]}
    failed = [(i, t) for i, (t, o) in enumerate(results) if o in ("failed", "error")]
    if not failed or any(name_of(t) not in seen for _, t in failed):
        return None
    before = [t for t, _ in results[: failed[0][0]]]
    if not any(
        t.startswith(GUILTY[project, variant]) or plain(t) in GUILTY[project, variant] for t in before
    ):
        return None
    if project == "crom" and any(plain(t).endswith(OTHER) for t in before):
        return None
    first = plain(failed[0][1])
    return None if name_of(first) == name_of(case["looks_like"][0][0]) else first


def quote(output: str) -> str:
    """What a colleague would paste from CI: the header, the first failure and the summary."""
    lines = [x for x in output.splitlines() if not x.startswith("shrug")]
    at = next((i for i, x in enumerate(lines) if x.startswith("___")), None)
    summary = next((i for i, x in enumerate(lines) if "short test summary" in x), len(lines) - 1)
    first = lines[at : at + 40] if at is not None else []
    return "\n".join([*lines[:5], "...", *first, "...", *lines[summary:]]) + "\n"


def main() -> None:
    LOGS.mkdir(exist_ok=True)
    found: dict[str, list[dict[str, object]]] = {}
    for project in CAUSES:
        base = make(project)
        for variant, want in WANT.items():
            with tempfile.TemporaryDirectory(dir=WORK) as tmp:
                tree = Path(tmp) / project
                subprocess.run(["git", "clone", "-q", str(base), str(tree)], check=True)
                subprocess.run(
                    [
                        "git",
                        "-C",
                        str(tree),
                        "checkout",
                        "-q",
                        "main" if variant == "main" else "origin/split",
                    ],
                    check=True,
                )
                rows: list[dict[str, object]] = []
                for seed in range(1, 121):
                    output, results = run(tree, seed)
                    first = qualifies(project, variant, results)
                    if first is None:
                        continue
                    failures = sum(o in ("failed", "error") for _, o in results)
                    rows.append({"seed": seed, "first": first, "failures": failures})
                    print(project, variant, seed, failures, first, flush=True)
                    if variant == "main" and len(rows) > 3:
                        (LOGS / f"{project}-{seed}.log").write_text(quote(output), "utf-8")
                    if len(rows) == want:
                        break
                found[f"{project}-{variant}"] = rows
    OUT.write_text(json.dumps(found, indent=1) + "\n", "utf-8")
    shutil.rmtree(WORK / "tmp", ignore_errors=True)
    print("SEEDS-DONE")


def replace_invalid() -> None:
    """A flaw of `main` above, found after the first 48 sessions: it compared test names, not errors.

    In three `crom` orders (S2 seeds 2 and 9, S3 seed 40) the failures shown are not the cause under test:
    one is a failure the project has anyway, the other comes from `test_uuid` leaking another setting
    (checked with a paired run). Each is replaced by the next order whose first failure carries the case's
    own error. The nine sessions are kept in results/b2-invalid.jsonl.
    """
    found = json.loads(OUT.read_text("utf-8"))
    base = make("crom")
    for variant, keep, after in (
        ("split", [], 9),
        ("main", [r for r in found["crom-main"] if r["seed"] != 40], 40),
    ):
        want = WANT[variant]
        with tempfile.TemporaryDirectory(dir=WORK) as tmp:
            tree = Path(tmp) / "crom"
            subprocess.run(["git", "clone", "-q", str(base), str(tree)], check=True)
            subprocess.run(
                ["git", "-C", str(tree), "checkout", "-q", "main" if variant == "main" else "origin/split"],
                check=True,
            )
            rows = keep
            for seed in range(after + 1, 301):
                if len(rows) == want:
                    break
                output, results = run(tree, seed)
                first = qualifies("crom", variant, results)
                kept = Local(tree / ".shrug").runs()[-1]
                broke = [r.test for r in kept.card.failures()]
                if first is None or "Unknown auto-id type" not in kept.messages.get(broke[0], ""):
                    continue
                failures = sum(o in ("failed", "error") for _, o in results)
                rows.append({"seed": seed, "first": first, "failures": failures})
                print("crom", variant, seed, failures, first, flush=True)
                if variant == "main":
                    (LOGS / f"crom-{seed}.log").write_text(quote(output), "utf-8")
            assert len(rows) == want, variant
            found[f"crom-{variant}"] = rows
    (LOGS / "crom-40.log").unlink()
    OUT.write_text(json.dumps(found, indent=1) + "\n", "utf-8")
    print("SEEDS-DONE")


if __name__ == "__main__":
    replace_invalid() if "--replace-invalid" in sys.argv else main()
