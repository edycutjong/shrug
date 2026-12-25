"""Runs inside the case's container: the recorded orders that a rival method starts from."""

import gzip
import json
import sys

NAME, MOST = sys.argv[1], int(sys.argv[2])
with gzip.open(f"/bench/recordings/{NAME}.jsonl.gz", "rt") as f:
    RUNS = [r for r in map(json.loads, f) if r["label"] != "default"]
ALWAYS = set.intersection(*[{t for t, o, _ in r["r"] if o in ("failed", "error")} for r in RUNS])


def first_failing():
    """For each test that sometimes fails: the first recorded run in which it did."""
    found = {}
    for run in RUNS:
        for t, o, _ in run["r"]:
            if o in ("failed", "error") and t not in ALWAYS and t not in found:
                found[t] = run
    return list(found.items())[:MOST]
