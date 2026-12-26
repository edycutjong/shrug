// One fresh worker for every run: a test that leaves the clock frozen must not reach the next one.
const BASE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";

self.onmessage = async (event) => {
  // Only the page that made this worker can post to it; its messages carry no origin, or our own.
  if (event.origin && event.origin !== self.location.origin) return;
  const say = (step) => self.postMessage({ step });
  try {
    say("Fetching Python, 1 of 3");
    const { loadPyodide } = await import(`${BASE}pyodide.mjs`);
    const python = await loadPyodide({ indexURL: BASE, stdout: () => {}, stderr: () => {} });
    say("Fetching pytest, 2 of 3");
    await python.loadPackage(["pytest", "python-dateutil", "six"], { messageCallback: () => {} });
    say("Unpacking freezegun and running it, 3 of 3");
    const archive = await fetch("/fz.tgz");
    if (!archive.ok) throw new Error(`freezegun archive: ${archive.status}`);
    python.unpackArchive(await archive.arrayBuffer(), "gztar", { extractDir: "/home/pyodide" });
    python.globals.set("ARGS", python.toPy(event.data.args));
    const started = performance.now();
    const output = await python.runPythonAsync(`
import sys, os, io, contextlib
os.chdir('/home/pyodide/fz'); sys.path.insert(0, os.getcwd())
import pytest
buffer = io.StringIO()
with contextlib.redirect_stdout(buffer):
    code = pytest.main(['-p', 'no:cacheprovider', '--no-header', '--tb=line', '-v'] + list(ARGS))
str(int(code)) + '\\n' + buffer.getvalue()
`);
    const [code, ...lines] = output.split("\n");
    self.postMessage({ code: Number(code), text: lines.join("\n").trim(), ms: Math.round(performance.now() - started) });
  } catch (error) {
    self.postMessage({ error: String(error && error.message ? error.message : error) });
  }
};
