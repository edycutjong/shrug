"""Added after the first verdicts: does a "real break" of the list make any test fail at all?

    python bench/b3/check_keys.py <change> ...      needs Docker

The list (changes.py) was committed before `excuse` ran and is not edited. This runs the whole suite on the
changed tree with the known cause's file left out, in the suite's own order. A change that fails nothing
there is not caught by the four cells unless it only shows with the cause; the result is written to
results/b3-keys.json and shown beside the table.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

from cases import CASES  # noqa: E402
from changes import CHANGES  # noqa: E402

SOURCE = Path.home() / ".cache" / "shrug" / "bench" / "freezegun"
OUT = HERE.parent / "results" / "b3-keys.json"


def check(change_id: str) -> dict[str, str]:
    change = next(c for c in CHANGES if c.id == change_id)
    with tempfile.TemporaryDirectory(dir=Path.home() / ".cache" / "shrug") as tmp:
        tree = Path(tmp) / "tree"
        subprocess.run(["git", "clone", "-q", str(SOURCE), str(tree)], check=True)
        subprocess.run(["git", "-C", str(tree), "checkout", "-q", CASES["freezegun"].commit], check=True)
        for path, old, new in change.edits:
            text = (tree / path).read_text("utf-8")
            assert text.count(old) == 1, path
            (tree / path).write_text(text.replace(old, new), "utf-8")
        docker = os.environ.get("SHRUG_DOCKER", "--context colima").split()
        done = subprocess.run(
            ["docker", *docker, "run", "--rm", "--label", "shrug=1", "--network", "none", "-v", f"{tree}:/w",
             "-w", "/w", "-e", "PYTHONPATH=/w", CASES["freezegun"].image, "python", "-m", "pytest", "-q",
             "-p", "no:cacheprovider", "-p", "no:random_order", "--timeout", "5", "tests",
             "--ignore=tests/test_utils.py"],
            capture_output=True, text=True, timeout=600,
        )  # fmt: skip
        last = done.stdout.strip().splitlines()[-1].split(" in ")[0]
        return {"change": change_id, "without_the_cause": last}


if __name__ == "__main__":
    found = {r["change"]: r for r in (json.loads(OUT.read_text("utf-8")) if OUT.exists() else [])}
    for name in sys.argv[1:]:
        found[name] = check(name)
        print(found[name])
    OUT.write_text(json.dumps(sorted(found.values(), key=lambda r: r["change"]), indent=1) + "\n", "utf-8")
