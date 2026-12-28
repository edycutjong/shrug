"""Counts for the pages, read from files that are already here. Writes evidence/p4b/*.json, prints them.

uv run python scripts/evidence_p4b.py
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "evidence" / "p4b"
P1B = ROOT / "evidence" / "p1b"
CHAINS = [ROOT / "evidence" / "spike" / "chains-freezegun.log", OUT / "logs" / "chains-two.log"]

# The rows of the IDoFT list (https://github.com/TestingResearchIllinois/idoft, py-data.csv) for
# https://github.com/spulec/freezegun with the category OD-Vic: a test that another test can break.
# All found there at commit b46da782a7a051081fd51577749cfc0074db0cc6. The list names no cause.
IDOFT = [
    "tests/test_class_import.py::test_can_ignore_email_module",
    "tests/test_class_import.py::test_fake_uses_real_when_ignored",
    "tests/test_class_import.py::test_import_after_start",
    "tests/test_datetimes.py::test_context_manager",
    "tests/test_datetimes.py::test_min_and_max",
    "tests/test_datetimes.py::test_nested_context_manager",
    "tests/test_datetimes.py::test_nested_context_manager_with_tz_offsets",
    "tests/test_datetimes.py::test_simple_api",
    "tests/test_datetimes.py::test_time_localtime",
    "tests/test_datetimes.py::test_time_ns",
    "tests/test_errors.py::test_ignore_errors_in_start[ImportError]",
    "tests/test_errors.py::test_ignore_errors_in_start[TypeError]",
    "tests/test_uuid.py::test_uuid1_future",
    "tests/test_warnings.py::test_ignore_warnings_in_start",
    "tests/test_warnings.py::test_ignore_warnings_in_stop",
]


def lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text("utf-8").splitlines()]


def plain(test: str) -> str:
    return test.split("[")[0]


def listed() -> dict:
    """How many of the tests on the research list failed here too, and what made them fail."""
    pattern = json.loads((P1B / "case-1.json").read_text("utf-8"))["pattern"]
    first = "tests/test_datetimes.py::test_min_and_max"
    case = {plain(t) for t, needs in pattern.items() if needs == [first]} | {plain(first)}
    pile = json.loads((ROOT / "web" / "data" / "pile.json").read_text("utf-8"))["runs"]
    failed = {t for r in pile for t in r["fails"]}
    # "test | with 5/5 | without 0/5 | what ran": the same runs with the guilty file and without it
    chains = [
        x.split(" | ") for log in CHAINS for x in log.read_text("utf-8").splitlines() if " | with " in x
    ]
    paired = {t: ran.split() for t, w, wo, ran in chains if (w, wo) == ("with 5/5", "without 0/5")}
    return {
        "listed": len(IDOFT),
        "failed_in_our_runs": sum(t in failed for t in IDOFT),
        "explained_by_case_1": sum(plain(t) in case for t in IDOFT),
        "needs_only_the_file_itself": [t for t in IDOFT if paired.get(t) == ["tests/test_utils.py", t]],
        "trace_back_to_the_same_file": sum(t in paired for t in IDOFT),
        "failed_here_with_variants": len(failed),
        "failed_here_variants_counted_once": len({plain(t) for t in failed}),
    }


def answers() -> dict:
    """How long Shrug took to answer in the recorded sessions that had Meko Cloud and an approved cause."""
    approved = ["t1a", "t2a", "t2a-fix-1", "ticket1-2", "ticket2-2", "ticket2-2-fix-1"]
    rows = []
    for path in sorted((P1B / "sessions").glob("*.answers.jsonl")):
        name = path.name.removesuffix(".answers.jsonl")
        if name in approved or name.endswith("-on"):
            rows += [(name, a["state"], a["seconds"]) for a in lines(path)]
    told = sorted(s for _, state, s in rows if state == "known")
    return {
        "answers": len(rows),
        "named_the_cause": len(told),
        "median_seconds": statistics.median(told),
        "slowest_seconds": told[-1],
        "too_late": [f"{n}: gave up after {s:g} s" for n, state, s in rows if state != "known"],
    }


def searches() -> dict:
    """The search behind that answer, on Meko Cloud, from the log of our own calls."""
    ms = sorted(
        c["ms"]
        for c in lines(ROOT / "evidence" / "meko-calls.jsonl")
        if c["tool"] == "knowledgebase_search" and c["ok"] and c["where"].startswith("Meko Cloud")
    )
    return {
        "calls": len(ms),
        "median_ms": statistics.median(ms),
        "p95_ms": ms[int(0.95 * len(ms))],
        "max_ms": ms[-1],
    }


def versions() -> list[dict]:
    """Each version of case 1 on Meko Cloud, and what had just been done to the case."""
    found, last = [], ""
    for c in lines(ROOT / "evidence" / "meko-calls.jsonl"):
        if not c["where"].startswith("Meko Cloud"):
            continue
        if "withdraw the shared entry" in c["purpose"]:
            last = "withdrawn"
        if c["tool"] == "artifact_put" and c["purpose"].startswith("store case 1 version"):
            number = int(c["purpose"].rsplit(" ", 1)[1])
            what = "proven" if number == 1 else last or "approved"
            found.append({"version": number, "what": what, "at": c["time"], "hash": c["ids"]["content_hash"]})
            last = ""
    # the builder's own approval ran without our call log: those versions come from Meko's list of artifacts
    listed = json.loads((OUT / "case-1-in-meko.json").read_text("utf-8"))["artifacts"]
    assert all(a["content_hash"] == f["hash"] for a in listed for f in found if a["version"] == f["version"])
    for a in listed[len(found) :]:
        what = "withdrawn" if found[-1]["what"] == "approved" else "approved"
        at = a["created_at"].replace("Z", "+00:00")
        found.append({"version": a["version"], "what": what, "at": at, "hash": a["content_hash"]})
    return found


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, made in {
        "idoft": listed(), "answer-times": {"answers": answers(), "searches": searches()},
        "case-versions": versions(),
    }.items():  # fmt: skip
        (OUT / f"{name}.json").write_text(json.dumps(made, indent=1) + "\n", "utf-8")
        print(name, json.dumps(made)[:900])
