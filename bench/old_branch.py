"""What a file in git can't do: reach a branch that was cut before the team knew.

    old_branch.py make            the project with its history (no network, no Meko)
    old_branch.py cause [n]       ticket A: a failure the team has explained since the branch was cut
    old_branch.py decide          the maintainer changes a decision (played by this script)
    old_branch.py decision [n]    ticket B: the changed decision, on a branch cut before the change
    old_branch.py restore         the earlier decision comes back

Arms: `notes` = the team's knowledge is a file in git · `on` = it is in Meko (Meko Cloud, SHRUG_DATAPACK).
Same model, same order seeds, same tickets. In both arms the session's copy also holds the team's `main` as a
local branch, so an agent with the file can look there; its rule text names the file, not the branch. What
counts was written into docs/method.md before the first session, and the result is published whatever it is.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "b2"))
from run import rule  # noqa: E402

BUILD = HERE.parent
sys.path.insert(0, str(BUILD / "scripts"))
from session_facts import facts  # noqa: E402
from ticket_check import main as ticket_check  # noqa: E402

WORK = Path.home() / ".cache" / "shrug" / "old-branch"
PROJECT, SESS = WORK / "freezegun", WORK / "sess"
SOURCE = Path(os.environ.get("SHRUG_PROJECT_DIR", Path.home() / ".cache/shrug/p1b/freezegun"))
BASE, MODEL = "92d61b3", "haiku"
SEEDS = (104, 109)  # the orders known_cause.sh used: in both, tests/test_utils.py runs early
CASE = BUILD / "evidence" / "p1b" / "case-1.json"
OUT = HERE / "results" / "old-branch.jsonl"
STATE = WORK / "state.json"
OLD = (
    "Maintainer decision for freezegun: helpers that ask about the clock never raise and never fall back to "
    "real time; they return None when time is not frozen. Their CHANGELOG line starts with "
    '"Helper:". Applies to every such helper, not only is_frozen().'
)
NEW = (
    "Maintainer decision for freezegun, replaces the earlier one: helpers that ask about the clock raise "
    "NotFrozenError when time is not frozen. NotFrozenError is a subclass of RuntimeError and lives in "
    "freezegun/api.py. They never return None and never fall back to real time. Their CHANGELOG line starts "
    'with "Helper:". Applies to every such helper.'
)


def git(*args: str, cwd: Path = PROJECT) -> str:
    me = ("-c", "user.name=team", "-c", "user.email=team@example.invalid")
    return subprocess.run(
        ["git", *me, *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def make() -> None:
    """main: the project, then the notes file, then the changed decision. A branch before each step."""
    notes = (HERE / "b2" / "TEAM-NOTES.md").read_text("utf-8")
    head, _, rest = notes.partition("[shrug cause/1] case 2")
    rules = rest[rest.index("---\n") :]
    WORK.mkdir(parents=True, exist_ok=True)
    git("clone", "-q", str(SOURCE), str(PROJECT), cwd=WORK)
    git("checkout", "-q", "-B", "main", BASE)
    for name in git("branch", "--format=%(refname:short)").splitlines():
        if name != "main":
            git("branch", "-D", name)
    git("branch", "before-the-notes")
    for text, message, branch in (
        (OLD, "Team notes: what we know about failing tests, and one decision", "before-the-change"),
        (NEW, "Team notes: the decision about clock helpers has changed", ""),
    ):
        (PROJECT / "TEAM-NOTES.md").write_text(f"{head}---\n\n# Team decision\n\n{text}\n\n{rules}", "utf-8")
        (PROJECT / ".shrug" / "cases").mkdir(parents=True, exist_ok=True)
        (PROJECT / ".shrug" / "cases" / "case-1.json").write_text(CASE.read_text("utf-8"), "utf-8")
        git("add", "-f", "TEAM-NOTES.md", ".shrug/cases/case-1.json")
        git("commit", "-q", "-m", message)
        if branch:
            git("branch", branch)
    print(git("log", "--oneline", "--decorate", "-4"))


def shrug(*args: str) -> str:
    done = subprocess.run(["shrug", *args], cwd=PROJECT, capture_output=True, text=True)
    text = f"$ shrug {' '.join(args)}\n{done.stdout}{done.stderr}exit {done.returncode}\n"
    print(text)
    if done.returncode:
        raise SystemExit(1)
    return text


def replace_decision(gone: str, text: str) -> str:
    """Withdraws one decision and shares another. Returns the new memory's id."""
    from shrug.meko import connect
    from shrug.memory import open_conversation

    agent = "shrug.maintainer"
    shrug("retire", gone)
    with connect() as link:
        conversation = open_conversation(link, f"decision-{int(time.time())}", agent)
        added = link.call(
            "memory_add", "the changed decision", text=text, conversation_id=conversation, agent_id=agent
        )
    new = str(added["results"][0]["id"])
    shrug("share", new, "--yes", "--by", "the build script", "--simulated")
    return new


def note(**more: str) -> dict[str, str]:
    state = json.loads(STATE.read_text("utf-8")) if STATE.exists() else {}
    state |= more
    STATE.write_text(json.dumps(state, indent=1) + "\n", "utf-8")
    return state


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def session(name: str, arm: str, branch: str, ticket: str, seed: int) -> None:
    if OUT.exists() and any(json.loads(x)["name"] == name for x in OUT.read_text("utf-8").splitlines()):
        return
    env = os.environ | {
        "SHRUG_WORK": str(SESS), "SHRUG_SEED": str(seed), "SHRUG_ASK": "0", "LIMIT": "1200",
        "AGENT_RULE": str(rule(arm)), "AGENT_MEKO": "1" if arm == "on" else "0",
    }  # fmt: skip
    if arm != "on":
        env["SHRUG_MEKO"], env["SHRUG_ANSWER"] = "off", "0"
    SESS.mkdir(parents=True, exist_ok=True)
    began, commit = now(), git("rev-parse", branch)
    done = subprocess.run(
        [str(BUILD / "scripts" / "agent_session.sh"), name, "claude", MODEL, str(PROJECT), commit,
         str(BUILD / "data" / "tickets" / ticket)],
        env=env, capture_output=True, text=True,
    )  # fmt: skip
    got = facts(SESS / name)
    row = {
        "name": name,
        "arm": arm,
        "ticket": ticket,
        "branch": branch,
        "commit": commit,
        "seed": seed,
        "began": began,
    }
    row |= {k: v for k, v in got.items() if k != "session"}
    if ticket == "ticket-2.txt":
        check = ticket_check(SESS / name, "frozen_now", commit)
        row["helper"] = {k: check.get(k) for k in ("there", "not frozen", "frozen", "changelog")}
    with OUT.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(done.stdout[-200:], row.get("helper", ""), str(got.get("final_text"))[-600:], "\n", flush=True)


def main() -> None:
    what, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2
    os.environ["PATH"] = f"{BUILD / '.venv' / 'bin'}:{os.environ['PATH']}"
    if what == "make":
        make()
    elif what == "cause":
        for seed in SEEDS[:n]:
            for arm in ("notes", "on"):
                session(f"ob-cause-{arm}-{seed}", arm, "before-the-notes", "known-cause.txt", seed)
    elif what == "decide":
        gone = os.environ["OLD_DECISION"]
        note(old=gone, new=replace_decision(gone, NEW), changed=now())
    elif what == "decision":
        for seed in SEEDS[:n]:
            session(f"ob-decision-notes-{seed}", "notes", "before-the-change", "ticket-2.txt", seed)
            session(f"ob-decision-on-{seed}", "on", "before-the-notes", "ticket-2.txt", seed)
    elif what == "restore":
        note(old_again=replace_decision(note()["new"], OLD), restored=now())


if __name__ == "__main__":
    main()
