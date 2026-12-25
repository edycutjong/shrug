#!/usr/bin/env python3
"""Uploads the team's rules to the datapack's knowledge base and shows that a search brings each one back.

SHRUG_DATAPACK=<id> uv run scripts/seed.py
"""

from pathlib import Path

from shrug.meko import connect
from shrug.memory import open_conversation

ASK = {
    "testing-rules.md": "may I rerun a failing test that has nothing to do with my change",
    "adr-001.md": "test how a module behaves on import",
    "causes.md": "why would a test fail only now and then",
    "freezegun-tests.md": "which Python versions does tox test",
}
AGENT = "shrug.maintainer"


def main() -> None:
    folder = Path(__file__).resolve().parents[1] / "data" / "kb"
    with connect() as link:
        conversation = open_conversation(link, "seed-knowledge-base", AGENT)
        for name, question in ASK.items():
            key = link.upload(name, (folder / name).read_bytes(), conversation)
            title = (folder / name).read_text("utf-8").splitlines()[0].lstrip("# ")
            found = link.call(
                "knowledgebase_search",
                f"does {name} come back",
                query=question,
                conversation_id=conversation,
                agent_id=AGENT,
                limit=3,
            )["results"]
            place = next((i for i, r in enumerate(found, 1) if title in str(r) or name in str(r)), None)
            print(f"{link.where}: {name} document {key}; asked {question!r}: place {place} of {len(found)}")


if __name__ == "__main__":
    main()
