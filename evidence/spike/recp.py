"""Spike recorder: pytest plugin, one JSON line per run (order, outcome, first error line)."""
import json, os, time
R = []; T0 = time.perf_counter()
def pytest_runtest_logreport(report):
    if report.when == "setup" or report.outcome != "passed":
        msg = ""
        if report.failed:
            c = getattr(report.longrepr, "reprcrash", None)
            msg = (c.message if c else str(report.longrepr)).split("\n")[0][:300]
        if R and R[-1][0] == report.nodeid:
            if report.outcome != "passed": R[-1][1:] = [report.outcome, msg]
        else: R.append([report.nodeid, report.outcome, msg])
def pytest_unconfigure(config):
    out = os.environ.get("REC_OUT")
    if out:
        with open(out, "a") as f:
            f.write(json.dumps({"label": os.environ.get("REC_LABEL", ""), "s": round(time.perf_counter() - T0, 3), "r": R}) + "\n")
