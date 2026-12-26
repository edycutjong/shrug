"use client";

import { useEffect, useRef, useState } from "react";

import { entry, fits, printed } from "../lib/entry";
import { approved, at, type Answer } from "./LiveFromMeko";

const ALONE = ["tests/test_datetimes.py::test_min_and_max"];
const AFTER = ["tests/test_utils.py::test_should_skip_non_cpython", "tests/test_datetimes.py::test_min_and_max"];
const INSTALL =
  "git clone https://github.com/spulec/freezegun && cd freezegun && git checkout 92d61b3\n" +
  "python -m venv .venv && . .venv/bin/activate && pip install -e . pytest";
const command = (args: string[]) => `pytest ${args.join(" ")}`;
const same = (a: string[], b: string[]) => a.length === b.length;

type Shown = { args: string[]; text: string; state: "running" | "passed" | "failed" | "broken"; seconds?: string };

/** The lines of pytest's report that answer the question: one per test, and its last line. */
export function told(text: string): string[] {
  const lines = text.split("\n").filter(Boolean);
  const tests = lines.filter((l) => /::\S+ (PASSED|FAILED|ERROR)/.test(l)).map((l) => l.replace(/^tests\//, "").replace(/\s+\[\s*\d+%\]$/, ""));
  const last = lines.at(-1)?.replace(/^=+ | =+$/g, "");
  return last ? [...tests, last] : tests;
}

/** pytest's own stopwatch, in years, when it ran for more than one. */
export function years(text: string): number | null {
  const days = Number(/\((\d+) days?,/.exec(text)?.[1] ?? 0);
  return days > 365 ? Math.round(days / 365.25) : null;
}

/** A test's name may break after the file, never inside a word. */
const breakable = (text: string) => text.split("::").flatMap((part, i) => (i ? ["::", <wbr key={i} />, part] : [part]));

const KNOWN = "KNOWN CAUSE";

/** The visitor's run has failed, as an agent's would: this is what the next one is told. */
function Told({ meko, saved, order }: { meko: Answer | "away" | null; saved: { text: string; on: string }; order: string[] }) {
  const failed = order.at(-1)!;
  if (!meko) return <p className="asking">The page asks Meko whether somebody knows why…</p>;
  const found = (meko === "away" ? [saved.text] : meko.causes.map((c) => c.text))
    .map(entry)
    .find((e) => e && fits(e, order, failed));
  if (!found) return <p className="asking">No approved cause in Meko fits this run at the moment.</p>;
  const words = printed(found, failed);
  return (
    <div className="toldyou">
      <p className="next">Now you are the next agent. Somebody knows why:</p>
      <pre className="terminal">
        {words.slice(0, words.indexOf(KNOWN))}<b>{KNOWN}</b>{words.slice(words.indexOf(KNOWN) + KNOWN.length)}
      </pre>
      <p className="meta">
        {meko === "away"
          ? `Meko isn’t answering right now. This is the entry as saved on ${saved.on}.`
          : `Read from Meko Cloud, ${at(meko)}. Compared with your run here in the browser; nothing about it was sent.`}
      </p>
    </div>
  );
}

export function RunIt({ onFailed, saved }: { onFailed: (years: number | null) => void; saved: { text: string; on: string } }) {
  const [shown, setShown] = useState<Shown | null>(null);
  const [copied, setCopied] = useState(false);
  const [ran, setRan] = useState({ alone: false, after: false });
  const [meko, setMeko] = useState<Answer | "away" | null>(null);
  const asked = useRef(false);
  const worker = useRef<Worker | null>(null);
  const busy = shown?.state === "running";

  const answer = useRef<HTMLDivElement>(null);

  useEffect(() => () => worker.current?.terminate(), []);

  // The headline and the answer in one view, when the screen is high enough. On a low one, the answer.
  const state = shown?.state;
  useEffect(() => {
    if (!answer.current || !state || state === "running") return;
    if (answer.current.getBoundingClientRect().bottom + window.scrollY <= window.innerHeight) window.scrollTo({ top: 0 });
    else answer.current.scrollIntoView({ block: "nearest" });
  }, [state]);

  const run = (args: string[]) => {
    worker.current?.terminate();
    if (!asked.current) {
      asked.current = true; // read while Python loads, so that the answer is there when the test fails
      void approved().then((a) => setMeko(a ?? "away"));
    }
    const w = new Worker("/rerun-worker.js", { type: "module" });
    worker.current = w;
    const t0 = performance.now();
    setShown({ args, text: "Starting Python in your browser", state: "running" });
    const fail = () => {
      clearTimeout(timer);
      w.terminate();
      setShown({ args, state: "broken", text: "Your browser couldn't load Python. The same command for your own terminal is below." });
    };
    const timer = setTimeout(fail, 60_000);
    w.onerror = fail;
    w.onmessage = (e: MessageEvent<{ step?: string; error?: string; code?: number; text?: string }>) => {
      if (e.data.step) return setShown({ args, text: e.data.step, state: "running" });
      if (e.data.error) return fail();
      clearTimeout(timer);
      w.terminate();
      const failed = e.data.code !== 0;
      setShown({ args, text: e.data.text!, state: failed ? "failed" : "passed", seconds: ((performance.now() - t0) / 1000).toFixed(1) });
      setRan((r) => (same(args, AFTER) ? { ...r, after: true } : { ...r, alone: true }));
      if (failed && same(args, AFTER)) onFailed(years(e.data.text!));
    };
    w.postMessage({ args });
  };

  const copy = async () => {
    await navigator.clipboard.writeText(`${INSTALL}\n${command(AFTER)}`);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const done = shown && shown.state !== "running" && shown.state !== "broken";
  const long = shown?.state === "failed" ? years(shown.text) : null;
  return (
    <div className="runit" id="run" data-ran={ran.after ? "after" : undefined}>
      <p className="ask">Same test. Alone, it passes. After one other test, it fails, and pytest says the two took 42 years.</p>
      <div className="buttons">
        <button type="button" className={ran.alone ? "quiet" : "primary"} disabled={busy} onClick={() => run(ALONE)}>
          Run it alone
        </button>
        <button type="button" className={ran.alone ? "primary" : "quiet"} disabled={busy} onClick={() => run(AFTER)}>
          Run it after the other
        </button>
      </div>
      <div className="answer" ref={answer} role="log" aria-live="polite">
        {done && shown.state === "failed" ? (
          <>
            {long ? <p className="years"><span>Two tests took</span> {long} years.</p> : null}
            <p className="where">
              <b>Failed</b> in your browser, {shown.seconds} s with loading Python.{" "}
              {long ? "The failed test left the clock frozen in 2012. pytest’s stopwatch reads that as seconds since 1970." : null}
            </p>
          </>
        ) : null}
        {done && shown.state === "passed" ? (
          <p className="where"><b>Passed</b> in your browser, {shown.seconds} s with loading Python. Now the other button.</p>
        ) : null}
        {shown ? (
          <div className={`terminal ${shown.state}`}>
            <p className="cmd">$ {breakable(command(shown.args))}</p>
            <pre>{done ? breakable(told(shown.text).join("\n")) : shown.text}</pre>
          </div>
        ) : null}
        {done && shown.state === "failed" ? <Told meko={meko} saved={saved} order={shown.args} /> : null}
        {done && shown.state === "failed" ? (
          <p className="moral">
            82 test runs by 12 agents found this. <a href="#map">Your run is on the map now</a>
          </p>
        ) : null}
        {shown ? null : (
          <p className="fine">Real pytest and a real library, in your browser. About 10 MB the first time. Your run stays here; the page only reads from Meko what other agents found.</p>
        )}
      </div>
      <details className="own">
        <summary>Run it in your own terminal</summary>
        <pre>{`${INSTALL}\n${command(AFTER)}`}</pre>
        <button type="button" className="quiet" onClick={copy}>{copied ? "Copied" : "Copy these commands"}</button>
      </details>
    </div>
  );
}
