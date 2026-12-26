"""`shrug excuse`: may this agent say "not my change"? It replays the failed run four ways.

With the working tree as it is, and with the commit where the branch left the target branch; each with the
known cause and without it (engine/excuse.py says what the four results allow). "Not yours" is refused when
the two sides can't be compared: other packages or compiled code, or a change to what the failing test is
made of. After a "not yours", the whole suite runs once on the changed tree, the cause left out.
"""

from __future__ import annotations

import ast
import fnmatch
import time
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from .case import Case
from .engine.excuse import EARLY, NOT_ENOUGH, NOT_YOURS, clearly_yours_early, judge, worse
from .engine.pile import file_of
from .engine.prove import EACH
from .lab import arm, before
from .local import Kept
from .names import covered, plain
from .replay import Arm, CantReplay, Checkout, Outcome, git, replay, usable

Say = Callable[[str], None]
MINUTES = 15
TARGETS = ("origin/HEAD", "main", "master")

PACKAGES = (
    "pyproject.toml", "setup.py", "setup.cfg", "requirements*.txt", "constraints*.txt", "environment.yml",
    "Pipfile*", "*.lock", "*-lock.json", "*-lock.yaml", "*.c", "*.pyx", "*.rs", "*.go",
)  # fmt: skip
SETTINGS = ("pytest.ini", ".pytest.ini", "tox.ini", "setup.cfg", "pyproject.toml")

DIFFERENT_PACKAGES = "The two sides differ in packages or compiled code"
EDITS_THE_TEST = "Your change edits this test or a helper it uses, so the two sides can't be compared"


class NothingToCompare(Exception):
    """ "Not enough yet" before any run was made. The text says why."""


@dataclass
class Sides:
    """What the replays of both trees saw."""

    a: list[str | None] = field(default_factory=list)
    b: list[str | None] = field(default_factory=list)
    c: list[str | None] = field(default_factory=list)
    d: list[str | None] = field(default_factory=list)
    loaded: set[str] = field(default_factory=set)
    testpaths: tuple[str, ...] = ()


@dataclass(frozen=True)
class Excuse:
    word: str
    why: str
    test: str
    base: str
    sides: Sides
    others: tuple[str, ...] | None = None  # None: the whole suite was not run
    seconds: float = 0.0

    @property
    def counts(self) -> dict[str, list[int]]:
        cells = {"a": self.sides.a, "b": self.sides.b, "c": self.sides.c, "d": self.sides.d}
        return {name: [sum(r is not None for r in runs), len(runs)] for name, runs in cells.items()}


def base_commit(top: Path, given: str | None) -> str:
    """Where this branch left the target branch, or the commit given with --base."""
    if given:
        return git(top, "rev-parse", "--verify", f"{given}^{{commit}}")
    for name in TARGETS:
        try:
            return git(top, "merge-base", "HEAD", name)
        except CantReplay:
            continue
    raise NothingToCompare("Can't find where this branch left the target branch. --base names a commit.")


def changes(top: Path, base: str) -> list[str]:
    """Every file that differs between the base commit and the working tree, untracked ones included."""
    tracked = git(top, "diff", "--name-only", "--no-renames", "-z", base).split("\0")
    untracked = git(top, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    found = {p for p in (*tracked, *untracked) if p}
    return sorted(p for p in found if not p.endswith(".pyc") and "__pycache__" not in p.split("/"))


def is_package_file(path: str) -> bool:
    parts = path.split("/")
    return "requirements" in parts[:-1] or any(fnmatch.fnmatch(parts[-1], p) for p in PACKAGES)


def only_other_tests(old: str, new: str, keep: tuple[str, ...]) -> bool:
    """Do the two versions of a test file differ only inside other `test_` functions, or by new ones?
    `keep` is the path of the failing test inside the file, such as ("TestDates", "test_today")."""
    try:
        trees = ast.parse(old), ast.parse(new)
    except (SyntaxError, ValueError):
        return False
    known = set(_tests(trees[0].body, ()))
    changed: set[str] = set()
    for tree, is_new in zip(trees, (False, True), strict=True):
        _blank(tree.body, (), keep, known if is_new else None, changed)
    used = {n.id for t in trees for n in ast.walk(t) if isinstance(n, ast.Name)}
    used |= {n.attr for t in trees for n in ast.walk(t) if isinstance(n, ast.Attribute)}
    if changed & used:  # a test that other code calls is a helper
        return False
    return ast.dump(trees[0]) == ast.dump(trees[1])


def _tests(body: Sequence[ast.stmt], path: tuple[str, ...]) -> list[tuple[str, ...]]:
    found = []
    for node in body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name.startswith("test"):
            found.append((*path, node.name))
        elif isinstance(node, ast.ClassDef):
            found += _tests(node.body, (*path, node.name))
    return found


def _blank(
    body: list[ast.stmt],
    path: tuple[str, ...],
    keep: tuple[str, ...],
    known: set[tuple[str, ...]] | None,
    names: set[str],
) -> None:
    """Empties every other test. In the new version (`known` is set), tests that are new go away."""
    for node in list(body):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name.startswith("test"):
            here = (*path, node.name)
            if here == keep:
                continue
            names.add(node.name)
            if known is not None and here not in known:
                body.remove(node)
            else:
                node.body = [ast.Pass()]
        elif isinstance(node, ast.ClassDef):
            _blank(node.body, (*path, node.name), keep, known, names)


def test_root(target: str) -> str:
    """The outermost folder above the test that is called test or tests, else the test's own folder."""
    parts = PurePosixPath(target).parts[:-1]
    named = next((i for i, p in enumerate(parts) if p in ("test", "tests")), None)
    return str(PurePosixPath(target).parent) if named is None else "/".join(parts[: named + 1])


def touched(changed: Sequence[str], test: str, sides: Sides, old: Path, new: Path, prefix: str) -> list[str]:
    """The changed files that are part of what the failing test is made of. `old` and `new` are the two
    trees, `prefix` is where pytest runs inside the repository ("" for its root)."""
    target = file_of(test)
    folders = [f.strip("/") for f in sides.testpaths] or [test_root(target)]
    keep = tuple(plain(test).split("::")[1:])
    found = []
    for path in changed:
        name = path.rsplit("/", 1)[-1]
        if name == "conftest.py":
            found.append(path)
            continue
        if prefix and not path.startswith(prefix):
            continue
        here = path.removeprefix(prefix)
        if here in SETTINGS:
            found.append(path)
            continue
        # a test folder that is the root would make every product file "part of the test"
        inside = any(here == target if f == "." else here == f or here.startswith(f + "/") for f in folders)
        if not inside and here != target:
            continue
        if here.endswith(".py"):
            if here not in sides.loaded and here != target:
                continue
            before_, after = old / here, new / here
            if before_.is_file() and after.is_file():
                mine = keep if here == target else ()
                if only_other_tests(before_.read_text("utf-8"), after.read_text("utf-8"), mine):
                    continue
        found.append(path)
    return found


def excuse(
    tree: Path, c: Case, kept: Kept, test: str, base: str | None = None, say: Say = lambda _: None
) -> Excuse:
    """`tree` is the agent's working folder, `kept` its failed run of `test`."""
    t0 = time.monotonic()
    target = next((r.test for r in kept.card.failures() if test in (r.test, plain(r.test))), None)
    order = before(kept, target, ()) if target else None
    if target is None or order is None:
        raise NothingToCompare("There is no recorded failed run of this test here. Run it with `shrug run`.")
    cause = c.condition
    if cause.kind == "test" and not any(covered(t, cause.names) for t in order[:-1]):
        raise NothingToCompare(f"No known cause: {cause.text} did not run before this test.")
    top = Path(git(tree, "rev-parse", "--show-toplevel")).resolve()
    tree = tree.resolve()
    prefix = tree.relative_to(top).as_posix() + "/" if tree != top else ""
    commit = base_commit(top, base)
    changed = changes(top, commit)
    if not changed:
        raise NothingToCompare("Both sides are the same code: there is nothing to compare.")
    runs = 4 * EACH
    minutes = min(MINUTES, max(1, round(runs * kept.card.seconds / 60)))
    say(
        f"Up to {runs} replays of {len(order)} tests, compared with commit {commit[:7]}. "
        f"The recorded run took {kept.card.seconds:.1f} s, so about {minutes} min; it stops at {MINUTES}."
    )
    present = cause.names if cause.kind == "test" else ()
    deadline = t0 + MINUTES * 60
    sides = Sides()
    with Checkout(top, commit) as checkout:
        old = checkout / prefix if prefix else checkout

        def once(where: Path, with_cause: bool, i: int) -> str | None:
            o = replay(where, order, arm(cause, with_cause, i), kept.card.versions)
            if where == old and not o.ran:
                raise NothingToCompare("This test does not exist without your change.")
            usable(o, present if with_cause else ())
            sides.loaded |= set(o.loaded)
            sides.testpaths = o.testpaths or sides.testpaths
            return _message(o)

        for i in range(EACH):
            if time.monotonic() > deadline:
                break
            sides.b.append(once(tree, False, i))
            sides.d.append(once(old, False, i))
            if i + 1 == EARLY and clearly_yours_early(sides.b, sides.d):
                break
        blocked = ""
        if any(is_package_file(p) for p in changed):
            blocked = f"{DIFFERENT_PACKAGES}."
        elif edited := touched(changed, target, sides, old, tree, prefix):
            blocked = f"{EDITS_THE_TEST} ({', '.join(edited[:3])})."
        if not worse(sides.b, sides.d) and not blocked:
            for i in range(EACH):
                if time.monotonic() > deadline:
                    break
                sides.a.append(once(tree, True, i))
                sides.c.append(once(old, True, i))
            # a helper that only the run with the cause loads
            if edited := touched(changed, target, sides, old, tree, prefix):
                blocked = f"{EDITS_THE_TEST} ({', '.join(edited[:3])})."
    v = judge(sides.a, sides.b, sides.c, sides.d, blocked)
    others = None
    if v.word == NOT_YOURS:
        others = rest_of_the_suite(tree, c, kept, target, say)
    return Excuse(v.word, v.why, target, commit, sides, others, round(time.monotonic() - t0, 1))


def _message(o: Outcome) -> str | None:
    if o.failure is None:
        return None
    return o.message or f"{o.failure.type}: {o.failure.line}"


def rest_of_the_suite(tree: Path, c: Case, kept: Kept, target: str, say: Say) -> tuple[str, ...]:
    """Once, on the changed tree: the recorded order, then what that run did not have, the cause left out."""
    worker = next(w for w in kept.card.workers if any(r.test == target for r in kept.card.results(w)))
    order = [r.test for r in kept.card.results(worker) if (tree / file_of(r.test)).is_file()]
    folders = {file_of(t).split("/")[0] if "/" in file_of(t) else "." for t in order}
    say("Running the rest of the suite once, without the cause ...")
    everything = ["."] if "." in folders else sorted(folders)
    drop: Collection[str] = c.condition.names if c.condition.kind == "test" else ()
    quiet = Arm(drop=tuple(drop)) if c.condition.kind == "test" else arm(c.condition, False, 0)
    o = replay(tree, order, quiet, kept.card.versions, everything=everything)
    return tuple(sorted({plain(t) for t in o.broke} - {plain(target)}))


def lines(e: Excuse, c: Case) -> list[str]:
    """What is printed: the verdict in fixed words, then the four counts."""
    t = plain(e.test)
    n = e.counts

    def cell(name: str) -> str:
        return f"{n[name][0]} of {n[name][1]}" if n[name][1] else "not run"

    table = [
        f"Failures             cause present   cause absent   (base: {e.base[:7]})",
        f"with your change     {cell('a'):<15} {cell('b')}",
        f"without your change  {cell('c'):<15} {cell('d')}",
    ]
    if e.word == NOT_YOURS:
        out = [
            f"This failure is not yours: {t}. It happens without your change too. Here is the cause.",
            f"Case {c.number}: {c.title} {c.because}".rstrip(),
            "Command: pytest " + " ".join(c.command),
            *table,
            "0 failures in 20 rules out only breaks that show in at least 14% of runs.",
        ]
        if e.others:
            out.append(f"Not looked at yet. {len(e.others)} other tests fail with your change:")
            out += [f"  {name}" for name in e.others[:10]]
        return out
    head = "Yours." if e.word != NOT_ENOUGH else "Not enough yet."
    return [f"{head} {t}: {e.why}", *table]
