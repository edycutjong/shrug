"""Turns the raw recorder output into data/runs/. Run from the repository root: python evidence/spike/to_runs.py"""
import gzip, json
COMMIT = "92d61b3f5c31942a1039713574487bdcfcdbbfff"
rows, default = [], None
for line in gzip.open("evidence/spike/freezegun-60-raw.jsonl.gz", "rt"):
    r = json.loads(line)
    row = {"project": "freezegun", "commit": COMMIT, "order_seed": r["label"],
           "results": [[t, o] for t, o, _ in r["r"]], "timeouts": [t for t, o, m in r["r"] if m.startswith("Failed: Timeout")]}
    if r["label"] == "default": default = row
    else: rows.append(row)
dump = lambda path, data: open(path, "w").write("".join(json.dumps(d, separators=(",", ":")) + "\n" for d in data))
dump("data/runs/freezegun-script.jsonl", rows)
dump("data/runs/freezegun-default-order.jsonl", [default])
