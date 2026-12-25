import http from "http"; import fs from "fs"; import path from "path"; import { pathToFileURL } from "url";
const root = process.cwd(); const { chromium, firefox, webkit } = await import(pathToFileURL(root + "/node_modules/playwright/index.mjs"));
const mime = { ".mjs": "text/javascript", ".js": "text/javascript", ".wasm": "application/wasm", ".html": "text/html", ".json": "application/json" };
const srv = http.createServer((q, r) => { const u = q.url.split("?")[0]; const f = u === "/" ? null : u.startsWith("/pyodide/") ? root + "/node_modules" + u : u === "/worker.js" ? process.argv[2] + "/worker.js" : root + u;
  if (!f) { r.writeHead(200, { "content-type": "text/html" }); return r.end("<!doctype html><title>x</title>"); }
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, { "content-type": mime[path.extname(f)] || "application/octet-stream" }); fs.createReadStream(f).pipe(r); }).listen(0, "127.0.0.1");
await new Promise((x) => srv.on("listening", x)); const url = `http://127.0.0.1:${srv.address().port}/`;
const M = "tests/test_datetimes.py::test_min_and_max", U = "tests/test_utils.py", F = "tests/test_uuid.py::test_uuid1_future";
const cases = [["alone", [M]], ["after test_utils.py", [U, M]], ["chain, uuid1_future", [U, M, F]], ["chain without the file", [U, M, F, "--deselect", U]]];
for (const [n, b] of [["chromium", chromium], ["firefox", firefox], ["webkit", webkit]]) {
  const br = await b.launch(); const pg = await br.newPage(); await pg.goto(url); console.log(n, br.version());
  for (const [name, args] of cases) for (let i = 0; i < (name.startsWith("chain") ? 1 : 4); i++) {
    const r = await pg.evaluate((a) => new Promise((ok, no) => { const w = new Worker("/worker.js", { type: "module" }); const t = performance.now();
      w.onmessage = (e) => { w.terminate(); ok({ ...e.data, total_ms: Math.round(performance.now() - t) }); }; w.onerror = (e) => no(new Error(e.message)); w.postMessage(a); }), args).catch((e) => ({ out: "ERROR " + e.message }));
    console.log(" ", n, "|", name, "=>", r.out, "|", r.load_ms, "+", r.run_ms, "ms");
  }
  await br.close();
}
srv.close();
