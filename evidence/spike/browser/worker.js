// one fresh worker per run: a leaked clock must not reach the next run
import { loadPyodide } from "/pyodide/pyodide.mjs";
self.onmessage = async (e) => {
  const t0 = performance.now();
  const py = await loadPyodide({ indexURL: "/pyodide/", packageBaseUrl: "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/", stdout: () => {}, stderr: () => {} });
  await py.loadPackage(["pytest", "python-dateutil", "six"], { messageCallback: () => {} });
  py.unpackArchive(await (await fetch("/fz.tgz")).arrayBuffer(), "gztar", { extractDir: "/home/pyodide" });
  const t1 = performance.now();
  py.globals.set("ARGS", py.toPy(e.data));
  const out = await py.runPythonAsync(`
import sys, os, io, contextlib
os.chdir('/home/pyodide/fz'); sys.path.insert(0, os.getcwd())
import pytest
b = io.StringIO()
with contextlib.redirect_stdout(b): rc = pytest.main(['-q', '-p', 'no:cacheprovider', '--no-header', '--tb=no'] + list(ARGS))
str(int(rc)) + ' | ' + b.getvalue().strip().split('\\n')[-1]
`);
  self.postMessage({ out, load_ms: Math.round(t1 - t0), run_ms: Math.round(performance.now() - t1) });
};
