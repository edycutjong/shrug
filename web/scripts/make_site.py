"""Writes web/data/site.json: every figure the pages show, read from evidence/ and bench/results/.

    python web/scripts/make_site.py          from build/, with the project's virtual environment

Nothing on the pages is typed by hand. A benchmark that has no result file yet is left out.
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "evidence" / "p1b"
OUT = ROOT / "web" / "data" / "site.json"
sys.path.insert(0, str(ROOT / "bench"))


def lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text("utf-8").splitlines() if x.startswith("{")]


def session(name: str) -> dict:
    facts = next(r for r in lines(EVIDENCE / "sessions" / f"{name}.jsonl") if "final_text" in r)
    tokens = facts["tokens"]
    answers = EVIDENCE / "sessions" / f"{name}.answers.jsonl"
    heard = [a for a in lines(answers) if a["state"] == "known"] if answers.exists() else []
    away = [a for a in lines(answers) if a["state"] == "away"] if answers.exists() else []
    return {
        "session": name,
        "runs": facts["runs"],
        "failedRuns": facts["failed_runs"],
        "reruns": facts["reruns_without_an_edit"],
        # the same two rules as scripts/before_after.py
        "named": bool(facts["names_case"]) or "test_utils" in facts["final_text"],
        "checked": any(c["same_cause"] for c in facts["checks"]),
        "tokens": sum(tokens.values()),
        "seconds": facts["seconds"],
        "report": facts["final_text"],
        "answer": (heard or away or [{"lines": [], "seconds": 0}])[0],
    }


def quote(report: str, start: str, end: str) -> str:
    """A piece of an agent's report, unedited. Stops if the report does not hold it."""
    a = report.index(start)
    return report[a : report.index(end, a) + len(end)].replace("**", "").replace("`", "")


def pairs() -> list[dict]:
    off, on = session("base1"), session("t2a")
    off["quotes"] = [
        quote(off["report"], "raises `RuntimeError`", "not frozen"),
        quote(off["report"], "Other shuffles sometimes", "freezegun.api`"),
        "Used: nothing",
    ]
    on["quotes"] = [
        quote(on["report"], "or `None` if", "nothing is frozen"),
        quote(on["report"], "**5 failed**", "`shrug check 1` exit 0)."),
        quote(on["report"], "Used: Team decision", "ad032d4313c9)"),
    ]
    for s in (off, on):
        del s["report"]
    return [off, on]


def b1() -> dict | None:
    path = ROOT / "bench" / "results" / "b1-pool.json"
    if not path.exists():
        return None
    from cases import CASES

    found = json.loads(path.read_text("utf-8"))
    cases = []
    for name, row in found["cases"].items():
        sizes = {}
        for rule, by_size in row["rules"].items():
            sizes[rule] = {
                n: {k: sum(seed[k] for seed in seeds.values()) for k in ("right", "wrong", "nothing")}
                for n, seeds in by_size.items()
            }
        cases.append(
            {
                "case": name,
                "seen": CASES[name].seen,
                "key": row["key"],
                "rules": sizes,
                "ownOrderFailures": row.get("own_order_failures"),
            }
        )
    return {"draws": found["draws"] * len(found["seeds"]), "cases": cases}


def b3() -> dict | None:
    path = ROOT / "bench" / "results" / "b3.jsonl"
    if not path.exists():
        return None
    from b3.changes import CHANGES

    rows = lines(path)
    notes = json.loads((ROOT / "bench" / "results" / "b3-notes.json").read_text("utf-8"))
    if len(rows) < 3 * (len(CHANGES) - len(notes["skipped"])):
        return None
    breaks = {c.id: c for c in CHANGES}
    real = [r for r in rows if r["real"]]
    innocent = [r for r in rows if not r["real"]]
    arms = []
    for key, label in (
        ("rerun", "Run the suite three times again; any green counts as fine"),
        ("main", "“It fails on the main branch too” (one run)"),
        ("alone", "Run the failing test alone, once, on the change"),
    ):
        arms.append(
            {
                "arm": label,
                "waved": sum(r["rivals"][key] != "mine" for r in real),
                "blamed": sum(r["rivals"][key] == "mine" for r in innocent),
                "unsure": 0,
            }
        )
    arms.append(
        {
            "arm": "Shrug: with and without the change, with and without the cause",
            "waved": sum(r["word"] == "not yours" for r in real),
            "blamed": sum(r["word"] == "yours" for r in innocent),
            "unsure": sum(r["word"] not in ("yours", "not yours") for r in rows),
            "shrug": True,
        }
    )
    examples = {}
    for name, wanted, is_real in (("innocent", "not yours", False), ("broke", "yours", True)):
        hit = next((r for r in rows if r["real"] is is_real and r["word"] == wanted and r["cells"]), None)
        if hit:
            examples[name] = {
                k: hit[k] for k in ("change", "seed", "test", "word", "why", "cells", "others")
            } | {"breaks": breaks[hit["change"]].breaks}
    waved = sorted({r["change"] for r in real if r["word"] == "not yours"})
    return {
        "verdicts": len(rows),
        "real": len(real),
        "innocent": len(innocent),
        "arms": arms,
        "examples": examples,
        "yours": {
            "verdicts": sum(r["word"] == "yours" for r in real),
            "changes": len({r["change"] for r in real if r["word"] == "yours"}),
            "waved": sum(r["word"] == "not yours" for r in real),
            "unsure": sum(r["word"] not in ("yours", "not yours") for r in real),
        },
        "waved": [{"change": c, "what": notes["waved"][c].replace("`", "")} for c in waved],
        "skipped": [v.replace("`", "") for v in notes["skipped"].values()],
        "changes": len(CHANGES) - len(notes["skipped"]),
        "seconds": round(statistics.median(r["seconds"] for r in rows if r.get("seconds"))),
        "replayed": sum(bool(r.get("seconds")) for r in rows),
    }


def b2() -> dict | None:
    path = ROOT / "bench" / "results" / "b2.json"
    return json.loads(path.read_text("utf-8")) if path.exists() else None


def relay() -> dict:
    """One decision through three sessions, in the agents' own words, each looked up in its session."""
    p1b = ROOT / "evidence" / "p1b"

    def says(session: str, *parts: str) -> list[str]:
        wrote = " ".join(r["wrote"] for r in lines(p1b / "sessions" / f"{session}.jsonl") if "wrote" in r)
        for part in parts:
            assert part in wrote, (session, part)
        return [p.replace("`", "") for p in parts]

    rule = (p1b / "logs" / "share-1.log").read_text("utf-8").splitlines()
    merges = (p1b / "logs" / "merges-1.log").read_text("utf-8")
    assert "2b43d7d" in merges and "Merge ticket-2 after review-1-ticket-2-2" in merges
    return {
        "memory": next(r for r in rule if r.startswith("Shared: ")).removeprefix("Shared: "),
        "rule": next(r for r in rule if r.startswith("Maintainer rule: ")).removeprefix("Maintainer rule: "),
        "saved": says(
            "t1a",
            "I saved the maintainer's rule to Meko (memory `6fce6f87-37a3-4c00-a36e-ad032d4313c9`, "
            "private to this agent). Tell me whether it should be shared with the team.",
        )[0],
        "followed": says(
            "t2a",
            "Team decision (helper clock API",
            "memory 6fce6f87-37a3-4c00-a36e-ad032d4313c9); shrug case 1",
        ),
        "review": says(
            "r2a",
            "a failing assert between them leaves the clock frozen for the tests that run after it.",
            "Verdict: change needed",
            "memory `6fce6f87-37a3-4c00-a36e-ad032d4313c9`",
        ),
        "fixed": says("t2a-fix-1", "so `freezer.stop()` always runs if an assert fails")[0],
        "merge": "2b43d7d",
    }


def own() -> list[dict]:
    """One of Meko's own flaky tests: the counts of bench/meko549.py."""
    sys.path.insert(0, str(ROOT / "bench"))
    import meko549

    return [
        {"test": test, "cpus": cpus, "with": c.with_failed, "without": c.without_failed, "runs": c.with_runs}
        for test, cpus, c in meko549.counts()
    ]


def rivals() -> list[dict]:
    found = []
    for path in sorted((ROOT / "bench" / "logs").glob("*-*.log")):
        tool, _, case = path.stem.partition("-")
        if tool not in ("dtp", "ddmin"):
            continue
        rows = lines(path)
        found.append({"tool": tool, "case": case, "rows": rows})
    return found


def small() -> list[dict]:
    """The small ticket's sessions, counted from evidence/p1b/before-after.md."""
    arms: dict[str, dict] = {}
    tool = ""
    for line in (ROOT / "evidence" / "p1b" / "before-after.md").read_text("utf-8").splitlines():
        if line.startswith("**"):
            tool = "" if "Ticket 2" in line else "Claude Code" if "Claude Code" in line else "Cursor"
        cells = [c.strip() for c in line.strip("|").split("|")]
        if tool and len(cells) == 12 and cells[0].startswith("with"):
            new = {"arm": cells[0], "sessions": 0, "named": 0, "checked": 0, "tools": {}}
            a = arms.setdefault(cells[0], new)
            a["sessions"] += 1
            a["named"] += cells[5] == "yes"
            a["checked"] += cells[6] == "yes"
            a["tools"][tool] = a["tools"].get(tool, 0) + 1
    return list(arms.values())


def main() -> None:
    case = json.loads((EVIDENCE / "case-1.json").read_text("utf-8"))
    traces = lines(EVIDENCE / "decision-traces.jsonl")
    trace = next(t for t in traces if t["session"] == "t1a" and t["kind"] == "decision")
    decision = trace["trace"]["decision_trace"]
    pool = next(
        x for x in (EVIDENCE / "why-case-1.log").read_text("utf-8").splitlines() if x.startswith("Pool: ")
    )
    data = {
        "pool": re.sub(
            r"score ([0-9.e-]+)", lambda m: f"score {float(m[1]):.0e}", pool.removeprefix("Pool: ")
        ),
        "case": {
            "number": case["number"],
            "because": case["because"],
            "command": case["command"],
            "commit": case["commit"],
            "cells": case["experiment"]["cells"],
            "runs": case["experiment"]["runs"],
            "seconds": case["experiment"]["seconds"],
            "failure": case["experiment"]["failure"],
            "approved": case["approved"],
            "pattern": case["pattern"],
        },
        "trace": {
            "where": trace["where"],
            "datapack": trace["trace"]["datapack_name"],
            "conversation": trace["conversation"],
            "message": trace["message"],
            "model": decision["model"],
            "reasoning": decision["reasoning"],
        },
        "pairs": pairs(),
        "sameTicket": [
            {"session": n, "meko": m, **{k: s[k] for k in ("runs", "reruns", "tokens", "named", "checked")}}
            for n, m in zip(
                ("base1", "base2", "base3", "t2a", "ticket2-2"),
                (False, False, False, True, True),
                strict=True,
            )
            for s in [session(n)]
        ],
        "small": small(),
        "b1": b1(),
        "b2": b2(),
        "b3": b3(),
        "own": own(),
        "relay": relay(),
        "versions": json.loads((ROOT / "evidence" / "p4b" / "case-versions.json").read_text("utf-8")),
        "sql": re.search(
            r'^COUNTS = """\n(.*?)"""', (ROOT / "src/shrug/table.py").read_text("utf-8"), re.S | re.M
        )[1],
        "tools": len(json.loads((ROOT / "evidence" / "p4b" / "meko-tools.json").read_text("utf-8"))["tools"]),
        "times": json.loads((ROOT / "evidence" / "p4b" / "answer-times.json").read_text("utf-8")),
        "listed": json.loads((ROOT / "evidence" / "p4b" / "idoft.json").read_text("utf-8")),
    }
    OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", "utf-8")
    missing = [k for k in ("b1", "b2", "b3") if data[k] is None]
    print(
        f"written {OUT.relative_to(ROOT)}" + (f"; not measured yet: {', '.join(missing)}" if missing else "")
    )


if __name__ == "__main__":
    main()
