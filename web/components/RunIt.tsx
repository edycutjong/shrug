"use client";

import { useEffect, useRef, useState } from "react";

const ALONE = ["tests/test_datetimes.py::test_min_and_max"];
const AFTER = ["tests/test_utils.py::test_should_skip_non_cpython", "tests/test_datetimes.py::test_min_and_max"];
const INSTALL =
  "git clone https://github.com/spulec/freezegun && cd freezegun && git checkout 92d61b3\n" +
  "python -m venv .venv && . .venv/bin/activate && pip install -e . pytest";
const command = (args: string[]) => `pytest ${args.join(" ")}`;

type Shown = { args: string[]; lines: string[]; state: "running" | "passed" | "failed" | "broken"; seconds?: string };

export function RunIt() {
  const [shown, setShown] = useState<Shown[]>([]);
  const [copied, setCopied] = useState(false);
  const [ran, setRan] = useState({ alone: false, after: false });
  const worker = useRef<Worker | null>(null);
  const busy = shown.at(-1)?.state === "running";

  useEffect(() => () => worker.current?.terminate(), []);

  const run = (args: string[]) => {
    worker.current?.terminate();
    const w = new Worker("/rerun-worker.js", { type: "module" });
    worker.current = w;
    const t0 = performance.now();
    const update = (patch: (last: Shown) => Shown) => setShown((all) => [...all.slice(0, -1), patch(all[all.length - 1]!)]);
    setShown((all) => [...all.slice(-2), { args, lines: ["Starting Python in your browser"], state: "running" }]);
    const fail = () => {
      clearTimeout(timer);
      w.terminate();
      update((last) => ({
        ...last,
        state: "broken",
        lines: ["Your browser couldn't load Python. Here is the same command for your terminal."],
      }));
    };
    const timer = setTimeout(fail, 60_000);
    w.onerror = fail;
    w.onmessage = (e: MessageEvent<{ step?: string; error?: string; code?: number; text?: string }>) => {
      if (e.data.step) {
        update((last) => ({ ...last, lines: [...last.lines, e.data.step!] }));
        return;
      }
      if (e.data.error) return fail();
      clearTimeout(timer);
      w.terminate();
      update((last) => ({
        ...last,
        state: e.data.code === 0 ? "passed" : "failed",
        lines: e.data.text!.split("\n"),
        seconds: ((performance.now() - t0) / 1000).toFixed(1),
      }));
      setRan((r) => (args === AFTER ? { ...r, after: true } : { ...r, alone: true }));
    };
    w.postMessage({ args });
  };

  const copy = async () => {
    await navigator.clipboard.writeText(`${INSTALL}\n${command(AFTER)}`);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="runit">
      <div className="buttons">
        <button type="button" className={ran.alone ? "quiet" : "primary"} disabled={busy} onClick={() => run(ALONE)}>
          1 · Run one test alone
        </button>
        <button type="button" className={ran.alone ? "primary" : "quiet"} disabled={busy} onClick={() => run(AFTER)}>
          2 · Now run it after one other test
        </button>
      </div>
      <div className="terminal" role="log" aria-live="polite">
        {shown.length === 0 ? (
          <p className="idle">
            Real pytest, real freezegun tests, on your machine. The first run downloads Python for the browser
            (about 10 MB). Nothing about your run is sent anywhere.
          </p>
        ) : (
          shown.map((s, i) => (
            <div key={i} className={`block ${s.state}`}>
              <p className="cmd">$ {command(s.args)}</p>
              <pre>{s.lines.join("\n")}</pre>
              {s.seconds ? (
                <p className="where">
                  {s.state === "passed" ? "Passed" : "Failed"} · ran in your browser, {s.seconds} s including loading Python
                </p>
              ) : null}
            </div>
          ))
        )}
      </div>
      {ran.after ? (
        <div className="same">
          <p>
            <b>Same code. Same test. What changed is which test ran before it.</b> That test reloads the library, and
            the next one stops while the clock is still frozen.
          </p>
        </div>
      ) : null}
      <div className="buttons">
        <button type="button" className="quiet" onClick={copy}>{copied ? "Copied" : "Copy the command for your terminal"}</button>
        {ran.after ? <button type="button" className="quiet" disabled={busy} onClick={() => run(ALONE)}>Run it alone again</button> : null}
      </div>
      <pre className="copytext">{`${INSTALL}\n${command(AFTER)}`}</pre>
    </div>
  );
}
