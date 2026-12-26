"""What a maintainer uses: pool, rebuild, prove, approve, share, recheck, retire, why."""

from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
from collections.abc import Callable, Sequence
from dataclasses import asdict, replace
from pathlib import Path

from . import gaps, lab, maintain, memory, table
from .case import Case, Condition
from .desk import (
    FILES,
    GONE,
    NO_VERDICT,
    NOT_FINDABLE,
    NOT_PROVEN,
    REFUSED,
    STORE,
    as_maintainer,
    aside,
    case_here,
    keep_case,
    say,
)
from .engine.pile import Run, run_of
from .engine.pool import DEALS, Verdict, judge, twins
from .local import Kept, Local
from .meko import Link, MekoError, connect
from .replay import CantReplay
from .run import project_here
from .scrub import scrub

GONE_SLOWLY = "Withdrawn. Asked again: it still comes back."


def the_pile(
    link: Link, project: str | None, say: Callable[[str], None] = say
) -> tuple[memory.Harvest, list[Run]]:
    """Two projects can have tests of the same name, so a pile is always one project's."""
    h = memory.harvest(link)
    say(f"Read from {link.where}: {h}.")
    runs = h.runs(project)
    if project and not runs and h.cards:
        say(f"No runs of {project} there. --project takes one of: {', '.join(projects(h))}.")
    return h, runs


def projects(h: memory.Harvest) -> list[str]:
    return sorted({c.project for c in h.cards.values()})


def show(v: Verdict, runs: Sequence[Run] = ()) -> None:
    fails = len(v.failing_tests)
    say(f"{v.runs} runs in the pile, {fails} different tests failed.")
    if v.fixed_order:
        say(
            "Can't judge order yet. Every run had the same tests in the same order. "
            "Try `shrug run --shuffle`."
        )
    for s in (*v.suspects, *v.second):
        a, b, c, d = s.counts
        say(f"{'Second suspect' if s.second else 'Suspect'}: {s.name}. Not proven.")
        say(f"  Tests that ran after it: a failure in {a} of {a + b} runs.")
        say(f"  Tests that ran before it, or without it: a failure in {c} of {c + d} runs.")
        say(f"  score {s.score:.2g}; {s.as_good} of {DEALS} reshuffled piles score as well.")
        others = [t for t in twins(s.tests, runs) if t not in s.tests] if s.tests else []
        if others:
            say(f"  It never ran without {', '.join(others[:3])}, so the pile can't tell them apart.")
    if v.state == "late":
        say("It fails when it runs late. No single test explains it.")
    if v.state == "not enough":
        more = f"About {v.more_runs} more runs could settle it (an estimate)." if v.more_runs else ""
        say(f"Not enough yet. {more}".strip())


def do_pool(project: str | None, as_json: bool) -> int:
    with connect() as link:
        _, runs = the_pile(link, project or project_here(), aside if as_json else say)
    v = judge(runs, estimate=True)
    if url := os.environ.get("SHRUG_DB"):
        table.check(url, runs, v, project or project_here(), aside if as_json else say)
    say(json.dumps(asdict(v), indent=1)) if as_json else show(v, runs)
    return 0


def do_rebuild() -> int:
    with connect() as link:
        h, _ = the_pile(link, None)
    counts = table.rebuild(os.environ["SHRUG_DB"], h)
    say(f"Run table rebuilt: {counts}.")
    return 0


def do_prove(args: argparse.Namespace) -> int:
    local = Local(STORE)
    with connect() as link:
        conversation = memory.conversation_of(link, local, as_maintainer())
        project = args.project or project_here()
        h, runs = the_pile(link, project)
        guesses = read_guesses(link, conversation) if not args.suspect else []
        cards = [Kept(i, c, {}, "") for i, c in h.cards.items() if c.project == project]
        v = judge(runs)
        numbers = {
            "runs": v.runs, "failing_tests": len(v.failing_tests), "score": v.score, "as_good": v.as_good,
            "deals": DEALS, "suspects": [asdict(s) for s in v.suspects], "from": link.where,
        }  # fmt: skip
        todo = nominations(args.suspect, v, guesses, cards)
        if not todo:
            show(v, runs)
            say("That condition isn't on any card." if args.suspect else "Nothing to prove yet.")
            return NOT_PROVEN
        c, spent, failed_guesses = None, 0, 0
        for condition, source in todo[:3]:
            say(f"Suspect: {condition.text} (from {source})")
            try:
                c = lab.prove(
                    Path.cwd(), cards, runs, condition,
                    on=args.on, test=args.test, say=say, spent=spent,
                    pool={**numbers, "nominated_by": source},
                )  # fmt: skip
            except CantReplay as e:
                say(f"No verdict. {e}")
                if len(todo) == 1:
                    return NO_VERDICT
                continue
            spent = c.experiment.get("runs", spent)
            if c.state == "proven":
                break
            failed_guesses += source == "a guess"
        if c is None:
            return NO_VERDICT
        c = replace(c, number=memory.next_number(link))
        waved = [i for i in h.shrugs() if h.cards[i].project == c.project]
        c = memory.attach(c, h, waved)
        proof = memory.put_case(link, conversation, as_maintainer(), c)
        back = memory.get_case(link, conversation, as_maintainer(), proof)
        path = keep_case(local, c)
        same = "the same" if back is not None and back.dumps() == c.dumps() else "NOT the same"
        say(verdict_line(c))
        say(f"Command: pytest {' '.join(c.command)}")
        say(f"Case {c.number}, version {c.version}: {path}")
        say(f"Stored in {link.where} as artifact {proof[:12]}. Read back by its hash: {same}.")
        local.queue(
            memory.decision_entry(
                f"shrug prove {c.condition.text}", verdict_line(c), json.dumps(c.experiment)
            ),
            as_maintainer(),
        )
        memory.send(link, local, as_maintainer())
    return 0 if c.state == "proven" else NOT_PROVEN


def verdict_line(c: Case) -> str:
    n = c.cells
    counts = f"F{str(n)[1:]}."
    if n.proven and c.state in ("proven", "approved", "retired"):  # a suspect's first 20 and 20 are not all
        return f"Proven. {counts}"
    return f"{'Not proven' if c.state == 'not proven' else 'Not enough yet'}. {counts}"


def read_guesses(link: Link, conversation: str) -> list[str]:
    got = link.call(
        "memory_search", "private guesses to test next",
        query=memory.GUESS, conversation_id=conversation, agent_id=as_maintainer(), limit=20,
    )  # fmt: skip
    rows = got.get("results", []) if isinstance(got, dict) else []
    texts = [str(r.get("memory") or r.get("data") or "") for r in rows]
    return [t for t in texts if t.startswith(memory.GUESS)]


def nominations(
    named: str | None, v: Verdict, guesses: Sequence[str], cards: Sequence[Kept]
) -> list[tuple[Condition, str]]:
    """The suspect to try: the one named, else the pool's, else what a guess names and a card has."""
    if named:
        c = lab.conditions_of(named, cards)
        return [(c, "you")] if c else []
    found = []
    for s in (*v.suspects, *v.second):
        kind, _, value = s.name.partition("=")
        if s.tests:
            names = (s.name,) if "::" not in s.name else s.tests
            found.append((Condition("test", names), "the pool"))
        elif c := recorded(cards, kind, value):
            found.append((c, "the pool"))
    for g in guesses:
        for name in re.findall(r"[\w./-]+\.py(?:::\w+)*|(?:workers|hash_seed|tz)=\S+", g):
            c = lab.conditions_of(name, cards)
            if c and all(c != old for old, _ in found):
                found.append((c, "a guess"))
    return found


def recorded(cards: Sequence[Kept], kind: str, value: str) -> Condition | None:
    """A run-wide condition as some card recorded it: the table only knows its group, say "more than one"."""
    for k in cards:
        if run_of(k.id, k.card).conditions.get(kind) == value:
            return lab.conditions_of(f"{kind}={k.card.conditions[kind]}", [k])
    return None


def do_approve(args: argparse.Namespace) -> int:
    local = Local(STORE)
    c = case_here(local, args.case)
    if c is None or c.state not in ("proven", "approved", "retired"):
        say("Refused. There is no proven case with this number here.")
        return REFUSED
    with connect() as link:
        conversation = memory.conversation_of(link, local, as_maintainer())
        try:
            done = maintain.approve(
                link, conversation, as_maintainer(), c, Path.cwd(), {},
                because=args.because or "", by=args.by or "", simulated=args.simulated, on=args.on, say=say,
                wait=float(os.environ.get("SHRUG_FINDABLE", "60")),
            )  # fmt: skip
        except CantReplay as e:
            say(f"No verdict. {e}")
            return NO_VERDICT
        if done is None:
            say("Refused. The command did not hold just now, so nothing was shared.")
            return REFUSED
        keep_case(local, done.case)
        why = f"The command held in the same call: {json.dumps(done.case.approved['cells'])}."
        local.queue(
            memory.decision_entry(f"shrug approve {c.number}", f"shared as {done.memory}", why),
            as_maintainer(),
        )
        memory.send(link, local, as_maintainer())
        entry = f"case {done.case.number}, shared entry {done.memory}"
        if done.seconds is None:
            say(f"Shared, not findable yet: {entry}. Meko's search has not returned it.")
            return NOT_FINDABLE
        say(f"{'Approved' if done.new else 'Already shared'}: {entry}. Findable after {done.seconds} s.")
        try:
            both = maintain.other_road(link, conversation, as_maintainer(), done.case)
            say(f"Meko's other search, context_search: {'finds it too' if both else 'does not find it'}.")
        except MekoError as e:  # the approval stands
            say(f"Meko's other search, context_search, did not answer: {e}")
        with contextlib.suppress(MekoError):  # an older Meko has no self-learning
            for line in gaps.close(link, conversation, done.case):
                say(f"Asked Meko again: {line}")
    return 0


def do_gaps() -> int:
    """The detective's work list: failures the shared memory could not explain, from Meko's own search log."""
    local = Local(STORE)
    with connect() as link:
        conversation = memory.conversation_of(link, local, as_maintainer())
        explained = set()
        for r in memory.shared(link):
            head = memory.HEAD.search(r["text"])
            if head and (c := memory.get_case(link, conversation, as_maintainer(), head[3], FILES)):
                explained |= c.tests
        found = [g for g in gaps.open_gaps(link, conversation) if g.test not in explained]
        say(f"{len(found)} failures that {link.where} could not explain well:")
        for g in found:
            say(f"  {g.test} ({g.band}): {g.question.splitlines()[0][:120]}")
    return 0


def do_recheck(number: int, on: str | None) -> int:
    c = case_here(Local(STORE), number)
    if c is None:
        say("No such case.")
        return NO_VERDICT
    try:
        cells, commit = lab.again(Path.cwd(), c, {}, on)
    except CantReplay as e:
        say(f"Can't replay. {e}. Nothing was withdrawn.")
        return NO_VERDICT
    say(f"F{str(cells)[1:]}, on commit {commit[:7]}.")
    say("Still holds." if cells.proven else "It no longer holds.")
    return 0 if cells.proven else GONE


def do_retire(what: str) -> int:
    """`what` is a case number, or the memory id of a team decision."""
    local = Local(STORE)
    if not what.isdigit():
        with connect() as link:
            conversation = memory.conversation_of(link, local, as_maintainer())
            away = maintain.unshare(link, conversation, as_maintainer(), what)
        if away is None:
            say("Refused. No such decision is shared. A cause is withdrawn by its case number.")
            return REFUSED
        say("Withdrawn. Asked again: it no longer comes back." if away else GONE_SLOWLY)
        return 0
    c = case_here(local, int(what))
    if c is None:
        say("Refused. No such case.")
        return REFUSED
    with connect() as link:
        conversation = memory.conversation_of(link, local, as_maintainer())
        c, gone = maintain.retire(link, conversation, as_maintainer(), c, say)
        keep_case(local, c)
    say("Asked again: it no longer comes back." if gone else "Asked again: it still comes back.")
    return 0


def do_share(memory_id: str, yes: bool, by: str | None = None, simulated: bool = False) -> int:
    local = Local(STORE)
    with connect() as link:
        conversation = memory.conversation_of(link, local, as_maintainer())
        got = link.call(
            "memory_get_by_id", "show it first", memory_id=memory_id, conversation_id=conversation
        )
        say(str(got.get("memory") or got.get("data") or got))
        if not yes and input("Share this with the whole team? yes/no: ").strip().lower() != "yes":
            say("Not shared.")
            return REFUSED
        who = scrub(by or "") or "the maintainer"
        approval = f"Approved by {who}{', simulated by a script' if simulated else ''}."
        try:
            seconds = maintain.share(link, conversation, as_maintainer(), memory_id, approval)
        except PermissionError as e:
            say(f"Refused. {e}")
            return REFUSED
        local.append("shared.jsonl", {"memory": memory_id, "approval": approval})
        say(f"Shared: {memory_id}")
        if seconds is None:
            say("Not findable yet. Meko's search has not returned it.")
            return NOT_FINDABLE
        say(f"Findable after {seconds} s.")
    return 0


def do_why(number: int) -> int:
    c = case_here(Local(STORE), number)
    if c is None:
        say("No such case.")
        return NO_VERDICT
    p, e = c.pool, c.experiment
    say(f"Case {c.number} (version {c.version}, {c.state}): {c.title}")
    if c.because:
        say(f"Why, in the maintainer's words: {c.because}")
    say(f"Pool: {p.get('runs')} runs, {p.get('failing_tests')} failing tests, score {p.get('score')}, "
        f"{p.get('as_good')} of {p.get('deals')} reshuffled piles as good. "
        f"Read from {p.get('from')}.")  # fmt: skip
    say(f"Experiment on commit {c.commit[:7]}, {e.get('runs')} runs. {verdict_line(c)}")
    say(f"Command: pytest {' '.join(c.command)}")
    for s in c.shrugs:
        say(
            f"Shrug ({s['source']}): run {s['run'][:12]}, "
            f"conversation {s['conversation']}, message {s['message']}"
        )
    if c.approved:
        say(
            f"Approved by {c.approved['by']} at {c.approved['at']}"
            + (" (simulated)" if c.approved["simulated"] else "")
        )
    return 0
