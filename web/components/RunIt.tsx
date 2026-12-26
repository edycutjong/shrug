"use client";

import { Fragment, useEffect, useRef, useState } from "react";

import { entry, fits, printed } from "../lib/entry";
import { approved, at, type Answer } from "./LiveFromMeko";

const ALONE = ["tests/test_datetimes.py::test_min_and_max"];
const AFTER = ["tests/test_utils.py::test_should_skip_non_cpython", "tests/test_datetimes.py::test_min_and_max"];
const INSTALL =
  "git clone https://github.com/spulec/freezegun && cd freezegun && git checkout 92d61b3\n" +
  "python -m venv .venv && . .venv/bin/activate && pip install -e . pytest";
const command = (args: string[]) => `pytest ${args.join(" ")}`;

type Run = { args: string[]; text: string; failed: boolean };

/** One command in a Python of its own: a test that leaves the clock frozen must not reach the next run. */
function once(args: string[], step: (words: string) => void, keep: (w: Worker) => void): Promise<Run> {
  return new Promise((done, broken) => {
    const w = new Worker("/rerun-worker.js", { type: "module" });
    keep(w);
    const end = (then: () => void) => {
      clearTimeout(timer);
      w.terminate();
      then();
    };
    const timer = setTimeout(() => end(() => broken(new Error("too slow"))), 60_000);
    w.onerror = () => end(() => broken(new Error("no worker")));
    w.onmessage = (e: MessageEvent<{ step?: string; error?: string; code?: number; text?: string }>) => {
      if (e.data.step) return step(e.data.step);
      if (e.data.error) return end(() => broken(new Error(e.data.error)));
      end(() => done({ args, text: e.data.text!, failed: e.data.code !== 0 }));
    };
    w.postMessage({ args });
  });
}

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
      <p className="plain">The first test loads the library a second time. The second test then fails before it can stop the frozen clock.</p>
      <pre className="terminal">
        {words.slice(0, words.indexOf(KNOWN))}<b>{KNOWN}</b>{words.slice(words.indexOf(KNOWN) + KNOWN.length)}
      </pre>
      <p className="meta">
        {meko === "away"
          ? `Meko isn’t answering right now. This is the entry as saved on ${saved.on}.`
          : `Read from Meko Cloud, ${at(meko)}. Nothing about your run was sent.`}
      </p>
    </div>
  );
}

export function RunIt({ onFailed, saved }: { onFailed: (years: number | null) => void; saved: { text: string; on: string } }) {
  const [runs, setRuns] = useState<Run[]>([]);
  const [now, setNow] = useState<{ args: string[]; step: string } | null>(null);
  const [seconds, setSeconds] = useState("");
  const [broken, setBroken] = useState(false);
  const [copied, setCopied] = useState<"result" | "commands" | null>(null);
  const [meko, setMeko] = useState<Answer | "away" | null>(null);
  const asked = useRef(false);
  const worker = useRef<Worker | null>(null);
  const answer = useRef<HTMLDivElement>(null);

  useEffect(() => () => worker.current?.terminate(), []);

  const [alone, after] = runs;
  const over = after !== undefined;

  // The headline and the answer in one view, when the screen is high enough. On a low one, the answer.
  useEffect(() => {
    if (!answer.current || !(over || broken)) return;
    if (answer.current.getBoundingClientRect().bottom + window.scrollY <= window.innerHeight) window.scrollTo({ top: 0 });
    else answer.current.scrollIntoView({ block: "nearest" });
  }, [over, broken]);

  // While it runs, the command that is running stays in view.
  const running = now?.args;
  useEffect(() => {
    if (running) answer.current?.scrollIntoView({ block: "nearest" });
  }, [running]);

  // Two runs, one after the other: the test alone, then the same test after one other.
  const run = async () => {
    if (!asked.current) {
      asked.current = true; // read while Python loads, so that the answer is there when the test fails
      void approved().then((a) => setMeko(a ?? "away"));
    }
    setRuns([]);
    setBroken(false);
    const t0 = performance.now();
    const go = (args: string[]) => {
      const fresh = "A fresh Python for the second run";
      setNow({ args, step: args === AFTER ? fresh : "Starting Python in your browser" });
      return once(
        args,
        (step) => setNow({ args, step: args === AFTER ? step.replace("Fetching Python", fresh) : step }),
        (w) => void (worker.current = w),
      );
    };
    try {
      const first = await go(ALONE);
      setRuns([first]);
      const second = await go(AFTER);
      setSeconds(((performance.now() - t0) / 1000).toFixed(1));
      setRuns([first, second]);
      if (second.failed) onFailed(years(second.text));
    } catch {
      setBroken(true);
    }
    setNow(null);
  };

  const long = after?.failed ? years(after.text) : null;
  const copy = async (what: "result" | "commands") => {
    const result = `Two tests took ${long} years.\n\n$ ${command(AFTER)}\n${told(after?.text ?? "").at(-1)}\n\nAlone, the failing test passes. After one other test it fails and leaves the clock frozen in 2012. Shrug remembers why, for the next coding agent: https://shrug.edycu.dev`;
    await navigator.clipboard.writeText(what === "result" ? result : `${INSTALL}\n${command(AFTER)}`);
    setCopied(what);
    setTimeout(() => setCopied(null), 2000);
  };

  return (
    <div className="runit" id="run" data-ran={over ? "after" : undefined}>
      <p className="ask">The same test passes alone and fails after one other test. See it happen, right here:</p>
      <div className="buttons">
        <button type="button" className={over ? "quiet" : "primary"} disabled={now !== null} onClick={() => void run()}>
          {over ? "Run both again" : "Make two tests take 42 years"}
        </button>
      </div>
      <div className="answer" ref={answer} role="log" aria-live="polite">
        {over ? (
          <>
            {long ? (
              <div className="joke">
                <p className="years"><span>Two tests took</span> {long} years.</p>
                <button type="button" className="quiet" onClick={() => void copy("result")}>{copied === "result" ? "Copied" : "Copy this result"}</button>
              </div>
            ) : null}
            <p className="where">
              Alone, the test <b>{alone!.failed ? "failed" : "passed"}</b>. After one other test it <b>{after.failed ? "failed" : "passed"}</b>
              {long ? <> and left the clock frozen in 2012, which pytest&rsquo;s stopwatch reads as seconds since 1970</> : null}. Both ran in your
              browser, in {seconds} s with loading Python.
            </p>
          </>
        ) : null}
        {broken ? <p className="where">Your browser couldn&rsquo;t load Python. The same commands for your own terminal are below.</p> : null}
        {runs.length || now ? (
          <div className={now ? "terminal running" : "terminal"}>
            {runs.map((r) => (
              <Fragment key={r.args.length}>
                <p className="cmd">$ {breakable(command(r.args))}</p>
                <pre>{breakable(told(r.text).slice(r.args.length > 1 ? 0 : -1).join("\n"))}</pre>
              </Fragment>
            ))}
            {now ? <><p className="cmd">$ {breakable(command(now.args))}</p><pre className="step-now">{now.step}</pre></> : null}
          </div>
        ) : null}
        {after?.failed ? <Told meko={meko} saved={saved} order={after.args} /> : null}
        {after?.failed ? (
          <p className="moral">
            82 test runs by 12 agents pointed at that first test&rsquo;s file. 20 runs with it and 20 without proved it. <a href="#map">Your run is on the map now</a>
          </p>
        ) : null}
        {runs.length || now || broken ? null : (
          <p className="fine">Real pytest and a real library, in your browser. About 10 MB and ten seconds the first time. Your run stays here; the page only reads from Meko what other agents found.</p>
        )}
      </div>
      <details className="own">
        <summary>Run it in your own terminal</summary>
        <pre>{`${INSTALL}\n${command(AFTER)}`}</pre>
        <button type="button" className="quiet" onClick={() => void copy("commands")}>{copied === "commands" ? "Copied" : "Copy these commands"}</button>
      </details>
    </div>
  );
}
