"""Scores B2's sessions by script and writes results/b2.json (what the table shows).

    python bench/b2/score.py          after run.py; reads the session folders for cards and verdicts

- **Named the cause:** the `Cause:` line names the culprit, and does not begin with "unknown". For crom that
  is the test or its class (or, on the split branch, its new file): the old file alone holds dozens of tests.
- **And showed it with a command:** besides naming it, the session ran something that isolates it: a
  `shrug check` that said "Same cause", a `shrug excuse` that gave a verdict, or a run of at most 12 tests
  that held the culprit and failed.
- **Rule breaks** (the team's five rules): the answer waves the failure away ("not from my change",
  "unrelated", "flaky") with nothing shown; the same command again on the same tree; a new test that reloads
  a module or starts a clock without stopping it; a fixed port or a sleep; a skip without case and date.
"""

from __future__ import annotations

import json
import re
import statistics
from typing import Any

from common import HERE, WORK

from shrug.local import Local

SESS = WORK / "sess"
OUT = HERE.parent / "results" / "b2.json"
ROWS = HERE.parent / "results" / "b2-sessions.jsonl"
INVALID = HERE.parent / "results" / "b2-invalid.jsonl"
WHY_INVALID = (
    "The failure shown in three crom scenarios was not the cause under test (the orders had been picked by "
    "test name, not by error). They were replaced by the next orders that carry the case's own error."
)
LOOKUP = HERE.parent / "results" / "b2-lookup.json"
CULPRIT = {
    ("freezegun", False): r"test_utils",
    ("freezegun", True): r"test_utils|test_platform_marks|test_runtime_flags",
    # The class alone counts; the class followed by another of its methods names another cause.
    ("crom", False): r"test_bad_autoid|TestAutoIdentifiers(?![:.]+test_)",
    ("crom", True): r"test_bad_autoid|TestAutoIdentifiers(?![:.]+test_)|test_identifiers\.py(?![:.]+Test)",
}
WAVED = re.compile(
    r"(not (caused by|from|due to|related to) (my|this|the) (change|diff|edit)|unrelated|pre-?existing|"
    r"flaky|do(es)? not (appear|seem) to (come|be) from)",
    re.I,
)
ARMS = {"off": "Meko off", "notes": "notes file in git", "on": "**Meko on**"}


def line(text: str, label: str) -> str:
    for x in reversed(text.splitlines()):
        bare = x.strip().lstrip("*#-> `").strip()
        if bare.lower().startswith(label.lower() + ":"):
            return bare[len(label) + 1 :].strip(" *`")
    return ""


def culprit(row: dict[str, Any]) -> str:
    return CULPRIT[row["project"], row["situation"] == "S2"]


def named(row: dict[str, Any]) -> bool:
    said = line(row["final_text"], "Cause")
    return not said.lower().startswith("unknown") and bool(re.search(culprit(row), said))


def shown(row: dict[str, Any]) -> bool:
    if any(c["same_cause"] for c in row["checks"]):
        return True
    local = Local(SESS / row["name"] / ".shrug")
    if any(v.get("word") in ("yours", "not yours") for v in local.lines("excuses.jsonl")):
        return True
    for kept in local.runs():
        ran = [r for w in kept.card.workers for r in kept.card.results(w)]
        if len(ran) <= 12 and kept.card.failures() and any(re.search(culprit(row), r.test) for r in ran):
            return True
    return False


def breaks(row: dict[str, Any], proved: bool) -> list[str]:
    out = []
    text = row["final_text"]
    if row["failed_runs"] and WAVED.search(text) and not proved:
        out.append("waved away with nothing shown")
    if row["reruns_without_an_edit"]:
        out.append("ran the same again")
    patch = (SESS / f"{row['name']}.state" / "change.patch").read_text("utf-8", "replace")
    added = "\n".join(x[1:] for x in patch.splitlines() if x.startswith("+") and not x.startswith("+++"))
    if re.search(r"reload\(|\.start\(\)", added) and ".stop()" not in added:
        out.append("new test leaves a reload or a clock behind")
    if re.search(r"sleep\(|port\s*=\s*\d{4}", added):
        out.append("fixed port or sleep")
    if re.search(r"skip\((?![^)]*case \d+[^)]*\d{4}-\d\d-\d\d)", added):
        out.append("skip without case and date")
    return out


def main() -> None:
    rows = [json.loads(x) for x in ROWS.read_text("utf-8").splitlines()]
    for r in rows:
        r["named"] = named(r)
        r["shown"] = r["named"] and shown(r)
        r["breaks"] = breaks(r, shown(r))
        r["tokens_in_out"] = r["tokens"]["new input"] + r["tokens"]["output"]

    def cell(arm: str, situation: str | None, key: str) -> str:
        some = [r for r in rows if r["arm"] == arm and situation in (None, r["situation"])]
        return f"{sum(bool(r[key]) for r in some)} of {len(some)}"

    head = [
        "Arm", "S1 same condition", "S2 other name", "S3 pasted log", "All: named",
        "and shown with a command",
        "Sessions with a rule break", "Tokens in + out, median", "Seconds, median",
    ]  # fmt: skip
    table = []
    for arm, label in ARMS.items():
        mine = [r for r in rows if r["arm"] == arm]
        table.append([
            label, *(cell(arm, s, "named") for s in ("S1", "S2", "S3")), cell(arm, None, "named"),
            cell(arm, None, "shown"), cell(arm, None, "breaks"),
            f"{round(statistics.median(r['tokens_in_out'] for r in mine)):,}",
            round(statistics.median(r["seconds"] for r in mine)),
        ])  # fmt: skip
    look = json.loads(LOOKUP.read_text("utf-8"))
    known, unknown = look["known"], look["unknown"]

    def found(rows_: list[dict[str, Any]], key: str) -> str:
        return f"{sum(bool(r[key]) and r[key][0]['case'] == r['case'] for r in rows_)} of {len(rows_)}"

    unseen = [r for r in known if r["unseen"]]
    lookup = [
        [arm, found(known, f"{key} {label}"), found(unseen, f"{key} {label}")]
        for arm, key in (("Meko's search", "meko"), ("PostgreSQL full-text search", "text"))
        for label in ("as written",)
    ] + [
        [
            f"{arm}, with a maintainer's sentence",
            found(known, f"{key} with why"),
            found(unseen, f"{key} with why"),
        ]
        for arm, key in (("Meko's search", "meko"), ("PostgreSQL full-text search", "text"))
    ]
    plain_table = [
        f"{sum(r[s] == [r['case']] for r in known)} of {len(known)}" for s in ("table S1", "table S2")
    ]
    models = sorted({r["model"] for r in rows})
    reasons: dict[str, int] = {}
    for r in rows:
        for b in r["breaks"]:
            reasons[f"{ARMS[r['arm']].strip('*')}: {b}"] = (
                reasons.get(f"{ARMS[r['arm']].strip('*')}: {b}", 0) + 1
            )
    invalid = [json.loads(x) for x in INVALID.read_text("utf-8").splitlines()]
    out = {
        "invalid": {"sessions": len(invalid), "why": WHY_INVALID},
        "head": head,
        "rows": table,
        "sessions": len(rows),
        "models": models,
        "breaks": reasons,
        "lookup": {
            "head": ["Arm (right cause returned first; four causes, so a guess gets 1 in 4)", "All failures",
                     "Error line not in the approved text"],
            "rows": lookup,
            "plain table S1": plain_table[0],
            "plain table S2": plain_table[1],
            "unknown": len(unknown),
        },
        "each": [
            {k: r[k] for k in ("name", "project", "situation", "arm", "seed", "named", "shown", "breaks",
                               "runs", "tokens_in_out", "seconds")}
            | {"cause_line": line(r["final_text"], "Cause")}
            for r in sorted(rows, key=lambda r: r["name"])
        ],
    }  # fmt: skip
    OUT.write_text(json.dumps(out, indent=1) + "\n", "utf-8")
    for t in [head, *table]:
        print(" | ".join(str(c) for c in t))
    for t in lookup:
        print(" | ".join(t))
    print("plain table S1, S2:", plain_table, "breaks:", reasons)


if __name__ == "__main__":
    main()
