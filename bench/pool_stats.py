"""B1, the statistical arms: how often piles of n recorded runs name the guilty test.

    python bench/pool_stats.py [draws]        no network, no Docker; about ten minutes on 8 cores

Piles of n runs are drawn without replacement from each case's 60 recorded shuffled runs, 300 draws for
each of the seeds 1, 2 and 3. A pile is *right* if every test it names is part of a cause that the
paired experiment proved (results/b1-prove/), *wrong* if it names anything else, and *nothing* if it
names no test. The same 900 piles go to both rules: pooled by cause (Shrug), and one failing test at a
time (the list by name). An agent that pays for n runs itself has the same numbers as a pool of n: the
arithmetic is the same.
"""

from __future__ import annotations

import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor

from cases import CASES, HERE, kept, runs

from shrug.engine.pool import by_name, judge
from shrug.names import covered

SIZES = (3, 6, 8, 10, 12, 14, 16, 20, 25, 30)
SEEDS = (1, 2, 3)
RULES = {"cause": judge, "name": by_name}
OUT = HERE / "results" / "b1-pool.json"


def answer_key(case: str) -> list[str]:
    path = HERE / "results" / "b1-prove" / f"{case}.json"
    proven = json.loads(path.read_text("utf-8"))["cases"] if path.exists() else []
    return sorted({n for c in proven if c["state"] == "proven" for n in c["condition"]["names"]})


def verdict(rule: str, pile: list, guilty: list[str]) -> str:
    named = [s for s in RULES[rule](pile).suspects]
    if not any(s.tests for s in named):
        return "nothing"
    good = all(any(covered(t, guilty) for t in s.tests) for s in named if s.tests)
    return "right" if good else "wrong"


def one(job: tuple[str, str, int, int, int]) -> tuple[str, str, int, int, dict[str, int]]:
    case, rule, size, seed, draws = job
    pile, guilty = runs(case), answer_key(case)
    rng = random.Random(seed * 1000 + size)
    got = {"right": 0, "wrong": 0, "nothing": 0}
    for _ in range(draws):
        got[verdict(rule, rng.sample(pile, size), guilty)] += 1
    return case, rule, size, seed, got


def main(draws: int) -> None:
    cases = [c for c in CASES if answer_key(c)]
    jobs = [(c, r, n, s, draws) for c in cases for r in RULES for n in SIZES for s in SEEDS]
    table: dict = {c: {"key": answer_key(c), "rules": {r: {} for r in RULES}} for c in cases}
    with ProcessPoolExecutor(8) as pool:
        for done, (case, rule, size, seed, got) in enumerate(pool.map(one, jobs), 1):
            table[case]["rules"][rule].setdefault(str(size), {})[str(seed)] = got
            if done % 30 == 0:
                print(f"{done} of {len(jobs)}", flush=True)
    for c in cases:
        own = kept(c, default_order=True)
        table[c]["own_order_failures"] = len(own[0].card.failures()) if own else None
    OUT.write_text(json.dumps({"draws": draws, "seeds": SEEDS, "cases": table}, indent=1) + "\n", "utf-8")
    print(f"written {OUT.relative_to(HERE.parent)}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 300)
