"""Writes web/data/pile.json: what the map on the site shows, computed by the engine from the recorded runs.

    python web/scripts/make_data.py          from build/, with the project's virtual environment

Input: evidence/p1b/pile.jsonl (the 82 runs of 12 agents, as Meko Cloud gave them back) and
evidence/p1b/case-1.json. Nothing on the page is typed by hand: for every size of the pile the engine
judges the first n runs, in the order in which they were made. No network.
"""

# ruff: noqa: E501  (long table rows and prose, kept whole)

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from shrug.card import unseal
from shrug.engine.pile import prepare, run_of, victims
from shrug.engine.pool import Table, judge, look

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "evidence" / "p1b"
OUT = ROOT / "web" / "data" / "pile.json"
# the phrase search also picks up sentences that wave nothing away; which ones was decided by reading them
FILE = "tests/test_utils.py"  # the file the case names
ASIDE = json.loads((EVIDENCE / "read-by-hand.json").read_text("utf-8"))


def not_after(card, file: str) -> list[str]:
    """The failed tests of a run that did not come after a test of this file, on the same worker."""
    found = set()
    for worker in card.workers:
        after = False
        for result in card.results(worker):
            own = result.test.startswith(file)
            after = after or own
            if result.broke and (own or not after):
                found.add(result.test)
    return sorted(found)


def load() -> list[dict]:
    found = []
    for line in (EVIDENCE / "pile.jsonl").read_text("utf-8").splitlines():
        row = json.loads(line)
        card = unseal(row["card"])
        source, words = row["shrug"] or (None, "")
        found.append(
            {
                "run": row["run"],
                "agent": row["agent"],
                "tool": card.tool,
                "started": card.started,
                "source": source,
                "words": words,
                "aside": ASIDE.get(row["run"][:12], ""),
                "fails": sorted({r.test for r in card.results("main") if r.broke})
                if "main" in card.workers
                else sorted({r.test for w in card.workers for r in card.results(w) if r.broke}),
                "other": not_after(card, FILE),
                "card": card,
            }
        )
    return sorted(found, key=lambda r: (r["started"], r["run"]))


def size(n: int) -> dict:
    rows = load()[:n]
    runs = [run_of(r["run"], r["card"]) for r in rows]
    verdict = judge(runs)
    pile, barred = prepare(runs)
    failing = victims(pile)
    by_name: dict[str, str] = {}
    for test in failing:
        state, found, _, _ = look(Table(pile, [test], no_candidates=barred), len(failing), False)
        if state == "suspect" and found:
            by_name[test] = found[0].name
    return {
        "state": verdict.state,
        "suspects": [s.name for s in verdict.suspects],
        "failures": sum(len(r["fails"]) for r in rows),
        "tests": len({t for r in rows for t in r["fails"]}),
        # without counting each variant of a test on its own
        "names": len({t.split("[")[0] for r in rows for t in r["fails"]}),
        "after": sum(len(r["fails"]) - len(r["other"]) for r in rows),
        "byName": by_name,
    }


def own(rows: list[dict]) -> None:
    """For each run: what its agent would have known by then from its own runs only, without the pool."""
    mine: dict[str, list] = {}
    for r in rows:
        runs = mine.setdefault(r["agent"], [])
        runs.append(run_of(r["run"], r["card"]))
        r["own"] = [s.name for s in judge(runs).suspects]


def main() -> None:
    rows = load()
    own(rows)
    with ProcessPoolExecutor(6) as pool:
        sizes = list(pool.map(size, range(1, len(rows) + 1)))
    houses: dict[str, set[str]] = {}
    for r in rows:
        for w in r["card"].workers:
            for result in r["card"].results(w):
                houses.setdefault(result.test.split("::")[0], set()).add(result.test)
    OUT.parent.mkdir(exist_ok=True)
    data = {
        "houses": {f: len(t) for f, t in sorted(houses.items())},
        "runs": [{k: v for k, v in r.items() if k != "card"} for r in rows],
        "sizes": sizes,
    }
    OUT.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n", "utf-8")
    named = next((i + 1 for i, s in enumerate(sizes) if s["suspects"]), None)
    print(
        f"{len(rows)} runs, {sizes[-1]['failures']} failures in {sizes[-1]['tests']} tests; first name at {named}"
    )


if __name__ == "__main__":
    main()
