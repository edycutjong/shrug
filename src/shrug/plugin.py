"""The pytest side: writes down order, outcome and versions. In a normal run it touches nothing.

Active only when `shrug` asks for it (SHRUG_RESULTS names the file; each pytest run adds one line to it).
The variable is hidden while the tests run, so a pytest that a test starts itself leaves no card.
It takes no time stamps: a test may leave a frozen clock behind, so `shrug run` measures time from outside.

In a replay (SHRUG_REPLAY names a file with an order and what to drop) it sets the order after everybody
else, drops tests after collection, so that every module is imported either way, and puts the tree that is
being tested first on the import path.
"""

from __future__ import annotations

import json
import os
import platform
import sys
from collections.abc import Generator
from importlib import metadata
from pathlib import Path

import pytest

from .names import arrange
from .surroundings import conditions

RESULTS_ENV = "SHRUG_RESULTS"
REPLAY_ENV = "SHRUG_REPLAY"
ADDOPTS_WAS_ENV = "SHRUG_ADDOPTS_WAS"  # PYTEST_ADDOPTS as the user had it, before `shrug run --shuffle`
RANK = {"passed": 0, "skipped": 1, "failed": 2, "error": 3}
SELECT = ("keyword", "markexpr", "lf", "deselect", "ignore", "ignore_glob", "maxfail", "stepwise")


class Recorder:
    def __init__(self, path: str) -> None:
        self.path = path
        self.order: dict[str, list[str]] = {}
        self.outcome: dict[tuple[str, str], str] = {}
        self.message: dict[str, str] = {}
        self.retried: set[tuple[str, str]] = set()
        self.exit_code: int | None = None
        self.conditions = conditions()

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        node = getattr(report, "node", None)  # set by pytest-xdist: the worker that ran the test
        worker = node.gateway.id if node is not None else "main"
        key = (worker, report.nodeid)
        if key in self.retried:
            return  # the first attempt counts
        outcome: str = report.outcome
        if outcome in ("rerun", "retried"):  # pytest-rerunfailures, pytest-retry: failed, will run again
            self.retried.add(key)
            outcome = "failed"
        if outcome == "failed" and report.when != "call":
            outcome = "error"
        if outcome not in RANK or (outcome == "passed" and report.when != "call"):
            return  # a passed setup says nothing yet: the test may be interrupted before it ends
        if outcome in ("failed", "error"):
            self.message.setdefault(report.nodeid, crash(report))
        if key not in self.outcome:
            self.order.setdefault(worker, []).append(report.nodeid)
            self.outcome[key] = outcome
        elif RANK[outcome] > RANK[self.outcome[key]]:
            self.outcome[key] = outcome

    def pytest_sessionfinish(self, exitstatus: int) -> None:
        self.exit_code = int(exitstatus)

    def pytest_unconfigure(self, config: pytest.Config) -> None:
        os.environ[RESULTS_ENV] = self.path
        if self.exit_code is None:
            return  # no test session, for example `pytest --help`
        try:
            replay = config.pluginmanager.get_plugin("shrug-replay")
            line = {
                "exit_code": self.exit_code,
                "order_seed": shuffle_seed(config),
                "versions": versions(),
                "conditions": self.conditions,
                "workers": {w: [[t, self.outcome[w, t]] for t in tests] for w, tests in self.order.items()},
                "whole": is_whole(config),
                "messages": self.message,
                **(replay.report(config) if replay else {}),
            }
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(line) + "\n")
        except Exception as e:  # a lost card must never break a test run
            print(f"shrug: this run was not recorded: {type(e).__name__}", file=sys.stderr)


class HandBack:
    """Takes our shuffle options out of the environment again, so that a pytest a test starts is not shuffled.

    Not at configure time: pytest-xdist starts its workers after that, and they have to be shuffled too.
    """

    @pytest.hookimpl(tryfirst=True)
    def pytest_runtestloop(self) -> None:
        was = os.environ.pop(ADDOPTS_WAS_ENV, None)
        if was:
            os.environ["PYTEST_ADDOPTS"] = was
        elif was is not None:
            os.environ.pop("PYTEST_ADDOPTS", None)


class Replay:
    """Sets order and drops tests. `roots` are the import roots of the tree under test."""

    def __init__(self, path: str) -> None:
        plan = json.loads(Path(path).read_text("utf-8"))
        self.order: list[str] = plan["order"]
        self.drop: list[str] = plan["drop"]
        self.rest: bool = plan.get("rest", False)  # also run what the recorded list does not name, at the end
        self.missing: list[str] = []
        self.tree = Path.cwd().resolve()
        self.roots = [r for r in (self.tree / "src", self.tree) if r.is_dir()]
        first = [str(r) for r in self.roots]
        sys.path[:0] = first
        os.environ["PYTHONPATH"] = os.pathsep.join([*first, os.environ.get("PYTHONPATH", "")]).strip(
            os.pathsep
        )

    @pytest.hookimpl(hookwrapper=True, tryfirst=True)
    def pytest_collection_modifyitems(self, items: list[pytest.Item]) -> Generator[None, None, None]:
        yield  # shufflers and other order plugins have had their turn
        by_id = {i.nodeid: i for i in items}
        chosen, self.missing = arrange(list(by_id), self.order, self.drop, self.rest)
        items[:] = [by_id[t] for t in chosen]

    def report(self, config: pytest.Config) -> dict[str, object]:
        """What a replay tells the caller, beyond the outcomes."""
        return {
            "missing": self.missing,
            "outside": self.outside(),
            "loaded": self.loaded(),
            "testpaths": list(config.getini("testpaths")),
        }

    def loaded(self) -> list[str]:
        """The files of this tree that were imported, relative to its root."""
        found = set()
        for module in list(sys.modules.values()):
            file = getattr(module, "__file__", None)
            if isinstance(file, str):
                path = Path(os.path.abspath(file)).resolve()
                if path.is_relative_to(self.tree):
                    found.add(path.relative_to(self.tree).as_posix())
        return sorted(found)

    def outside(self) -> list[str]:
        """The project's own modules that were loaded from somewhere else, for example an installed copy."""
        own = {
            p.stem if p.suffix == ".py" else p.name
            for root in self.roots
            for p in root.iterdir()
            if p.suffix == ".py" or (p / "__init__.py").is_file()
        }
        found = []
        for name, module in list(sys.modules.items()):
            file = getattr(module, "__file__", None)
            if name.split(".")[0] not in own or not isinstance(file, str):
                continue
            if not Path(os.path.abspath(file)).resolve().is_relative_to(self.tree):
                found.append(name)
        return sorted(found)


def crash(report: pytest.TestReport) -> str:
    """The error as pytest sums it up: type and message, without the source lines around it."""
    short = getattr(getattr(report.longrepr, "reprcrash", None), "message", None)
    lines = str(short if short is not None else report.longrepr or "").strip().splitlines()
    return "\n".join(lines[:20])[:2000]


def is_whole(config: pytest.Config) -> bool:
    """Did this command run the whole suite? If in doubt: no."""
    source = getattr(getattr(config, "args_source", None), "name", "ARGS")
    return source != "ARGS" and not any(config.getoption(o, default=None) for o in SELECT)


def versions() -> dict[str, str]:
    """Python and the packages of the environment the tests ran in. A damaged package is left out."""
    found: dict[str, str] = {}
    for d in metadata.distributions():
        try:
            meta = d.metadata
            if "Name" in meta and "Version" in meta:
                found.setdefault(meta["Name"].lower(), meta["Version"])  # the first on the path is imported
        except Exception:
            continue
    return {"python": platform.python_version(), **dict(sorted(found.items()))}


def shuffle_seed(config: pytest.Config) -> str | None:
    """The seed of pytest-random-order or pytest-randomly, if one of them is shuffling this run."""
    seed = config.getoption("random_order_seed", default=None)
    bucket = config.getoption("random_order_bucket", default=None)
    asked = config.getoption("random_order_enabled", default=False)
    if seed is not None and (asked or type(seed) is str or type(bucket) is str):
        return str(seed)  # its defaults are of a subclass of str, so a plain str was typed by the user
    seed = config.getoption("randomly_seed", default=None)
    if seed is not None and config.getoption("randomly_reorganize", default=True):
        return str(seed)
    return None


def pytest_configure(config: pytest.Config) -> None:
    path = os.environ.pop(RESULTS_ENV, None)
    plan = os.environ.pop(REPLAY_ENV, None)
    if ADDOPTS_WAS_ENV in os.environ:
        config.pluginmanager.register(HandBack(), "shrug-handback")
    if plan:
        config.pluginmanager.register(Replay(plan), "shrug-replay")
    if path and not hasattr(config, "workerinput"):  # with pytest-xdist only the controller writes
        config.pluginmanager.register(Recorder(path), "shrug-recorder")
