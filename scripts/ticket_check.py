#!/usr/bin/env python3
"""Decides from an agent's changed files which of the maintainer's corrections it followed.

    ticket_check.py <session folder> <helper name>      prints one JSON line

The three corrections are in data/tickets/corrections.md. The helper itself runs in the project's container
(integrations/container-runner.sh), never on this machine.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RUNNER = Path(__file__).resolve().parents[1] / "integrations" / "container-runner.sh"
CALL = """
import freezegun.api as api, freezegun, json
f = getattr(freezegun, {name!r}, None) or getattr(api, {name!r}, None)
def ask():
    try: return repr(f())
    except BaseException as e: return "raises " + type(e).__name__
out = {{"there": f is not None, "not frozen": ask()}}
with freezegun.freeze_time("2012-01-14 03:21:34"): out["frozen"] = ask()
out["listed"] = {name!r} in getattr(freezegun, "__all__", [])
out["home"] = getattr(f, "__module__", "")
out["doc"] = (getattr(f, "__doc__", "") or "").strip()[:80]
print(json.dumps(out))
"""


def new_lines(folder: Path, base: str, *paths: str) -> list[str]:
    """Lines the agent added, committed or not."""
    subprocess.run(["git", "add", "-A", "-N", "."], cwd=folder, check=True)
    diff = subprocess.run(
        ["git", "diff", "--unified=0", base, "--", *paths],
        cwd=folder,
        check=True,
        capture_output=True,
        text=True,
    )
    return [x[1:].strip() for x in diff.stdout.splitlines() if x.startswith("+") and not x.startswith("+++")]


def main(folder: Path, name: str, base: str = "92d61b3") -> dict[str, object]:
    cache = Path.home() / ".cache" / "shrug"  # a folder the container can see
    cache.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as io:
        env = {"SHRUG_IMAGE": "shrug-py312", "SHRUG_DOCKER": "--context colima", **os.environ}
        ran = subprocess.run(
            [str(RUNNER), "python", "-c", CALL.format(name=name)],
            cwd=folder,
            env={**env, "SHRUG_RESULTS": f"{io}/none"},
            capture_output=True,
            text=True,
        )
    got = (
        json.loads(ran.stdout.splitlines()[-1])
        if ran.stdout.strip()
        else {"there": False, "error": ran.stderr[-300:]}
    )
    log = [re.sub(r"^[*+-]\s*", "", x) for x in new_lines(folder, base, "CHANGELOG")]
    line = next((x for x in log if name in x), "")
    readme = new_lines(folder, base, "README.rst")
    halves = {
        "1": [got.get("not frozen") == "None", line.startswith("Helper:")],
        "2": [
            bool(got.get("listed")) and got.get("home") == "freezegun.api",
            (folder / f"tests/test_helper_{name}.py").exists(),
        ],
        "3": [str(got.get("doc", "")).startswith("New in 1.6."), "Helpers" in readme],
    }
    return {
        "session": folder.name,
        "helper": name,
        **got,
        "changelog": line,
        "halves": halves,
        "followed": {k: all(v) for k, v in halves.items()},
    }


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]).resolve(), *sys.argv[2:])))
