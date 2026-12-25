"""The `shrug` command."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from . import __version__, agent_side, maintainer_side
from .desk import NO_VERDICT, say
from .meko import MekoError


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(prog="shrug", description=__doc__)
    top.add_argument("--version", action="version", version=f"shrug {__version__}")
    sub = top.add_subparsers(dest="cmd", required=True)

    def add(name: str, text: str) -> argparse.ArgumentParser:
        return sub.add_parser(name, help=text, description=text)

    p = add("run", "run a test command unchanged and leave a run card")
    p.add_argument("--shuffle", action="store_true", help="run the files in a random, recorded order")
    p.add_argument("command", nargs=argparse.REMAINDER, metavar="-- <test command>")
    p = add("wave", "say in one sentence why the last failure is not from your change")
    p.add_argument("words")
    p.add_argument("--guess", help="what you think causes it; stays private")
    add("collect", "find the agent's own words in a session record").add_argument("session", type=Path)
    add("ask", "look up a pasted failure log").add_argument("--log", type=Path, required=True)
    add("send", "send what is still waiting here")
    p = add("check", "replay your own failed run, 3 times with the known cause and 3 without")
    p.add_argument("case", type=int)
    p.add_argument("--test", required=True)
    p.add_argument("--run", help="another run than the last failed one")
    p = add("excuse", "is this failure from my change? replays it with and without the change and the cause")
    p.add_argument("--test", required=True)
    p.add_argument("--base", help="the commit to compare with; default: where this branch left the target")
    p.add_argument("--run", help="another run than the last failed one")
    p = add("pool", "read every run from Meko and name a suspect, or say what is missing")
    p.add_argument("--project", help="default: the project of this folder")
    p.add_argument("--json", action="store_true")
    add("rebuild", "empty the run table and fill it again from Meko")
    p = add("prove", "20 runs with the suspect, 20 without; keeps the shortest command")
    p.add_argument("--suspect", help="a test, a file, or for example workers=2")
    p.add_argument("--test", help="the failing test to use")
    p.add_argument("--on", help="the commit to replay on")
    p.add_argument("--project", help="default: the project of this folder")
    p = add("approve", "maintainer: run the command again, then share the cause")
    p.add_argument("case", type=int)
    p.add_argument("--because", help="why it happens, in your words, at most 200 characters")
    p.add_argument("--by", help="who approves")
    p.add_argument("--simulated", action="store_true", help="mark this approval as made by a script")
    p.add_argument("--on", help="the commit to replay on")
    p = add("share", "maintainer: share a team decision")
    p.add_argument("memory")
    p.add_argument("--yes", action="store_true")
    p.add_argument("--by", help="who approves")
    p.add_argument("--simulated", action="store_true", help="mark this approval as made by a script")
    p = add("recheck", "does the cause still hold? 20 runs with it, 20 without")
    p.add_argument("case", type=int)
    p.add_argument("--on", help="the commit to replay on")
    add("gaps", "maintainer: failures the shared memory could not explain")
    p = add("retire", "maintainer: withdraw a cause or a team decision, and ask again")
    p.add_argument("what", help="a case number, or the memory id of a decision")
    add("why", "the whole trail behind a case").add_argument("case", type=int)
    return top


def main(argv: Sequence[str] | None = None) -> int:
    top = parser()
    args = top.parse_args(argv)
    if args.cmd == "run":
        command = args.command[1:] if args.command[:1] == ["--"] else args.command
        if not command:
            top.error("which command? For example: shrug run -- pytest tests")
        return agent_side.do_run(command, args.shuffle)
    actions: dict[str, Callable[[], int]] = {
        "wave": lambda: agent_side.do_wave(args.words, args.guess),
        "collect": lambda: agent_side.do_collect(args.session),
        "ask": lambda: agent_side.do_ask(args.log),
        "send": agent_side.do_send,
        "check": lambda: agent_side.do_check(args.case, args.test, args.run),
        "excuse": lambda: agent_side.do_excuse(args.test, args.base, args.run),
        "pool": lambda: maintainer_side.do_pool(args.project, args.json),
        "rebuild": maintainer_side.do_rebuild,
        "prove": lambda: maintainer_side.do_prove(args),
        "approve": lambda: maintainer_side.do_approve(args),
        "share": lambda: maintainer_side.do_share(args.memory, args.yes, args.by, args.simulated),
        "recheck": lambda: maintainer_side.do_recheck(args.case, args.on),
        "gaps": maintainer_side.do_gaps,
        "retire": lambda: maintainer_side.do_retire(args.what),
        "why": lambda: maintainer_side.do_why(args.case),
    }
    try:
        return actions[args.cmd]()
    except MekoError as e:
        say(f"shrug: Meko: {e}")
        return NO_VERDICT


if __name__ == "__main__":
    sys.exit(main())
