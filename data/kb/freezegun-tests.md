# How the tests of freezegun are run

Written from the project's own files at commit 92d61b3 (`Makefile`, `tox.ini`, `requirements.txt`), Apache License 2.0, https://github.com/spulec/freezegun. Only the last section is ours.

- `make test` deletes the old coverage file and calls plain `pytest`. There is no fixed test order in the configuration.
- `tox` runs `pytest --cov` on Python 3.7 to 3.12 and on PyPy 3, after installing `requirements.txt`: pytest, pytest-cov, coveralls, python-dateutil 2.7 or newer, and maya before Python 3.12.
- `tox -e mypy` checks the types of `freezegun` and `tests`.
- Some tests need CPython. They are skipped elsewhere with `cpython_only` from `tests/utils.py`.

## In this team's copy

Tests run with `shrug run -- pytest tests`: in a container without network, files in a random recorded order, and at most 5 seconds for one test.
