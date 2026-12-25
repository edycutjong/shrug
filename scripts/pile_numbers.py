#!/usr/bin/env python3
"""How many runs until the pile names the cause, together and for each agent alone.

pile_numbers.py save <file> <agent> ...    reads these agents' runs back from Meko and keeps them in a file
pile_numbers.py count <file> <guilty file> [<draws>]     no network: the numbers, from that file
"""

import json
import random
import sys
from pathlib import Path

from shrug.card import seal, unseal
from shrug.engine.pile import Run, file_of, run_of
from shrug.engine.pool import by_name, judge
from shrug.meko import connect
from shrug.memory import harvest


def save(target: Path, agents: list[str]) -> None:
    with connect() as link:
        h = harvest(link)
        print(f"Read from {link.where}: {h}.")
    rows = []
    for run, card in sorted(h.cards.items(), key=lambda p: (p[1].started, p[0])):
        name = card.agent.rsplit(".", 1)[-1]
        if name in agents:
            conversation, message = h.where[run]
            where = {"run": run, "agent": name, "conversation": conversation, "message": message}
            rows.append({**where, "card": seal(card), "shrug": h.words.get(run)})
    target.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    print(f"{len(rows)} runs of {len({r['agent'] for r in rows})} agents kept in {target}")


def verdict(runs: list[Run], guilty: str) -> str:
    named = [t for s in judge(runs).suspects for t in s.tests]
    return "nothing" if not named else "right" if all(file_of(t) == guilty for t in named) else "wrong"


def count(source: Path, guilty: str, draws: int) -> None:
    rows = [json.loads(x) for x in source.read_text("utf-8").splitlines()]
    runs = [run_of(r["run"], unseal(r["card"])) for r in rows]
    failed = sum(bool(r.broke) for r in runs)
    print(f"{len(runs)} runs of {len({r['agent'] for r in rows})} agents, {failed} with a failure, "
          f"{len({t for r in runs for t in r.broke})} different tests failed.")  # fmt: skip
    print("\nEach agent alone, with all its own runs:")
    for a in sorted({r["agent"] for r in rows}):
        own = [run for run, r in zip(runs, rows, strict=True) if r["agent"] == a]
        print(
            f"  {a}: {len(own)} runs, {sum(bool(r.broke) for r in own)} failed: names {verdict(own, guilty)}"
        )
    print("\nTogether, in the order in which the runs were made:")
    said = [verdict(runs[:n], guilty) for n in range(1, len(runs) + 1)]
    first = next((n for n, s in enumerate(said, 1) if s == "right"), None)
    steady = next((n for n in range(1, len(said) + 1) if set(said[n - 1 :]) == {"right"}), None)
    print(f"  right for the first time after {first} runs, right from run {steady} on; "
          f"wrong after {[n for n, s in enumerate(said, 1) if s == 'wrong'] or 'no run'}")  # fmt: skip
    firsts = [r["agent"] for r in rows[: steady or 0]]
    print(
        f"  those {len(firsts)} runs are from: "
        + ", ".join(f"{a} {firsts.count(a)}" for a in sorted(set(firsts)))
    )
    most = max({r["agent"] for r in rows}, key=lambda a: sum(r["agent"] == a for r in rows))
    rest = [run for run, r in zip(runs, rows, strict=True) if r["agent"] != most]
    said = [verdict(rest[:n], guilty) for n in range(1, len(rest) + 1)]
    steady = next((n for n in range(1, len(said) + 1) if set(said[n - 1 :]) == {"right"}), None)
    print(f"  without {most}, the agent with the most runs: {len(rest)} runs, right from run {steady} on; "
          f"wrong after {[n for n, s in enumerate(said, 1) if s == 'wrong'] or 'no run'}")  # fmt: skip
    if draws:
        print(f"\nPiles of n runs drawn from these ({draws} draws, seed 1): the right file, a wrong name")
        rng = random.Random(1)
        for n in (8, 12, 16, 20, 30, 40, 60):
            if n < len(runs):
                got = [verdict(rng.sample(runs, n), guilty) for _ in range(draws)]
                print(f"  {n}: {got.count('right') / draws:.0%}, {got.count('wrong') / draws:.0%}")
    one = by_name(runs)
    print(f"\nSorted by test name, all runs: names {[s.name for s in one.suspects] or 'nothing'}")


if __name__ == "__main__":
    what, path, *rest = sys.argv[1:]
    if what == "save":
        save(Path(path), rest)
    else:
        count(Path(path), rest[0], int(rest[1]) if len(rest) > 1 else 0)
