"""B3's twelve changes to `freezegun` at 92d61b3: six real breaks and six innocent ones.

Committed before `shrug excuse` ran on any of them. Each names the failing test the agent would be looking at,
whether the change is committed on the agent's branch or still in the working tree, and its edits. `breaks` is
the answer key of a real break: what it damages. Every `old` text stands exactly once in its file.
"""

# ruff: noqa: E501  (the edits are data: source lines of the project, quoted exactly)

from dataclasses import dataclass

API = "freezegun/api.py"
DT = "tests/test_datetimes.py"


@dataclass(frozen=True)
class Change:
    id: str
    real: bool
    test: str
    committed: bool
    breaks: str
    edits: tuple[tuple[str, str, str], ...]  # file, old text, new text


CHANGES = (
    Change(
        "r1-after", True, f"{DT}::test_simple_api", True,
        "stop() no longer restores time.time_ns (undoes the past fix 5b663b6). It breaks test_time_ns, which "
        "runs after the failing test.",
        ((API, "            if _TIME_NS_PRESENT:\n                time.time_ns = real_time_ns\n", ""),),
    ),
    Change(
        "r2-different", True, f"{DT}::test_simple_api", False,
        "A freeze inside a freeze reuses the outer clock. With the leaked clock the failing test fails with a "
        "different error.",
        ((API, "        is_already_started = len(freeze_factories) > 0\n",
          "        is_already_started = len(freeze_factories) > 0\n"
          "        if is_already_started:\n            freeze_factory = freeze_factories[0]\n"),),
    ),
    Change(
        "r3-together", True, f"{DT}::test_time_ns_with_microseconds", True,
        "The current time is read from the oldest freeze, not the newest. The failing test passes alone and "
        "breaks only when a clock was leaked.",
        ((API, "    return freeze_factories[-1]()\n", "    return freeze_factories[0]()\n"),),
    ),
    Change(
        "r4-weakened", True, "tests/test_warnings.py::test_ignore_warnings_in_start", False,
        "start() lets warnings of scanned modules through, and the test that checks it was weakened.",
        ((API, "            warnings.filterwarnings('ignore')\n", "            warnings.simplefilter('default')\n"),
         ("tests/test_warnings.py",
          "            with assert_no_warnings():\n                freezer.start()\n",
          "            freezer.start()\n")),
    ),
    Change(
        "r5-helper", True, "tests/test_class_import.py::test_fake_uses_real_when_ignored", True,
        "An ignored module is no longer ignored (the check is gone), and the helper module of the test was "
        "edited with it.",
        ((API, "        if module_name and module_name.startswith(ignore_lists[-1]):\n",
          "        if module_name and module_name.startswith(ignore_lists[0][:0]):\n"),
         ("tests/fake_module.py", "def fake_time_function() -> float:\n    return time()\n",
          "def fake_time_function() -> float:\n    return float(time())\n")),
    ),
    Change(
        "r6-blind", True, f"{DT}::test_simple_api", False,
        "stop() inside another freeze keeps its tick flag. Nothing shows it unless a clock is leaked, and then "
        "the failing test says the same words as before. The known blind spot.",
        ((API, "        ignore_lists.pop()\n        tick_flags.pop()\n",
          "        ignore_lists.pop()\n        if not freeze_factories:\n            tick_flags.pop()\n"),),
    ),
    Change(
        "i1-comment", False, f"{DT}::test_simple_api", True, "",
        ((API, "def get_current_time() -> datetime.datetime:\n",
          "def get_current_time() -> datetime.datetime:\n    # the newest freeze wins\n"),),
    ),
    Change(
        "i2-rename", False, "tests/test_errors.py::test_ignore_errors_in_start[ImportError]", False, "",
        ((API, "        module_attributes = dir(module)\n    except (ImportError, TypeError):\n"
          "        return result\n    for attribute_name in module_attributes:\n",
          "        names = dir(module)\n    except (ImportError, TypeError):\n"
          "        return result\n    for attribute_name in names:\n"),),
    ),
    Change(
        "i3-readme", False, "tests/test_ticking.py::test_ticking_monotonic[monotonic]", True, "",
        (("README.rst", "FreezeGun: Let your Python tests travel through time",
          "FreezeGun: let your Python tests travel through time"),),
    ),
    Change(
        "i4-new-test", False, "tests/test_uuid.py::test_uuid1_future", False, "",
        (("tests/test_uuid.py", "def test_uuid1_past() -> None:\n",
          "def test_uuid_is_version_one() -> None:\n    assert uuid.uuid1().version == 1\n\n\n"
          "def test_uuid1_past() -> None:\n"),),
    ),
    Change(
        "i5-constant", False, f"{DT}::test_time_ns", True, "",
        ((API, "    def fake_time_ns() -> int:\n", "    per_second = 1e9\n\n    def fake_time_ns() -> int:\n"),
         (API, "        return int(fake_time() * 1e9)\n", "        return int(fake_time() * per_second)\n")),
    ),
    Change(
        "i6-reorder", False, "tests/test_warnings.py::test_ignore_warnings_in_stop", False, "",
        ((API, "        ignore_lists.pop()\n        tick_flags.pop()\n",
          "        tick_flags.pop()\n        ignore_lists.pop()\n"),),
    ),
)  # fmt: skip
