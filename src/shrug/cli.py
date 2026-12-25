"""The `shrug` command."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .run import run


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="shrug", description=__doc__)
    parser.add_argument("--version", action="version", version=f"shrug {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run", help="run a test command unchanged and leave a run card")
    p.add_argument("command", nargs=argparse.REMAINDER, metavar="-- <test command>")
    args = parser.parse_args(argv)
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        p.error("which command? For example: shrug run -- pytest tests")
    return run(command, Path(".shrug"))


if __name__ == "__main__":
    sys.exit(main())
