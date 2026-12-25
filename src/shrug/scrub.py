"""Masks what must not leave the machine: home folders, logins in addresses, e-mail addresses, keys.

Keys are found by the formats in RULES and by the names of environment variables. Others are not recognised.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path

RULES = [
    (re.compile(r"(?<=://)[^/@\s]+@"), ""),  # user:password@ in an address
    (re.compile(r"(?i)\b[A-Z]:\\+Users\\+[^/\\\]:\"']+(?=\\)"), "~"),  # a Windows name may hold spaces
    (re.compile(r"(?i)(?:/Users|/home|\b[A-Z]:\\+Users)[/\\]+[^/\\\s\]:\"']+"), "~"),
    (
        re.compile(
            r"\b(?:(?:mko_tkn_|gh[pousr]_|github_pat_|glpat-|sk-|[sr]k_(?:live|test)_|xox[abprs]-|AKIA|AIza)"
            r"[\w-]{8,}|(?:hf|npm)_[A-Za-z0-9]{20,})"  # test names may start with hf_ or npm_ too
        ),
        "<key>",
    ),
    (re.compile(r"\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]*"), "<key>"),  # a JSON web token
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "<email>"),
]
SECRET_NAME = re.compile(r"(?i)key|token|secret|pass|credential")


def scrub_from(text: str, tree: Path) -> str:
    """For text from a run in `tree`: where a copy lies must not make two failures differ."""
    for place in sorted({str(tree), str(tree.resolve())}, key=len, reverse=True):
        text = text.replace(place, "<checkout>")
    return scrub(text)


def scrub(text: str, env: Mapping[str, str] = os.environ) -> str:
    for name, value in env.items():
        if len(value) >= 6 and SECRET_NAME.search(name):
            found = re.escape(value)
            if value.isalpha():  # "postgres" as a password: leave test_postgres.py alone
                found = rf"(?<!\w){found}(?!\w)"
            text = re.sub(found, "<secret>", text)
    home = str(Path.home())
    if len(home) > 1:
        text = text.replace(home, "~")
    for pattern, instead in RULES:
        text = pattern.sub(instead, text)
    return text
