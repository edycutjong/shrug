"""The lookup test (benchmarks.md B2): no agents. Does the right cause come back first, and does nothing
come back when nothing is known?

    python bench/b2/lookup.py          needs the local Meko (setup.py first) and the YugabyteDB container

For every failing test of the recorded runs for which exactly one proven case fits (the first such run of
each test), and for every failing test that no case has seen, the same words go to three arms: Meko's
search, PostgreSQL full-text search over the same texts (the functions of YugabyteDB in a container, the
words joined with OR so that it is not asked for all of them at once), and the plain table (the pattern on
the run card). Meko and full-text search are asked twice: the approved texts as the script wrote them, and
with one sentence of a maintainer added (written by a model, checked against the culprit's source).
Situations: S1 the card as recorded, S2 the culprit's file renamed, S3 no card (the table can't be asked).
"Unseen": the failure's error line does not stand in any approved text. Result: results/b2-lookup.json.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

from cases import kept
from common import BUILD, CASES, HERE, KB, SOURCES, WORK, proven, use_local

from shrug import know, memory
from shrug.case import loads
from shrug.engine.failure import read
from shrug.local import Local
from shrug.meko import connect
from shrug.names import plain

AGENT = "shrug.maintainer"
OUT = HERE.parent / "results" / "b2-lookup.json"
WHY = {
    1: "Reloading freezegun.api in a test leaves two copies of the clock classes in one process, so a "
    "later test cannot stop the frozen clock.",
    2: 'It sets factory.auto_id_type to "broken" and never sets it back.',
    3: "It sets factory.context_uri to an empty string and never sets it back.",
    4: "It empties the codec registry that every API shares and leaves only application/yaml in it.",
}
RENAMED = {
    "tests/test_utils.py::": "tests/test_runtime_flags.py::",
    "tests/test_model.py::TestAutoIdentifiers": "tests/test_identifiers.py::TestAutoIdentifiers",
    "tests/test_multiple_instantiation.py::": "tests/test_mixed_classes.py::",
    "tests/test_swagger.py::": "tests/test_openapi.py::",
}


def approved_cases() -> dict[int, object]:
    return {
        n: loads((WORK / "cases" / f"case-{n}.json").read_text("utf-8")) for n in range(1, len(proven()) + 1)
    }


def with_why() -> str:
    """A second datapack with the same causes, each with the maintainer's sentence."""
    state = WORK / "state-why.json"
    if state.exists():
        return json.loads(state.read_text("utf-8"))["datapack_id"]
    os.environ["SHRUG_DATAPACK"] = json.loads((WORK / "state.json").read_text("utf-8"))["datapack"]
    with connect() as link:
        conversation = memory.open_conversation(link, "b2-lookup-why", AGENT)
        name = "shrug-bench-why-" + os.urandom(3).hex()
        made = link.call("datapack_create", "texts with a why", name=name, conversation_id=conversation)
    os.environ["SHRUG_DATAPACK"] = made["datapack_id"]
    with connect() as link:
        conversation = memory.open_conversation(link, "b2-lookup-why-2", AGENT)
        for doc in KB:
            link.upload(doc, (BUILD / "data" / "kb" / doc).read_bytes(), conversation)
        for number, case in approved_cases().items():
            case = replace(case, because=WHY[number])
            proof = memory.put_case(link, conversation, AGENT, case)
            text = memory.paragraph(case, proof)
            added = link.call(
                "memory_add", "the cause", text=text, conversation_id=conversation, agent_id=AGENT
            )
            link.call(
                "memory_promote", "share it", conversation_id=conversation,
                memory_ids=[str(added["results"][0]["id"])], agent_id=AGENT,
            )  # fmt: skip
            link.upload(f"case-{number}-{case.key}.md", text.encode(), conversation)
    state.write_text(json.dumps(made) + "\n", "utf-8")
    return made["datapack_id"]


def questions() -> tuple[list[dict], list[dict]]:
    """(failures with a known cause, failures without), one per failing test."""
    cases = approved_cases()
    projects = {n: p for n, (p, _) in enumerate(proven(), 1)}
    known: dict[tuple[str, str], dict] = {}
    seen_by_a_case = {
        (projects[n], plain(t))
        for n, c in cases.items()
        for t in c.pattern  # type: ignore[attr-defined]
    }
    unknown: dict[tuple[str, str], dict] = {}
    for project in dict.fromkeys(projects.values()):
        for own in (False, True):
            for run in kept(project, default_order=own):
                for result in run.card.failures():
                    test, key = result.test, (project, plain(result.test))
                    fit = [
                        n for n, c in cases.items() if projects[n] == project and test in know.fitting(c, run)
                    ]
                    words = know.question(run, test)
                    f = read(run.messages.get(test, ""))
                    row = {
                        "project": project,
                        "test": plain(test),
                        "words": words,
                        "line": f.line,
                        "run": run,
                    }
                    if len(fit) == 1 and key not in known:
                        known[key] = row | {"case": fit[0]}
                    elif key not in seen_by_a_case and key not in unknown:
                        unknown[key] = row
    return list(known.values()), list(unknown.values())


def broken() -> list[dict]:
    """Real failures of freezegun that no case explains: B3's real breaks, run without the cause's file.

    Two failing tests per change at most; a change that fails nothing there gives none.
    """
    sys.path.insert(0, str(HERE.parent / "b3"))
    from changes import CHANGES

    rows: list[dict] = []
    env = os.environ | {
        "SHRUG_MEKO": "off", "SHRUG_ORIGIN": "script", "SHRUG_PROJECT": "freezegun",
        "SHRUG_RUNNER": str(BUILD / "integrations" / "container-runner.sh"),
        "SHRUG_IMAGE": CASES["freezegun"].image, "SHRUG_DOCKER": "--context colima",
        "PYTEST_ADDOPTS": CASES["freezegun"].addopts,
    }  # fmt: skip
    for change in (c for c in CHANGES if c.real):
        with tempfile.TemporaryDirectory(dir=WORK) as tmp:
            tree = Path(tmp) / "freezegun"
            subprocess.run(["git", "clone", "-q", str(SOURCES / "freezegun"), str(tree)], check=True)
            subprocess.run(["git", "-C", str(tree), "checkout", "-q", CASES["freezegun"].commit], check=True)
            for path, old, new in change.edits:
                (tree / path).write_text((tree / path).read_text("utf-8").replace(old, new), "utf-8")
            subprocess.run(
                [sys.executable, "-m", "shrug.cli", "run", "--", "python", "-m", "pytest", "-q", "-p",
                 "no:random_order", "tests", "--ignore=tests/test_utils.py"],
                cwd=tree, env=env, capture_output=True, timeout=600,
            )  # fmt: skip
            for run in Local(tree / ".shrug").runs()[-1:]:
                for result in run.card.failures()[:2]:
                    words = know.question(run, result.test)
                    rows.append({"project": "freezegun", "test": plain(result.test), "words": words,
                                 "line": read(run.messages.get(result.test, "")).line, "run": run,
                                 "from": change.id})  # fmt: skip
    return rows


def elsewhere() -> list[dict]:
    """Real failures of the two projects with no proven cause, asked of the same datapack."""
    rows: dict[tuple[str, str], dict] = {}
    for project in ("accessify", "config-better"):
        for run in kept(project):
            for result in run.card.failures():
                key = (project, plain(result.test))
                if key not in rows and len([k for k in rows if k[0] == project]) < 4:
                    rows[key] = {"project": project, "test": plain(result.test), "run": run,
                                 "words": know.question(run, result.test),
                                 "line": read(run.messages.get(result.test, "")).line}  # fmt: skip
    return list(rows.values())


def rename(run, project: str):
    """The run card as it would read after the culprit's file got another name."""

    def new(test: str) -> str:
        for old, to in RENAMED.items():
            if test.startswith(old):
                return to + test[len(old) :]
        return test

    workers = {}
    for name, groups in run.card.workers.items():
        workers[name] = [replace(g, file=new(g.file + "::")[:-2]) for g in groups]
    return replace(run, card=replace(run.card, workers=workers))


def meko_arm(datapack: str, asked: list[dict], label: str) -> None:
    os.environ["SHRUG_DATAPACK"] = datapack
    keys = {c.key: n for n, c in approved_cases().items()}  # type: ignore[attr-defined]
    with connect() as link:
        conversation = memory.open_conversation(link, f"b2-lookup-{label}", "bench.lookup")
        for row in asked:
            found = memory.search(link, conversation, "bench.lookup", row["words"], "lookup test")
            row[f"meko {label}"] = [{"case": keys.get(h.key), "score": round(h.score, 4)} for h in found]


def text_arm(asked: list[dict], texts: dict[int | str, str], label: str) -> None:
    """PostgreSQL full-text search, asked for any of the words."""

    def lit(s: str) -> str:
        return "$q$" + s.replace("$q$", " ") + "$q$"

    sql = ["DROP TABLE IF EXISTS b2_texts;", "CREATE TABLE b2_texts (id text, body tsvector);"]
    for i, body in texts.items():
        sql.append(f"INSERT INTO b2_texts VALUES ('{i}', to_tsvector('english', {lit(body)}));")
    for n, row in enumerate(asked):
        q = f"replace(plainto_tsquery('english', {lit(row['words'])})::text, '&', '|')::tsquery"
        sql.append(
            f"SELECT 'Q{n}|' || id || '|' || round(ts_rank_cd(body, {q})::numeric, 4) FROM b2_texts "
            f"WHERE body @@ {q} AND id ~ '^[0-9]+$' ORDER BY ts_rank_cd(body, {q}) DESC, id LIMIT 5;"
        )
    out = subprocess.run(
        ["docker", "--context", "colima", "exec", "-i", "shrug-yb", "bash", "-c",
         'ysqlsh -h "$(hostname)" -U yugabyte -d shrug_test -v ON_ERROR_STOP=1 -qtA'],
        input="\n".join(sql), capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    got: dict[int, list] = {}
    for line in out.splitlines():
        if line.startswith("Q"):
            n, case, score = line[1:].split("|")
            got.setdefault(int(n), []).append({"case": int(case), "score": float(score)})
    for n, row in enumerate(asked):
        row[f"text {label}"] = got.get(n, [])


def table_arm(known: list[dict], unknown: list[dict]) -> None:
    cases = approved_cases()
    for row in known + unknown:
        run, project = row["run"], row["project"]
        test = next(r.test for r in run.card.failures() if plain(r.test) == row["test"])
        for situation, card in (("S1", run), ("S2", rename(run, project))):
            fit = [
                n for n, c in cases.items()
                if c.project == project and test in know.fitting(c, card)  # type: ignore[attr-defined]
            ]  # fmt: skip
            row[f"table {situation}"] = fit


def main() -> None:
    use_local()
    os.environ["SHRUG_MEKO_ENV"] = str(Path.home() / ".config" / "meko" / "local-bench.env")
    plain_pack = json.loads((WORK / "state.json").read_text("utf-8"))["datapack"]
    why_pack = with_why()
    known, unknown = questions()
    unknown += broken() + elsewhere()
    cases = approved_cases()
    print(f"{len(known)} failures with a known cause, {len(unknown)} without", flush=True)
    docs = {name: (BUILD / "data" / "kb" / name).read_text("utf-8") for name in KB}
    for label, pack, why in (("as written", plain_pack, False), ("with why", why_pack, True)):
        meko_arm(pack, known + unknown, label)
        texts: dict[int | str, str] = dict(docs)
        for n, c in cases.items():
            texts[n] = memory.paragraph(replace(c, because=WHY[n]) if why else c, "x" * 64)
        text_arm(known + unknown, texts, label)
        print(label, "done", flush=True)
    table_arm(known, unknown)
    approved = [memory.paragraph(replace(c, because=WHY[n]), "") for n, c in cases.items()]
    for row in known + unknown:
        row["unseen"] = not any(memory.quote(row["line"])[:60] in t for t in approved)
        del row["run"]
    OUT.write_text(json.dumps({"known": known, "unknown": unknown}, indent=1) + "\n", "utf-8")
    print("LOOKUP-DONE")


if __name__ == "__main__":
    main()
