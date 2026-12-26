"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import pile from "../data/pile.json";
import { sums, type PileRun } from "../lib/pile";
import { FILE, NAMED, RUNS, status, type Mode, type View } from "../lib/view";
import { CaseMap, PileTable } from "./CaseMap";
import { Copy } from "./Copy";
import { Marks } from "./Marks";
import { RunIt } from "./RunIt";

export type Told = {
  because: string;
  command: string;
  withFailed: number;
  withRuns: number;
  withoutFailed: number;
  withoutRuns: number;
  approvedOn: string;
  answer: string[];
  answerSeconds: number;
  report: string;
};

const counts = sums(pile.runs as PileRun[]);
/** Three of the sentences, by the start of the run's id; the case page has all of them. */
const QUOTED = counts.said.filter((r) => r.tool === "claude" && r.words.length < 170 && /rather than|swings/.test(r.words));
const place = (r: PileRun) => (pile.runs as PileRun[]).findIndex((x) => x.run === r.run);
const START: View = { mode: "cause", n: RUNS, pump: "proven", focus: null, next: false };
const MODES: [Mode, string][] = [["cause", "Together"], ["name", "Test by test"], ["alone", "Without Meko"]];

function Slip({ step, title, meko, children, id }: { step: number; title: string; meko: [string, string]; children: React.ReactNode; id: string }) {
  return (
    <div className="step" data-step={step} id={id}>
      <article className="slip">
        <h2><span className="no">{step}</span> {title}</h2>
        {children}
        <p className="meko"><b>Meko</b> {meko[0]} <code>{meko[1]}</code></p>
      </article>
    </div>
  );
}

export function Story({ told, children }: { told: Told; children: React.ReactNode }) {
  const root = useRef<HTMLElement>(null);
  const [step, setStep] = useState(0);
  const [pool, setPool] = useState<{ mode: Mode; n: number }>({ mode: "cause", n: RUNS });
  const [focus, setFocus] = useState<number | null>(null);
  const [you, setYou] = useState<string | null>(null);
  const playing = useRef<ReturnType<typeof setTimeout> | null>(null);

  const view = useMemo<View>(() => {
    if (step === 1) return { ...START, mode: "apart", pump: "none", focus };
    if (step === 2) return { ...START, ...pool, pump: pool.mode === "cause" && pool.n >= NAMED ? "suspect" : "none" };
    return { ...START, next: step === 5 };
  }, [step, focus, pool]);

  const stop = useCallback(() => {
    if (playing.current) clearTimeout(playing.current);
    playing.current = null;
  }, []);

  // The slip that crosses the reading line decides what the map shows.
  useEffect(() => {
    const steps = root.current?.querySelectorAll<HTMLElement>("[data-step]") ?? [];
    const seenBy = new IntersectionObserver(
      (entries) => entries.forEach((e) => e.isIntersecting && setStep(Number((e.target as HTMLElement).dataset.step))),
      { rootMargin: window.matchMedia("(max-width: 1099px)").matches ? "-70% 0px -30% 0px" : "-52% 0px -48% 0px" },
    );
    steps.forEach((s) => seenBy.observe(s));
    return () => {
      seenBy.disconnect();
      stop();
    };
  }, [stop]);

  // The runs once more in the order in which they were made. It slows down where it matters: at the run that names a suspect.
  const replay = () => {
    stop();
    const go = (n: number) => {
      setPool({ mode: "cause", n });
      if (n >= RUNS) return stop();
      const [wait, next] = n < NAMED - 1 ? [130, n + 1] : n === NAMED - 1 ? [450, NAMED] : n === NAMED ? [1300, n + 2] : [45, n + 3];
      playing.current = setTimeout(() => go(Math.min(next, RUNS)), wait);
    };
    go(1);
  };
  const set = (patch: Partial<typeof pool>) => {
    stop();
    setPool((p) => ({ ...p, ...patch }));
  };

  const says = status(pool);
  return (
    <section className={step === 0 && !you ? "story intro" : "story"} ref={root} aria-label="From a shrug to a cause, in five steps">
      <CaseMap
        view={view}
        you={step === 0 ? you : null}
        label={`Map of one test folder. Each street is a test file, each figure one test failure in one agent's run. ${status(view)}`}
      />

      <div className="step opening" data-step={0}>
        <div className="title">
          {children}
          <RunIt onFailed={(took) => setYou(took ? `your run: ${took} years` : "your run")} />
        </div>
      </div>

      <Slip step={1} id="shrug" title="Shrug" meko={["Conversations", "conversation_add_message"]}>
        <p className="lede">
          Real agents, a real library: {counts.sessions} sessions, {counts.runs} test runs, {counts.failed} of them failed. We searched what
          the agents wrote for words such as &ldquo;flaky&rdquo; and read every hit. {counts.said.length} times an agent waved the failure away:
        </p>
        <ul className="sayings">
          {QUOTED.map((r) => {
            const i = place(r);
            return (
              <li key={r.run}>
                <button
                  type="button"
                  aria-pressed={focus === i}
                  onMouseEnter={() => setFocus(i)}
                  onMouseLeave={() => setFocus(null)}
                  onFocus={() => setFocus(i)}
                  onBlur={() => setFocus(null)}
                  onClick={() => setFocus(i)}
                >
                  &ldquo;{r.words}&rdquo;
                  <span>Claude Code, agent {r.agent}, {r.fails.length} {r.fails.length === 1 ? "test" : "tests"} failing</span>
                </button>
              </li>
            );
          })}
        </ul>
        <p className="fine">Unedited. Point at one to see its failures on the map. <Link href="/case/1#shrugged">All of them</Link></p>
      </Slip>

      <Slip step={2} id="pool" title="Pool" meko={["Conversations, read back", "GET …/conversations"]}>
        <p className="lede">Every failed run says what ran before it. One agent&rsquo;s few runs seldom say enough. Together, they point.</p>
        <fieldset className="switch">
          <legend className="vh">How the failures are compared</legend>
          {MODES.map(([value, text]) => (
            <label key={value} className={pool.mode === value ? "on" : ""}>
              <input type="radio" name="mode" checked={pool.mode === value} onChange={() => set({ mode: value })} />
              {text}
            </label>
          ))}
        </fieldset>
        <label className="slider">
          <span>Runs in the pile: <b>{pool.n}</b> of {RUNS}</span>
          <input type="range" min={1} max={RUNS} value={pool.n} onChange={(e) => set({ n: Number(e.target.value) })} />
        </label>
        <p className="status" aria-live="polite">{says}</p>
        <button type="button" className="quiet" onClick={replay}>Replay the {RUNS} runs</button>
        <details className="astable">
          <summary>Read as a table</summary>
          <PileTable n={pool.n} />
        </details>
      </Slip>

      <Slip step={3} id="prove" title="Prove" meko={["Artifacts", "artifact_put"]}>
        <p className="lede">A suspect is only a guess. So Shrug runs the experiment, alternating: with the suspect, without it.</p>
        <Marks label="with it" failed={told.withFailed} runs={told.withRuns} />
        <Marks label="without" failed={told.withoutFailed} runs={told.withoutRuns} />
        <p>What stays is the shortest command that shows it. It is what you ran at the top.</p>
        <pre className="command">{told.command}</pre>
        <Copy text={told.command} />
      </Slip>

      <Slip step={4} id="approve" title="Approve" meko={["Shared memory", "memory_promote"]}>
        <p className="lede">A person reads the case and says yes. Only then is the cause shared with the next agent:</p>
        <blockquote>{told.because}</blockquote>
        <p className="stamp">Approved {told.approvedOn}, simulated</p>
        <p className="fine">In this demo a script pressed yes, and Shrug marks it as such. When the command stops failing, <code>shrug recheck</code> says so, and a person withdraws the cause.</p>
      </Slip>

      <Slip step={5} id="know" title="Know" meko={["Shared memory and knowledge base, one search", "knowledgebase_search"]}>
        <p className="lede">Another agent, another ticket, another failing test. Under the failure it reads, after {told.answerSeconds.toFixed(1)} seconds:</p>
        <pre className="terminal">{told.answer.join("\n")}</pre>
        <p className="lede">From its report, unedited: &ldquo;{told.report}&rdquo;</p>
        <p className="fine"><Link href="/case/1">Follow the whole case</Link>, from {FILE} to this answer.</p>
      </Slip>
    </section>
  );
}
