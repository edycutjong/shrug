"""Masks what must not leave the machine: home folders, logins in addresses, e-mail addresses, keys."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from pathlib import Path

RULES = [
    (re.compile(r"(?<=://)[^/@\s]+@"), ""),  # user:password@ in an address
    (re.compile(r"(?i)(?:/Users|/home|\b[A-Z]:\\+Users)[/\\]+[^/\\\s\]:\"']+"), "~"),
    (re.compile(r"\b(?:mko_tkn_|gh[pousr]_|github_pat_|sk-|xox[abprs]-|AKIA|AIza)[\w-]{8,}"), "<key>"),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "<email>"),
]
SECRET_NAME = re.compile(r"(?i)key|token|secret|passw|credential")


def scrub(text: str, env: Mapping[str, str] = os.environ) -> str:
    for name, value in env.items():
        if len(value) >= 8 and SECRET_NAME.search(name):
            text = text.replace(value, "<secret>")
    home = str(Path.home())
    if len(home) > 1:
        text = text.replace(home, "~")
    for pattern, instead in RULES:
        text = pattern.sub(instead, text)
    return text
