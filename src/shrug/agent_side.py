"""What a coding agent uses: run, wave, collect, ask, send, check."""

from __future__ import annotations

import contextlib
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from . import collect as collecting
from . import excuse as excusing
from . import gaps, know, lab, memory
from .case import Case, loads
from .desk import FILES, NO_VERDICT, NOT_PROVEN, STORE, WAIT, agent, case_here, cases_here, keep_case, say
from .engine.excuse import NOT_YOURS, YOURS
from .local import Kept, Local
from .meko import Link, MekoAway, MekoError, connect, setting, switched_off
from .names import plain
from .replay import CantReplay
from .run import project_here, run


class Early:
    """Opens the connection while the tests run, so that the lookup itself fits into its few seconds."""

    def __init__(self, local: Local) -> None:
        self.local, self.ready, self.done = local, threading.Event(), threading.Event()
        self.link: Link | None = None
        self.conversation = ""
        self.cases: list[Case] = []
        self.listed = threading.Event()  # nothing more will be added to self.cases
        self.whole = False  # and they are all the approved causes there are
        self.unread = 0  # approved causes whose case file could not be opened
        self.thread = threading.Thread(target=self._hold, daemon=True)
        if not switched_off():
            self.thread.start()

    def _hold(self) -> None:
        try:
            self._connected()
        finally:
            self.ready.set()  # also when there is no connection: then nobody has to wait
            self.listed.set()

    def _connected(self) -> None:
        with (
            contextlib.suppress(MekoError, Exception),
            connect(timeout=20) as link,
            ThreadPoolExecutor(1) as beside,
        ):
            link.timeout = 10
            causes = beside.submit(memory.shared, link)  # not after the next line: it takes seconds
            self.conversation = memory.conversation_of(link, self.local, agent())
            self.link = link
            self.ready.set()
            for r in causes.result():  # so that a failure costs one search and nothing else
                if (head := memory.HEAD.search(r["text"])) and not self.done.is_set():
                    c = memory.get_case(link, self.conversation, agent(), head[3], FILES)
                    if c and c.key == head[2]:
                        self.cases.append(c)
                    else:
                        self.unread += 1
            self.whole = not self.done.is_set() and not self.unread
            self.listed.set()
            self.done.wait()

    def answer(self, kept: Kept, wait: float) -> know.Answer:
        """In its own thread, so that a slow answer costs `wait` seconds and no more."""
        got: list[know.Answer] = []

        def ask() -> None:
            if self.link is not None:
                got.append(know.ask(self.link, self.conversation, agent(), kept, wait, FILES))

        t0 = time.monotonic()
        if not self.ready.wait(wait):
            return know.Answer("slow", test=kept.card.failures()[0].test, seconds=wait)
        if self.link is None:
            return know.Answer("away", test=kept.card.failures()[0].test, seconds=time.monotonic() - t0)
        t = threading.Thread(target=ask, daemon=True)
        t.start()
        t.join(max(0.1, wait - (time.monotonic() - t0)))
        a = got[0] if got else know.Answer("slow", test=kept.card.failures()[0].test, seconds=wait)
        if a.state == "known":
            return a
        self.listed.wait(max(0.0, wait - (time.monotonic() - t0)))  # a quick miss can be ahead of the list
        whole = self.whole  # read before the scan: a case added after it was not looked at
        found = know.among(self.cases, kept)
        if found:
            return replace(found, seconds=time.monotonic() - t0)
        if a.state == "new" and not whole:  # the search can miss: only the whole list can say "new"
            if not self.listed.is_set():
                return replace(a, state="slow", seconds=wait)
            return replace(a, state="unread" if self.unread else "away")
        return a


def do_run(command: list[str], shuffle: bool) -> int:
    local = Local(STORE)
    asking = os.environ.get("SHRUG_ORIGIN") != "script"
    early = Early(local) if asking else None
    code, ids = run(command, STORE, shuffle or os.environ.get("SHRUG_SHUFFLE") == "1")
    for i in ids:
        kept = local.find(run=i)
        if kept is None:
            continue
        failed = kept.card.failures()
        print(
            f"shrug: run {i[:12]} {'failed' if failed or kept.card.exit_code else 'passed'}",
            file=sys.stderr,
            flush=True,
        )
        if failed and early is not None and os.environ.get("SHRUG_ANSWER") != "0":
            tell(local, early, kept)
    if early is not None:
        early.done.set()
    if ids and asking and not switched_off():
        send_later()
    return code


def tell(local: Local, early: Early, kept: Kept) -> None:
    if switched_off():
        unplugged = setting("SHRUG_MEKO") == "off"
        a = know.Answer("away" if unplugged else "unset", test=kept.card.failures()[0].test)
    else:
        a = early.answer(kept, float(os.environ.get("SHRUG_WAIT", WAIT)))
    if a.case is not None:
        keep_case(local, a.case)
    entry = {"run": kept.id, "state": a.state, "found_by": a.found_by, "seconds": round(a.seconds, 2)}
    entry |= {"case": a.case.number if a.case else None, "test": a.test}
    text = know.lines(a, excuse=True)
    if a.state in ("away", "unset") and (here := know.among(cases_here(local, kept.card.project), kept)):
        # Nobody can say whether the cause still stands, so the file only points at the command that can.
        text += know.lines(replace(here, state="looks like"))
    local.append("answers.jsonl", {**entry, "lines": text})
    print("\n".join(text), file=sys.stderr, flush=True)
    if a.state == "known" and a.case is not None:
        why = (
            f"Asked: has anyone explained {a.test}? Found by {a.found_by}: case {a.case.number}, approved, "
            f"proof {a.case.key}. Its pattern is on the card of run {kept.id[:12]}. So: check, don't re-run."
        )
        local.queue(memory.decision_entry(f"known cause for run {kept.id}", "\n".join(text), why))
    elif a.state == "new" and os.environ.get("SHRUG_ASK") != "0":
        print(
            "If you think this failure is not from your change, say why in one sentence: "
            'shrug wave "<your reason>"',
            file=sys.stderr,
        )


def send_later() -> None:
    """Sends in the background: tests are never held up."""
    log = (STORE / "send.log").open("a")
    subprocess.Popen(
        [sys.executable, "-m", "shrug.cli", "send"],
        stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True,
        env={**os.environ, "SHRUG_LATER": "1"},
    )  # fmt: skip


def do_send() -> int:
    local, hold = Local(STORE), "SHRUG_LATER" in os.environ
    with local.sending() as mine:
        if not mine or not local.waiting():
            return 0
        try:
            with connect() as link:
                say(f"shrug: sent {memory.send(link, local, agent(), hold)} records to {link.where}")
                with contextlib.suppress(MekoError):  # a list for the maintainer; the run is safe already
                    gaps.report(link, local, agent())
        except MekoAway as e:
            say(f"shrug: not sent, kept here: {e}")
        except MekoError as e:
            say(f"shrug: Meko refused a record, kept here: {e}")
            (STORE / "conversations.jsonl").unlink(missing_ok=True)  # it may be gone; ask again next time
    return 0


def do_wave(words: str, guess: str | None) -> int:
    local = Local(STORE)
    kept = local.find()
    if kept is None:
        say("shrug: there is no failed run in this folder.")
        return 0
    local.queue(memory.words_entry(kept.id, "asked", words))
    if guess:
        local.queue(memory.guess_entry(kept.id, guess))
    say(f"shrug: noted for run {kept.id[:12]}.")
    return do_send()


def do_collect(path: Path) -> int:
    local = Local(STORE)
    ids = {k.id[:12]: k.id for k in local.runs()}
    with path.open(encoding="utf-8") as f:
        for w in collecting.collect(f):
            if w.run in ids:
                local.queue(memory.words_entry(ids[w.run], w.source, w.words))
                say(f"{w.run} {w.source}: {w.words}")
        f.seek(0)
        if line := collecting.used(f):
            local.queue(memory.used_entry(local.session, line))
            say(line)
    return do_send()


def do_ask(path: Path) -> int:
    with connect() as link:
        c = memory.conversation_of(link, Local(STORE), agent())
        say("\n".join(know.lines(know.looks_like(link, c, agent(), path.read_text("utf-8"), project_here()))))
    return 0


def do_check(number: int, test: str, which: str | None) -> int:
    local = Local(STORE)
    kept = local.find(test=None, run=which) if which else last_of(local, test)
    c = case_here(local, number)
    if kept is None or c is None:
        say(
            "No verdict. "
            + ("There is no failed run of this test here." if kept is None else "No such case.")
        )
        return NO_VERDICT
    try:
        cells, there = lab.check(Path.cwd(), c, kept, test)
    except CantReplay as e:
        say(f"No verdict. {e}")
        return NO_VERDICT
    counts = str(cells)
    if there and cells.confirmed:
        text, code = f"Same cause. Case {number} explains this failure. Checked just now: {counts}.", 0
    elif there:
        text, code = f"Looks like case {number}, not confirmed: {counts}.", NOT_PROVEN
    else:
        text, code = f"Not case {number}: {c.condition.text} did not run before this test.", NOT_PROVEN
    say(text)
    why = f"Asked: is {test} case {number}? Replayed run {kept.id[:12]} in its recorded order: {counts}."
    local.append(
        "checks.jsonl", {"case": number, "test": test, "run": kept.id, "code": code, **asdict(cells)}
    )
    local.queue(memory.decision_entry(f"shrug check {number} --test {test}", text, why))
    if not switched_off():
        send_later()
    return code


def cause_for(local: Local, kept: Kept, test: str) -> Case | None:
    """The approved case whose pattern for this test is on the run's card: the one `shrug check` confirmed,
    else the first that Meko returns, else a case file that is already here."""

    def fits(c: Case | None) -> bool:
        if c is None or c.state != "approved" or not c.cells.proven or c.project != kept.card.project:
            return False
        if c.condition.kind != "test":
            return kept.card.conditions.get(c.condition.kind) == c.condition.value
        return test in know.fitting(c, kept)

    checked = [
        e["case"]
        for e in reversed(list(local.lines("checks.jsonl")))
        if e.get("code") == 0 and e.get("test") in (test, plain(test))
    ]
    if not switched_off():
        with contextlib.suppress(MekoError), connect() as link:
            conversation = memory.conversation_of(link, local, agent())
            # What the team shares now: a cause withdrawn on another machine must not excuse anything here.
            now = list(memory.shared_cases(link, conversation, agent(), FILES))
            for shared in (c for n in checked for c in now if c.number == n):
                if fits(shared):
                    return shared
            a = know.ask(link, conversation, agent(), kept, keep=FILES, about=test)
            if a.state != "known" or a.case is None or a.case.key not in {c.key for c in now}:
                a = know.among(now, kept, test) or know.Answer("new")
            if a.case is None:
                return None
            keep_case(local, a.case)
            return a.case
    # Meko is off or away: the copies in this folder are all there is.
    for c in (case_here(local, n) for n in checked):
        if fits(c):
            return c
    for path in sorted((local.folder / "cases").glob("case-*.json")):
        c = loads(path.read_text("utf-8"))
        if fits(c):
            return c
    return None


def do_excuse(test: str, base: str | None, which: str | None) -> int:
    local = Local(STORE)
    kept = local.find(run=which) if which else last_of(local, test)
    if kept is None:
        say(f"Not enough yet. There is no failed run of {plain(test)} here: run it with `shrug run` first.")
        return NOT_PROVEN
    full = next((r.test for r in kept.card.failures() if test in (r.test, plain(r.test))), test)
    c = cause_for(local, kept, full)
    if c is None:
        say(f"Not enough yet. No known cause for {plain(test)}, so nothing can be taken out of the way.")
        return NOT_PROVEN
    try:
        e = excusing.excuse(Path.cwd(), c, kept, full, base, say)
    except excusing.NothingToCompare as why:
        say(f"Not enough yet. {why}")
        return NOT_PROVEN
    except CantReplay as why:
        say(f"No verdict. {why}")
        return NO_VERDICT
    text = excusing.lines(e, c)
    say("\n".join(text))
    code = {NOT_YOURS: 0, YOURS: 1}.get(e.word, NOT_PROVEN)
    if code == 0 and e.others:
        code = NOT_PROVEN  # not this test's fault, but the change fails others that nobody has looked at
    record = {"case": c.number, "test": e.test, "run": kept.id, "base": e.base, "word": e.word, "why": e.why}
    record |= {"code": code, "cells": e.counts, "others": e.others, "seconds": e.seconds}
    local.append("excuses.jsonl", record)
    why_text = f"Asked: is {e.test} this change's fault? Four cells: {e.counts}. {e.why}"
    local.queue(memory.decision_entry(f"shrug excuse --test {plain(e.test)}", "\n".join(text), why_text))
    if not switched_off():
        send_later()
    return code


def last_of(local: Local, test: str) -> Kept | None:
    for k in reversed(local.runs()):
        if any(test in (r.test, r.test.split("[", 1)[0]) for r in k.card.failures()):
            return k
    return None
