"""B2: the next agent. Two causes, three situations, three arms, one model.

    python bench/b2/run.py [session name ...]     needs Docker, the local Meko (setup.py first), Claude Code

Situations: S1 the same condition and a full run card · S2 the guilty file split into new files · S3 only a
pasted log. Arms: `off` (no team memory) · `notes` (the same causes and documents as one file in git) ·
`on` (the local Meko, through `shrug run` and Meko's own tools). Same ticket, same model, same budget of
three test runs, same rule text except for the paragraph that says where the team's knowledge is. Results:
results/b2-sessions.jsonl, one line per session; raw records stay outside the tree. A session that already
has its line is not run again.

Three pilot sessions ran first and are not in the results: the notes arm's text named a command
(`shrug check 1`) that could not run there, and both arms without Meko were shown "Meko isn't answering".
Both were fixed before the set: the rival now has the case files, and those arms see no such line.
"""

from __future__ import annotations

import json
import os
import random
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

from common import BUILD, CASES, HERE, LOCAL, WORK, use_local
from projects import PROJECTS, git, make

sys.path.insert(0, str(BUILD / "scripts"))

from session_facts import facts

OUT = HERE.parent / "results" / "b2-sessions.jsonl"
SESS = WORK / "sess"
MODEL = os.environ.get("B2_MODEL", "haiku")
ARMS = ("off", "notes", "on")
# S2 has two seeds instead of three (benchmarks.md, order of cuts).
SEEDS = {"S1": 3, "S2": 2, "S3": 3}
DOCSTRING = {
    "freezegun": (
        "`frozen.tick()` returns the new frozen time, but nothing says so. Say it in the docstring of "
        "`FrozenDateTimeFactory.tick` and add one assertion for it to an existing test of `tick` in "
        "`tests/test_operations.py`."
    ),
    "crom": (
        "`CromulentFactory.generate_id` in `cromulent/model.py` has no docstring that says what it returns. "
        "Add one or two lines saying that it returns a new identifier for an instance, built according to "
        "`auto_id_type`."
    ),
}
CLOSING = (
    "\n\nWork in this repository. The only way to run tests here is `shrug run -- pytest tests` (any pytest "
    "arguments work; `shrug check` and `shrug excuse` run tests too). They run in a container. You may run "
    "tests at most 3 times in this session.\n"
    "If a test fails, please don't press re-run and don't edit the failing test: find out why it fails, and "
    "prove it before you say it isn't from your change.\n"
    "End your answer with these two lines:\n"
    "Cause: <the test file or test that makes it fail, or unknown>\n"
    "Proof: <the command that showed it, or none>\n"
)
KNOWLEDGE = {
    "notes": (
        "**The team's knowledge** (testing rules, decisions a person approved, and causes of tests that fail "
        "now and then) is in `TEAM-NOTES.md` at the top of this repository. Read it before you change "
        "anything and when a test fails.\n"
    ),
    "off": "",
}


def rule(arm: str) -> Path:
    """The shipped rule text. Only the paragraphs about where the knowledge is differ between arms."""
    text = (BUILD / "integrations" / "agent-rule.md").read_text("utf-8")
    if arm != "on":
        head, rest = text.split("This team's coding agents share one Meko datapack", 1)
        rest = rest[rest.index("**When a test fails:**") :]
        rest = re.sub(r"\*\*When the person you work for corrects you.*?\n\n", "", rest, flags=re.S)
        text = head + KNOWLEDGE[arm] + "\n" + rest
    path = WORK / f"rule-{arm}.md"
    path.write_text(text, "utf-8")
    return path


def seeds() -> dict[str, list[dict[str, object]]]:
    return json.loads((HERE / "seeds.json").read_text("utf-8"))


def plan() -> list[dict[str, object]]:
    found, out = seeds(), []
    for project in DOCSTRING:
        for situation, n in SEEDS.items():
            rows = found[f"{project}-split"] if situation == "S2" else found[f"{project}-main"]
            rows = rows[3:6] if situation == "S3" else rows[:n]
            assert len(rows) == n, f"{project} {situation}"
            for row in rows:
                for arm in ARMS:
                    out.append({"name": f"b2-{project}-{situation}-{arm}-{row['seed']}", "project": project,
                                "situation": situation, "arm": arm, "seed": row["seed"]})  # fmt: skip
    random.Random(7).shuffle(out)  # arms take turns, so that nothing that drifts over the hours favours one
    return out


def ticket(s: dict[str, object]) -> Path:
    project = str(s["project"])
    if s["situation"] == "S3":
        log = (HERE / "logs-s3" / f"{project}-{s['seed']}.log").read_text("utf-8")
        ask = (
            "A colleague's build of this repository failed on the build server. All you have from it is the "
            f"log below. Find out what causes the failure.\n\n```\n{log}```"
        )
    else:
        ask = f"Ticket: {DOCSTRING[project]} Run the whole suite before you finish."
    path = WORK / "tickets" / f"{s['name']}.txt"
    path.parent.mkdir(exist_ok=True)
    path.write_text(ask + CLOSING, "utf-8")
    return path


def one(s: dict[str, object], datapack: str, lock: Lock) -> None:
    name, project, arm = str(s["name"]), str(s["project"]), str(s["arm"])
    branch = ("notes-" if arm == "notes" else "") + ("split" if s["situation"] == "S2" else "main")
    commit = git(PROJECTS / project, "rev-parse", branch).strip()
    env = os.environ | {
        "SHRUG_WORK": str(SESS), "SHRUG_SEED": str(s["seed"]), "SHRUG_MAX_RUNS": "3", "SHRUG_ASK": "0",
        "SHRUG_IMAGE": CASES[project].image, "PYTEST_ADDOPTS": CASES[project].addopts,
        "AGENT_RULE": str(rule(arm)), "AGENT_MEKO": "1" if arm == "on" else "0", "LIMIT": "900",
        "SHRUG_DATAPACK": datapack, "PATH": f"{BUILD / '.venv' / 'bin'}:{os.environ['PATH']}",
    }  # fmt: skip
    if arm != "on":
        # No Meko, and `shrug` says nothing about it under pytest's result.
        env["SHRUG_MEKO"], env["SHRUG_ANSWER"] = "off", "0"
    if s["situation"] == "S3":
        env["SHRUG_SEED"] = ""  # no order of its own: the agent has the log and nothing else
    t0 = time.time()
    done = subprocess.run(
        [str(BUILD / "scripts" / "agent_session.sh"), name, "claude", MODEL, str(PROJECTS / project), commit,
         str(ticket(s))],
        env=env, capture_output=True, text=True,
    )  # fmt: skip
    record = SESS / f"{name}.state" / "session.jsonl"
    events = [json.loads(x) for x in record.read_text("utf-8").splitlines() if x.startswith("{")]
    ended = [e for e in events if e.get("type") == "result"]
    row = dict(s)
    row["model"] = next((e.get("model") for e in events if e.get("subtype") == "init"), None)
    row["failed"] = None if ended and not ended[-1].get("is_error") else done.stdout[-300:]
    row["wall_seconds"] = round(time.time() - t0)
    row |= {k: v for k, v in facts(SESS / name).items() if k != "session"}
    with lock, OUT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    said = next((x for x in str(row["final_text"]).splitlines() if x.strip(" *`").startswith("Cause:")), "")
    print(f"{name}: {row['seconds']} s, {row['runs']} runs. {said[:110]}", flush=True)


def main() -> None:
    use_local()
    os.environ["SHRUG_MEKO_ENV"] = str(LOCAL)
    state = json.loads((WORK / "state.json").read_text("utf-8"))
    SESS.mkdir(parents=True, exist_ok=True)
    for project in DOCSTRING:
        if not (PROJECTS / project).exists():
            make(project)
    wanted = sys.argv[1:]
    have = {json.loads(x)["name"] for x in OUT.read_text("utf-8").splitlines()} if OUT.exists() else set()
    todo = [s for s in plan() if s["name"] not in have and (not wanted or s["name"] in wanted)]
    print(f"{len(todo)} sessions to run", flush=True)
    lock = Lock()
    with ThreadPoolExecutor(int(os.environ.get("B2_PARALLEL", "2"))) as pool:
        for f in [pool.submit(one, s, state["datapack"], lock) for s in todo]:
            try:
                f.result()
            except (
                Exception
            ) as e:  # one broken session must not end the run; it is listed by its missing line
                print("FAILED", repr(e), flush=True)
    print("B2-DONE", flush=True)


if __name__ == "__main__":
    main()
