# Testing rules of this team

These rules hold for everybody who changes this project, people and coding agents, in every tool.

1. **A failing test is never waved away without a record or a proof.** "Unrelated to my change" is a claim. Record the failure, or prove the claim.
2. **Ask the pool before you re-run.** Somebody may have explained this failure already. A second run that happens to pass explains nothing.
3. **A test puts back what it changes:** the clock, modules, environment variables, the working folder. Also when it fails halfway: use a fixture or `with`, not a line at the end.
4. **No fixed ports, and no sleeping to wait for something.** Ask the system for a free port. Wait for the event, not for the time.
5. **A skipped test names its case and the date on which the skip ends.** Example: `skip("case 7, until 2027-01-31")`.
