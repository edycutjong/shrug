"""The two project trees B2's agents work in: freezegun and crom, each with a branch `split` on which the
guilty test file is split into new files (situation S2: the cause has another name).

    python bench/b2/projects.py          makes ~/.cache/shrug/bench/b2/projects/<name>

The split is by top-level test function or class, with the same header. It renames nothing inside, so git
can't pair the old file with a new one and a name-based table has nothing to match.
"""

from __future__ import annotations

import ast
import json
import shutil
import subprocess
from pathlib import Path

from common import CASES, SOURCES, WORK

PROJECTS = WORK / "projects"
# freezegun's file holds two short tests, so each new file also says what it is for; without the words,
# git would still pair one half with the old file.
ABOUT = (
    '"""Tests of the helper that marks a test as made for CPython only.\n\n'
    "`cpython_only` wraps a test function so that another interpreter skips it instead of failing it.\n"
    "These tests load the package and the helpers again under a patched interpreter name, because the\n"
    "decision is taken when the modules are imported and not when the wrapped function is called.\n"
    "They moved here when the old catch-all file of helper tests was tidied up, one topic per file,\n"
    "so that a failure says at a glance which part of the package it belongs to. Keep them small.\n"
    '"""\n'
)
SPLIT = {
    "freezegun": (
        "tests/test_utils.py",
        {
            "tests/test_platform_marks.py": ("test_should_not_skip_cpython",),
            "tests/test_runtime_flags.py": ("test_should_skip_non_cpython",),
        },
    ),
    "crom": (
        "tests/test_model.py",
        {
            "tests/test_factory_io.py": ("TestFactorySetup", "TestFactorySerialization", "TestProcessTSV"),
            "tests/test_identifiers.py": ("TestBuildClasses", "TestBuildClass", "TestAutoIdentifiers"),
            "tests/test_resources.py": (
                "TestBaseResource", "TestPropertyCache", "TestMagicMethods", "TestObjectEquality",
            ),
        },
    ),
}  # fmt: skip


def git(where: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True, check=True).stdout


def split(where: Path, name: str) -> None:
    old, new = SPLIT[name]
    lines = (where / old).read_text("utf-8").splitlines(keepends=True)
    tree = ast.parse("".join(lines))
    tops: dict[str, str] = {}
    first = len(lines)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef | ast.ClassDef):
            start = min([node.lineno, *(d.lineno for d in node.decorator_list)]) - 1
            first = min(first, start)
            tops[node.name] = "".join(lines[start : node.end_lineno])
    header = "".join(lines[:first]).rstrip() + "\n"
    wanted = [n for names in new.values() for n in names]
    assert sorted(wanted) == sorted(tops), f"{name}: {sorted(tops)}"
    for path, names in new.items():
        about = ABOUT if name == "freezegun" else ""
        (where / path).write_text(
            about + header + "".join(f"\n\n{tops[n].rstrip()}\n" for n in names), "utf-8"
        )
    (where / old).unlink()


def make(name: str) -> Path:
    where = PROJECTS / name
    shutil.rmtree(where, ignore_errors=True)
    PROJECTS.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "clone", "-q", str(SOURCES / name), str(where)], check=True)
    git(where, "checkout", "-q", "-B", "main", CASES[name].commit)
    git(where, "checkout", "-q", "-B", "split")
    split(where, name)
    git(where, "add", "-A")
    git(where, "-c", "user.name=b2", "-c", "user.email=b2@example.invalid", "commit", "-qm",
        "tidy up the tests: one large file becomes several")  # fmt: skip
    # The rival: the same causes and documents as the datapack holds, as one file committed in git.
    for branch in ("main", "split"):
        git(where, "checkout", "-q", "-B", f"notes-{branch}", branch)
        shutil.copy(WORK / "TEAM-NOTES.md", where / "TEAM-NOTES.md")
        # With the case files the causes came from, so that `shrug check 1` runs there as it does with Meko.
        cases = where / ".shrug" / "cases"
        cases.mkdir(parents=True, exist_ok=True)
        for file in sorted((WORK / "cases").glob("case-*.json")):
            if json.loads(file.read_text("utf-8"))["project"] == name:
                shutil.copy(file, cases / file.name)
        (cases.parent / ".gitignore").write_text("*\n", "utf-8")
        git(where, "add", "-f", "TEAM-NOTES.md", ".shrug")
        git(where, "-c", "user.name=b2", "-c", "user.email=b2@example.invalid", "commit", "-qm",
            "notes: what this team knows about failing tests")  # fmt: skip
    git(where, "checkout", "-q", "main")
    return where


if __name__ == "__main__":
    for name in SPLIT:
        print(make(name))
