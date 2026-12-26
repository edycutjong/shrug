import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Copy } from "../../../components/Copy";
import pile from "../../../data/pile.json";
import { chain, sums, type PileRun } from "../../../lib/pile";
import { site } from "../../../lib/site";

const REPO = "https://github.com/edycutjong/shrug";
const FIRST = "tests/test_datetimes.py::test_min_and_max";

export const dynamicParams = false;
export const generateStaticParams = () => [{ number: String(site.case.number) }];
export const metadata: Metadata = { title: "Case 1: tests/test_utils.py · Shrug" };

const Marks = ({ failed, runs, label }: { failed: number; runs: number; label: string }) => (
  <div className="marks">
    <span className="label">{label}</span>
    <span aria-hidden="true">
      {Array.from({ length: runs }, (_, i) => (
        <i key={i} className={i < failed ? "full" : "empty"} />
      ))}
    </span>
    <b>
      {failed} of {runs} failed
    </b>
  </div>
);

// the agent wrote Markdown: show its bold and its code as such, change no word
const Words = ({ text }: { text: string }) =>
  text.split(/(\*\*[^*]+\*\*|`[^`]+`)/).map((part, i) =>
    part.startsWith("**") ? <b key={i}>{part.slice(2, -2)}</b> : part.startsWith("`") ? <code key={i}>{part.slice(1, -1)}</code> : part,
  );

const tool = (name: string) => (name === "cursor" ? "Cursor" : "Claude Code");
const million = (n: number) => `${(n / 1e6).toFixed(2)} million`;

export default async function Case({ params }: { params: Promise<{ number: string }> }) {
  if ((await params).number !== String(site.case.number)) notFound();
  const c = site.case;
  const runs = pile.runs as PileRun[];
  const command = `pytest ${c.command.join(" ")}`;
  const s = sums(runs);
  const links = chain(runs, c.pattern as unknown as Record<string, string[]>, FIRST);
  const [off, on] = [site.pairs[0]!, site.pairs[1]!];
  const answer = on.answer;
  return (
    <>
      <header className="top">
        <p className="mark">
          <Link href="/">
            <span aria-hidden="true">¯\_(ツ)_/¯</span> Shrug
          </Link>
        </p>
        <nav aria-label="Pages">
          <Link href="/#run">Run it</Link>
          <Link href="/#proof">Numbers</Link>
          <a href={REPO}>Code</a>
        </nav>
      </header>
      <main className="case">
        <p className="label">Case {c.number} · the file a person reads in two minutes</p>
        <h1>One test reloads the library. Every clock test after it can break.</h1>
        <p className="lead">
          A coding agent sees a test fail, says &ldquo;not my change&rdquo; and runs it again. We call that a <b>shrug</b>. Shrug
          keeps every run and every shrug, from all agents, in one shared store on Meko: the <b>pile</b>. This page follows one
          cause from the pile to the agent that no longer had to guess.
        </p>

        <ol className="strip">
          <li>
            <h2>The pile points</h2>
            <p>
              {s.sessions} agent sessions ran the tests of one library {s.runs} times. <b>{s.failed} runs failed.</b> What stood
              before the failures: <code>tests/test_utils.py</code>.
            </p>
          </li>
          <li>
            <h2>An experiment proves it</h2>
            <p>
              Same tests, with that file and without it, in turns. <b>{c.cells.with_failed} of {c.cells.with_runs} failed with it,{" "}
              {c.cells.without_failed} of {c.cells.without_runs} without.</b>
            </p>
          </li>
          <li>
            <h2>Somebody approves it</h2>
            <p>
              Only then may other agents see it. <b>Here our build script pressed the button, no person did.</b> In a real team
              the maintainer does.
            </p>
          </li>
          <li>
            <h2>The next agent knows</h2>
            <p>
              Another failing test, another session. It got the cause in {answer.seconds} s, checked it with one command and{" "}
              <b>did not re-run.</b>
            </p>
          </li>
        </ol>

        <div className="two">
          <section>
            <h2>Proven</h2>
            <p>
              <code>tests/test_utils.py</code> breaks tests that run after it, in <code>freezegun</code> at commit{" "}
              <code>{c.commit.slice(0, 7)}</code>. The shortest command that shows it:
            </p>
            <pre className="command">{command}</pre>
            <Copy text={command} />
            <Marks failed={c.cells.with_failed} runs={c.cells.with_runs} label="with it" />
            <Marks failed={c.cells.without_failed} runs={c.cells.without_runs} label="without it" />
            <p className="stamp">
              Approved by {c.approved.by}, {c.approved.at.slice(0, 10)} · <b>simulated</b>: no person approved this demo case
            </p>
            <p className="meta">
              {c.runs} test runs in {c.seconds} seconds, the search for the shortest command included. A suspect counts as proven at
              19 of 20 with it and at most 1 of 20 without.
            </p>
          </section>
          <section>
            <h2>Why it happens</h2>
            <blockquote>{c.because}</blockquote>
            <p className="meta">Written for this demo, in the maintainer&rsquo;s place.</p>
            <h2>What it explains, and what not</h2>
            <p>
              It breaks <code>{FIRST}</code>, and that failure takes <b>{links.followers}</b> more tests with it: {1 + links.followers}{" "}
              of the {links.failing} tests that ever failed in the pile, in {links.runs} of the {s.failed} failed runs. About the other{" "}
              {links.others} this case claims nothing.
            </p>
            <h2>Could it be luck?</h2>
            <p>
              We dealt the same failures out at random over the same runs, 999 times. None of the 999 came out as one-sided as the
              real pile. That makes a suspect, not a cause; the experiment does the rest.
            </p>
            <p className="meta">
              As recorded: {site.pool} It counts each parameter of a test on its own (41, not {links.failing}) and leaves out 2 of the{" "}
              {s.runs} runs, which ran no test. The score is a cut-off, not a probability.
            </p>
          </section>
        </div>

        <section>
          <h2>Why did the next agent not press re-run?</h2>
          <ol className="steps">
            <li>
              <h3>It ran the tests, and the answer from Meko stood under the failure ({answer.seconds} s)</h3>
              <pre>{answer.lines.join("\n")}</pre>
              <p className="meta">
                The cause it was given had been approved by our build script, not by a person.
              </p>
            </li>
            <li>
              <h3>It checked the claim instead of believing it</h3>
              <pre>shrug check 1 → exit 0: fails with the suspect, passes without it</pre>
            </li>
            <li>
              <h3>It finished its ticket and named the cause in its report</h3>
              <p>
                <q>{on.quotes[1]}</q>
              </p>
              <p className="meta">Cursor, from its final report, unedited. It had been asked to add one small helper.</p>
            </li>
            <li>
              <h3>The same ticket with Meko unplugged</h3>
              <p>
                {off.runs} test runs, {off.reruns} of them again without changing anything, {million(off.tokens)} tokens. With Meko:{" "}
                {on.runs} test run, {on.reruns} re-runs, {million(on.tokens)} tokens, the check not counted as a run. One pair, shown for its size; here are{" "}
                <a href={`${REPO}/blob/main/evidence/p1b/before-after.md`}>all of them</a>.
              </p>
            </li>
          </ol>
          <h3 className="tight">Where to look it up</h3>
          <p>
            The case is a versioned file in Meko (first version <code>2930e940f471</code>, read back by its hash) and a shared entry
            that Meko&rsquo;s search finds (<code>428ee258</code>).{" "}
            <a href={`${REPO}/blob/main/evidence/p1b/case-1.json`}>The file</a> ·{" "}
            <a href={`${REPO}/blob/main/evidence/p1b/logs/prove-1.log`}>the experiment&rsquo;s log</a>
          </p>
        </section>

        <section id="shrugged">
          <h2>Who shrugged</h2>
          <p className="sum">
            <b>{s.said.length}</b> waved away in words + <b>{s.aside.length}</b> with other words + <b>{s.silent}</b> without a word ={" "}
            <b>{s.failed}</b> failed runs
          </p>
          <p>
            The failed runs come from {s.failedSessions} of the {s.sessions} sessions. A phrase search found a sentence after{" "}
            {s.said.length + s.aside.length} of them; read by hand, {s.said.length} wave the failure away. They are below, word for
            word. The {s.silent} without a word are never counted as waved away: running again can also be looking into it.
          </p>
          <ul className="shrugs">
            {s.said.map((r) => (
              <li key={r.run}>
                <q><Words text={r.words} /></q>
                <span className="meta">
                  {tool(r.tool)} · agent {r.agent} · run <code>{r.run.slice(0, 12)}</code>
                </span>
              </li>
            ))}
          </ul>
          <h3 className="tight">The other {s.aside.length} sentences the search picked up</h3>
          <ul className="note">
            {s.aside.map((r) => (
              <li key={r.run}>
                <q><Words text={r.words} /></q> Not a shrug: {r.aside}.
              </li>
            ))}
          </ul>
        </section>

        <section>
          <h2>The reason, kept in Meko</h2>
          <p>
            Months later somebody asks why an agent refused to re-run. Shrug writes its reason into the message when it answers, and
            Meko&rsquo;s decision trace returns it. This one is from another session (Claude Code), read from {site.trace.where},
            datapack <code>{site.trace.datapack}</code>. A datapack is Meko&rsquo;s word for one shared store.
          </p>
          <pre className="trace">{site.trace.reasoning}</pre>
          <p className="meta">
            Code wrote these words, no model did. &ldquo;Approved&rdquo; means approved by our build script here, too. Conversation{" "}
            <code>{site.trace.conversation}</code>, message <code>{site.trace.message}</code>. The trace also names{" "}
            <code>{site.trace.model}</code>: that is the model Meko itself used on this message, not ours.
          </p>
        </section>
      </main>
    </>
  );
}
