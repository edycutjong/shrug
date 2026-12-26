#!/usr/bin/env python3
"""One of Meko's own flaky tests, through the same experiment as every other cause.

    meko549.py build     clones Meko and builds its test before and after pull request #549 (needs network)
    meko549.py run       20 runs with the suspect and 20 without, in turns, for each arm (no network)
    meko549.py show      the counts from results/meko549.jsonl

Test: TestMarkdownHostileShapesLinear in Meko's internal/knowledge, a Go test. It times the heading finder on
64 KiB and on 512 KiB and fails when the larger one takes more than 16 times as long (32 times since the pull
request). Suspect: a limit on the CPU time of the machine the test runs in, `docker run --cpus`. Shrug's
recorder reads pytest only, so this script starts the runs; the pairing and the thresholds are Shrug's own.
"The same failure" is looser here: every complaint is about the ratio, whichever input it
names. The plan was written into docs/method.md before the first run counted here.

DOCKER="docker --context colima" picks another Docker, NET="--dns 1.1.1.1" adds options to the build.
Everything runs in containers, Meko's code too.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from shrug.engine.failure import Failure  # noqa: E402
from shrug.engine.prove import EACH, Cells, paired  # noqa: E402

OUT = HERE / "results" / "meko549.jsonl"
DOCKER = os.environ.get("DOCKER", "docker").split()
IMAGE, VOLUME = "golang:1.26", "shrug-go"
REPO = "https://github.com/yugabyte/meko"
OLD = "7bb83da4d646a103ec146fed4ecadb1919fca9e0"  # the commit before the pull request
NEW = "fac7e37825d42f6403ba02d4b3405698a23c00fe"  # the pull request, merged
FOLDER = "src/meko/internal/knowledge"
TEST = "TestMarkdownHostileShapesLinear"
SLOW = re.compile(r"_test\.go:\d+: [^:]+: \S+ for 64 KiB, \S+ for 512 KiB$")
ARMS = (("old", "0.5"), ("new", "0.5"), ("new", "0.25"))  # which test, the limit that is the suspect

BUILD = f"""set -e
export GOFLAGS=-buildvcs=false GOCACHE=/gc/b GOMODCACHE=/gc/m; mkdir -p /gc/549; cd /gc/549
[ -d meko ] || git clone -q --filter=blob:none --no-checkout {REPO} meko
cd meko; git checkout -q {OLD}; git show {NEW}:{FOLDER}/markdown_test.go > /gc/549/markdown_test.go
F=markdown_test.go
echo '{{"Replace":{{"/gc/549/meko/{FOLDER}/'$F'":"/gc/549/'$F'"}}}}' > /gc/549/overlay.json
cd src/meko; T="-c -tags sqlite_fts5,sqlite_vec"
go test $T -o /gc/549/old.test ./internal/knowledge
go test $T -overlay /gc/549/overlay.json -o /gc/549/new.test ./internal/knowledge
sha256sum /gc/549/*.test"""


def docker(*args: str, shell: str, volume: str = "") -> subprocess.CompletedProcess[str]:
    command = [
        *DOCKER,
        "run",
        "--rm",
        "--label",
        "shrug",
        *args,
        "-v",
        f"{VOLUME}:/gc{volume}",
        IMAGE,
        "bash",
        "-c",
        shell,
    ]
    return subprocess.run(command, capture_output=True, text=True, check=False)


def once(test: str, cpus: str | None) -> tuple[Failure | None, dict]:
    """One run in a fresh container. A failure is "the same" only if every complaint is about the ratio."""
    limit = ("--cpus", cpus) if cpus else ()
    t0 = time.time()
    ran = docker(
        "--network", "none", *limit, volume=":ro",
        shell=f"nproc; cat /sys/fs/cgroup/cpu.max; cd /gc/549/meko/{FOLDER} && "
        f"/gc/549/{test}.test -test.run '{TEST}$' -test.count 1 -test.timeout 900s",
    )  # fmt: skip
    text = ran.stdout.splitlines()
    said = [x.strip() for x in text if "_test.go:" in x]
    row = {
        "exit": ran.returncode,
        "seconds": round(time.time() - t0, 1),
        "nproc": text[0],
        "cpu.max": text[1],
        "said": said,
    }
    if ran.returncode == 0:
        return None, row
    slow = bool(said) and all(SLOW.search(x) for x in said)
    return Failure(TEST, "too slow for its size" if slow else (said or text[-1:] or ["no output"])[0]), row


def run() -> None:
    with OUT.open("w", encoding="utf-8") as out:
        for test, cpus in ARMS:

            def one(present: bool, i: int, test: str = test, cpus: str = cpus) -> Failure | None:
                failure, row = once(test, cpus if present else None)
                head = {"test": test, "suspect": f"--cpus {cpus}", "present": present, "round": i}
                at = datetime.now(timezone.utc).isoformat(timespec="seconds")
                same = failure is None or failure.line == "too slow for its size"
                out.write(
                    json.dumps({**head, **row, "ratio failure": failure is not None and same, "at": at})
                    + "\n"
                )
                out.flush()
                return failure

            cells, _ = paired(one, EACH, Failure(TEST, "too slow for its size"))
            print(
                f"{test} test, suspect --cpus {cpus}: {cells}. {'Proven' if cells.proven else 'Not proven'}.",
                flush=True,
            )


def counts() -> list[tuple[str, str, Cells]]:
    rows = [json.loads(x) for x in OUT.read_text("utf-8").splitlines()]
    found = []
    for test, cpus in ARMS:
        mine = [r for r in rows if r["test"] == test and r["suspect"] == f"--cpus {cpus}"]
        on, off = [r for r in mine if r["present"]], [r for r in mine if not r["present"]]
        wrong = [r for r in mine if r["exit"] and not r["ratio failure"]]
        found.append(
            (test, cpus, Cells(
                sum(r["ratio failure"] for r in on), len(on), sum(r["ratio failure"] for r in off), len(off),
                len(wrong), sum(not r["present"] for r in wrong),
            ))
        )  # fmt: skip
    return found


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "build":
        made = docker(*os.environ.get("NET", "").split(), shell=BUILD)
        print(made.stdout + made.stderr[-2000:])
        sys.exit(made.returncode)
    elif what == "run":
        run()
    elif what == "show":
        for test, cpus, cells in counts():
            print(f"{test} test, --cpus {cpus}: {cells}. {'Proven' if cells.proven else 'Not proven'}.")
    else:
        sys.exit(__doc__)
