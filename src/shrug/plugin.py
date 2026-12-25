"""The pytest side: writes down order, outcome and versions. It does not touch the tests or their order.

Active only when `shrug run` asks for it (SHRUG_RESULTS names the file; each pytest run adds one line to it).
It takes no time stamps: a test may leave a frozen clock behind, so `shrug run` measures time from outside.
"""

from __future__ import annotations

import json
import os
import platform
from importlib import metadata

import pytest

RESULTS_ENV = "SHRUG_RESULTS"
RANK = {"passed": 0, "skipped": 1, "failed": 2, "error": 3}


class Recorder:
    def __init__(self, path: str) -> None:
        self.path = path
        self.order: dict[str, list[str]] = {}
        self.outcome: dict[tuple[str, str], str] = {}
        self.retried: set[tuple[str, str]] = set()

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        node = getattr(report, "node", None)  # set by pytest-xdist: the worker that ran the test
        worker = node.gateway.id if node is not None else "main"
        key = (worker, report.nodeid)
        if key in self.retried:
            return  # the first attempt counts
        outcome: str = report.outcome
        if outcome == "rerun":  # pytest-rerunfailures: this attempt failed and the test will run again
            self.retried.add(key)
            outcome = "failed"
        if outcome == "failed" and report.when != "call":
            outcome = "error"
        if outcome not in RANK:
            return
        if key not in self.outcome:
            self.order.setdefault(worker, []).append(report.nodeid)
            self.outcome[key] = outcome
        elif RANK[outcome] > RANK[self.outcome[key]]:
            self.outcome[key] = outcome

    def pytest_unconfigure(self, config: pytest.Config) -> None:
        line = {
            "order_seed": shuffle_seed(config),
            "versions": versions(),
            "workers": {w: [[t, self.outcome[w, t]] for t in tests] for w, tests in self.order.items()},
        }
        try:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(line) + "\n")
        except OSError:
            pass  # a lost card must never break a test run


def versions() -> dict[str, str]:
    """Python and the packages of the environment the tests ran in."""
    found = {d.metadata["Name"].lower(): d.version for d in metadata.distributions() if d.metadata["Name"]}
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
    path = os.environ.get(RESULTS_ENV)
    if path and not hasattr(config, "workerinput"):  # with pytest-xdist only the controller writes
        config.pluginmanager.register(Recorder(path), "shrug-recorder")
