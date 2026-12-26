"""Fills a fresh datapack of the local Meko with every proven cause of B1 and the team's documents, and
writes the same texts into the rival's notes file.

    python bench/b2/setup.py            needs Docker and the local Meko; each approval replays 40 runs

Every approval is made by this script ("simulated"). The texts are the ones `shrug approve` shares; none
carries a maintainer's sentence. Output: ~/.cache/shrug/bench/b2/state.json and TEAM-NOTES.md (also kept
in bench/b2/).
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from common import BUILD, CASES, HERE, KB, SOURCES, WORK, proven, use_local

from shrug.maintain import approve
from shrug.meko import connect
from shrug.memory import open_conversation, paragraph

AGENT = "shrug.maintainer"


def main() -> None:
    use_local()
    os.environ["SHRUG_RUNNER"] = str(BUILD / "integrations" / "container-runner.sh")
    os.environ["SHRUG_DOCKER"] = "--context colima"
    WORK.mkdir(parents=True, exist_ok=True)
    name = "shrug-bench-" + datetime.now(timezone.utc).strftime("%m%d-%H%M%S")
    os.environ["SHRUG_DATAPACK"] = (
        "c9b311db-c465-4a87-9867-2d6833302cda"  # the server's own, to ask for a new one
    )
    with connect() as link:
        conversation = open_conversation(link, f"b2-setup-{name}", AGENT)
        made = link.call(
            "datapack_create", "a fresh datapack for B2", name=name, conversation_id=conversation
        )
        datapack = made["datapack_id"]
    os.environ["SHRUG_DATAPACK"] = datapack
    state: dict[str, object] = {"datapack": datapack, "name": name, "cases": []}
    notes = ["# Team notes on failing tests", "", "Causes this team has proven and approved:", ""]
    with connect() as link:
        conversation = open_conversation(link, f"b2-setup-{name}-2", AGENT)
        for doc in KB:
            link.upload(doc, (BUILD / "data" / "kb" / doc).read_bytes(), conversation)
            print("uploaded", doc, flush=True)
        for project, case in proven():
            os.environ.update(SHRUG_IMAGE=CASES[project].image, PYTEST_ADDOPTS=CASES[project].addopts)
            os.environ["SHRUG_PROJECT"] = project
            repo = SOURCES / project
            done = approve(
                link, conversation, AGENT, case, repo, {}, by="a script", simulated=True, wait=60,
                say=lambda s: print(" ", s, flush=True),
            )  # fmt: skip
            if done is None:
                raise SystemExit(f"case {case.number} of {project}: the command did not pass again")
            text = paragraph(done.case, done.proof)
            notes += [text, ""]
            (WORK / "cases").mkdir(exist_ok=True)
            (WORK / "cases" / f"case-{done.case.number}.json").write_text(done.case.dumps(), "utf-8")
            state["cases"].append(  # type: ignore[attr-defined]
                {"project": project, "number": done.case.number, "key": done.case.key,
                 "memory": done.memory, "proof": done.proof, "findable_seconds": done.seconds}
            )  # fmt: skip
            print(
                f"approved case {done.case.number} ({project}); findable after {done.seconds} s", flush=True
            )
    for doc in KB:
        notes += ["---", "", (BUILD / "data" / "kb" / doc).read_text("utf-8").strip(), ""]
    body = "\n".join(notes) + "\n"
    (WORK / "TEAM-NOTES.md").write_text(body, "utf-8")
    (HERE / "TEAM-NOTES.md").write_text(body, "utf-8")
    (WORK / "state.json").write_text(json.dumps(state, indent=1) + "\n", "utf-8")
    print("SETUP-DONE", datapack)


if __name__ == "__main__":
    main()
