"""B1's cheap strong rival: one failing order, shortened step by step (classic delta debugging).

It keeps any set of tests that is needed, and counts pytest runs. Runs inside the case's container.
"""

import json
import subprocess
import sys
import time

from common import NAME, first_failing

count = 0


def fails(ids, target):
    global count
    count += 1
    with open("/tmp/ids", "w") as f:
        f.write("\n".join([*ids, target]) + "\n")
    command = [sys.executable, "-m", "pytest", "-q", "--timeout", "20", "-p", "no:cacheprovider"]
    command += ["-p", "no:random_order", "--no-header", "--tb=no", "-rfE", "@/tmp/ids"]
    out = subprocess.run(command, capture_output=True, text=True).stdout.split("\n")
    return any(line.startswith(("FAILED " + target, "ERROR " + target)) for line in out)


for target, run in first_failing():
    count, t0 = 0, time.monotonic()
    order = [x[0] for x in run["r"]]
    before = order[: order.index(target)]
    if fails([], target) or not fails(before, target):
        print(json.dumps({"test": target, "result": "not reproduced", "pytest_runs": count}), flush=True)
        continue
    kept, parts_wanted = before, 2
    while len(kept) >= 2:
        size = max(1, len(kept) // parts_wanted)
        parts = [kept[i : i + size] for i in range(0, len(kept), size)]
        done = False
        for part in parts:
            if fails(part, target):
                kept, parts_wanted, done = part, 2, True
                break
        if not done:
            for i in range(len(parts)):
                rest = [x for j, y in enumerate(parts) if j != i for x in y]
                if len(parts) > 2 and fails(rest, target):
                    kept, parts_wanted, done = rest, max(parts_wanted - 1, 2), True
                    break
        if not done:
            if size == 1:
                break
            parts_wanted = min(len(kept), 2 * parts_wanted)
    record = {"test": target, "seed": run["label"], "before": len(before), "needed": kept}
    record |= {"pytest_runs": count, "seconds": round(time.monotonic() - t0, 1), "case": NAME}
    print(json.dumps(record), flush=True)
