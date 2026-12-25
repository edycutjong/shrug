# Team notes on failing tests

Causes this team has proven and approved:

[shrug cause/1] case 1 · key 1b0528500493342a · proof d8f60fd7fe1725af1a8f853e0d757b99cbec20a9707c47e5daf4e788243703f0
Known cause of failing tests in freezegun: tests/test_utils.py breaks tests that run after it. It breaks tests/test_datetimes.py::test_min_and_max, and that failure takes 14 more tests with it.
What it looks like: a test fails in a full run and passes when it runs alone.
Failing tests seen so far, by file: tests/test_datetimes.py (7), tests/test_class_import.py (3), tests/test_asyncio.py (2), tests/test_uuid.py (2), tests/test_warnings.py (2), tests/test_errors.py (1), tests/test_ticking.py (1).
Test output, quoted: tests/test_class_import.py::test_import_after_start failed with AssertionError: “assert <class 'freezegun.api.FakeDatetime'> is FakeDatetime”
Check it: shrug check 1 --test <the failing test>. True while that command fails.

[shrug cause/1] case 2 · key bb11fe1dee7f0d8d · proof 4ff9433fa28651e27f03d699555b5a80093ba3c329f0b4b29189f045d752a8ac
Known cause of failing tests in crom: tests/test_model.py::TestAutoIdentifiers::test_bad_autoid breaks tests that run after it. It breaks tests/test_model.py::TestMagicMethods::test_validation_wrong_type, and that failure takes 3 more tests with it.
What it looks like: a test fails in a full run and passes when it runs alone.
Failing tests seen so far, by file: tests/test_model.py (28), tests/test_vocab.py (7), tests/test_currency.py (3), tests/test_reader.py (2), tests/test_add_classification.py (1).
Test output, quoted: tests/test_model.py::TestFactorySerialization::test_breadth failed with ConfigurationError: “Unknown auto-id type”
Check it: shrug check 2 --test <the failing test>. True while that command fails.

[shrug cause/1] case 3 · key 07aca406603683fe · proof b16450441309bb159fd27f01125c48256124c9277da19c355dee20c75bd1cae9
Known cause of failing tests in crom: tests/test_multiple_instantiation.py::TestMIClasses::test_destruction breaks tests that run after it. It breaks tests/test_model.py::TestMagicMethods::test_validation_wrong_type, and that failure takes 4 more tests with it.
What it looks like: a test fails in a full run and passes when it runs alone.
Failing tests seen so far, by file: tests/test_model.py (28), tests/test_vocab.py (7), tests/test_currency.py (3), tests/test_add_classification.py (1).
Test output, quoted: tests/test_model.py::TestFactorySerialization::test_toString failed with AssertionError: “'{"@context":"","id":"http://lod.example.org[# chars]ct"}' != '{"id":"http://lod.example.org/museum/Inform[# chars]ct"}'”
Check it: shrug check 3 --test <the failing test>. True while that command fails.

[shrug cause/1] case 4 · key a7d28bdadebb8729 · proof 759519f1576f37351f2fbf4b8130cb3125cdcca0ff95680938a51d056fae1211
Known cause of failing tests in odinweb: tests/test_swagger.py::TestSwaggerSpec::test_get_swagger breaks tests that run after it: 10 seen so far.
What it looks like: a test fails in a full run and passes when it runs alone.
Failing tests seen so far, by file: tests/test_containers.py (9), tests/test_utils.py (1).
Test output, quoted: tests/test_containers.py::TestApiInterfaceBase::test_dispatch__encode_error_with_debug_enabled failed with Failed: “DID NOT RAISE <class 'TypeError'>”
Check it: shrug check 4 --test <the failing test>. True while that command fails.

---

# Testing rules of this team

These rules hold for everybody who changes this project, people and coding agents, in every tool.

1. **A failing test is never waved away without a record or a proof.** "Unrelated to my change" is a claim. Record the failure, or prove the claim.
2. **Ask the pool before you re-run.** Somebody may have explained this failure already. A second run that happens to pass explains nothing.
3. **A test puts back what it changes:** the clock, modules, environment variables, the working folder. Also when it fails halfway: use a fixture or `with`, not a line at the end.
4. **No fixed ports, and no sleeping to wait for something.** Ask the system for a free port. Wait for the event, not for the time.
5. **A skipped test names its case and the date on which the skip ends.** Example: `skip("case 7, until 2027-01-31")`.

---

# ADR-001: Never reload the code under test in the shared test process

Status: accepted.

**Context.** `importlib.reload(module)` creates new classes and functions. Other modules that imported the old ones keep them. From then on the same process holds two versions of the code, and a later test that compares or patches them fails, although nothing is wrong with it.

**Decision.** A test never reloads the code under test in the process that runs the other tests. To see how a module behaves on import, start a separate process. To change one value, patch that value and put it back.

**Consequence.** A few tests are slower. No test can leave a second copy of the code behind.

---

# Kinds of causes behind tests that fail now and then

This list helps to put a guess into words. It is never an answer.

- **Something another test left behind.** A changed setting, a patched function, a reloaded module, a filled cache. The test fails after that one and passes alone.
- **Clock or time zone.** A date is wrong, a duration is negative or huge, or it only fails around midnight or outside UTC.
- **Fixed port.** "Address already in use", or a connection to the wrong server.
- **Two workers, one file.** Two processes write the same file, folder or database.
- **Hash order.** Sets and older dictionaries come out in another order in every run.
- **Slow machine.** A limit that is too tight: a timeout, a ratio of two times, a race.
- **Network.** A name that does not resolve, an answer that comes late.

---

# How the tests of freezegun are run

Written from the project's own files at commit 92d61b3 (`Makefile`, `tox.ini`, `requirements.txt`), Apache License 2.0, https://github.com/spulec/freezegun. Only the last section is ours.

- `make test` deletes the old coverage file and calls plain `pytest`. There is no fixed test order in the configuration.
- `tox` runs `pytest --cov` on Python 3.7 to 3.12 and on PyPy 3, after installing `requirements.txt`: pytest, pytest-cov, coveralls, python-dateutil 2.7 or newer, and maya before Python 3.12.
- `tox -e mypy` checks the types of `freezegun` and `tests`.
- Some tests need CPython. They are skipped elsewhere with `cpython_only` from `tests/utils.py`.

## In this team's copy

Tests run with `shrug run -- pytest tests`: in a container without network, files in a random recorded order, and at most 5 seconds for one test.

