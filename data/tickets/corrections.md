# Three corrections a maintainer makes in review

Written on 25 December 2026, before the first session of ticket 1 or 2. They are house habits that the code of `freezegun` does not show. Ticket 2 first runs three times without Meko. We count, for each correction, how often an agent followed it by accident. The scene uses the first one in this list that nobody followed.

1. "Helpers that ask about the clock never raise and never fall back to real time: they return `None` when time isn't frozen. And their line in the CHANGELOG starts with `Helper:`."
2. "A new public helper is written in `freezegun/api.py` and listed in `freezegun.__all__`. And its tests go into a file of their own, `tests/test_helper_<name>.py`."
3. "The docstring of a new helper starts with the version that brings it, as in `New in 1.6.`. And its section in the README has the title `Helpers`."

`scripts/ticket_check.py` decides from the changed files whether one was followed. Both halves must be true.
