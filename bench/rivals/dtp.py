"""B1's published rival: `detect-test-pollution` 1.2.0, once per failing test, from the first recorded
order in which it failed (in the suite's own order several projects pass, and the tool would stop at once).
Runs inside the case's container."""

import json
import os
import subprocess
import time

from common import ALWAYS, NAME, first_failing

os.environ["PYTEST_ADDOPTS"] = "--timeout 20 -p no:cacheprovider -p no:random_order"
for target, run in first_failing():
    with open("/tmp/ids", "w") as f:
        f.write("\n".join(x[0] for x in run["r"] if x[0] not in ALWAYS) + "\n")
    t0 = time.monotonic()
    command = ["detect-test-pollution", "--failing-test", target, "--testids-file", "/tmp/ids"]
    p = subprocess.run(command, capture_output=True, text=True, timeout=900)
    out = (p.stdout + p.stderr).strip().split("\n")
    runs = sum(("ensuring" in x or "running step" in x or "double check" in x) for x in out)
    record = {"test": target, "seed": run["label"], "rc": p.returncode, "pytest_runs": runs}
    record |= {"seconds": round(time.monotonic() - t0, 1), "last": out[-1][:200], "case": NAME}
    print(json.dumps(record), flush=True)
