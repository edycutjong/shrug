import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Copy } from "../../../components/Copy";
import pile from "../../../data/pile.json";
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

export default async function Case({ params }: { params: Promise<{ number: string }> }) {
  if ((await params).number !== String(site.case.number)) notFound();
  const c = site.case;
  const command = `pytest ${c.command.join(" ")}`;
  // by test function: two parameters of one test are one test, as in the shared entry
  const followers = new Set(
    Object.entries(c.pattern as Record<string, string[]>)
      .filter(([, p]) => p.length === 1 && p[0] === FIRST)
      .map(([t]) => t.replace(/\[.*$/, "")),
  ).size;
  const failed = pile.runs.filter((r) => r.fails.length);
  const shrugs = pile.runs.filter((r) => r.source);
  const said = shrugs.filter((r) => r.source === "said" && !r.aside);
  const aside = shrugs.filter((r) => r.aside);
  const sessions = new Set(failed.map((r) => r.agent)).size;
  const answer = site.pairs[1]!.answer;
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

        <div className="two">
          <section>
            <h2>Proven</h2>
            <p>
              <code>tests/test_utils.py</code> breaks tests that run after it, at commit <code>{c.commit.slice(0, 7)}</code>.
            </p>
            <pre className="command">{command}</pre>
            <Copy text={command} />
            <Marks failed={c.cells.with_failed} runs={c.cells.with_runs} label="with it" />
            <Marks failed={c.cells.without_failed} runs={c.cells.without_runs} label="without it" />
            <p className="stamp">
              Approved by {c.approved.by}, {c.approved.at.slice(0, 10)} · <b>simulated</b>: no person approved this demo case
            </p>
            <p className="meta">
              {c.runs} runs of the experiment in {c.seconds} seconds. A suspect counts as proven at 19 of 20 with it and at most
              1 of 20 without.
            </p>
          </section>
          <section>
            <h2>The pattern, found by code</h2>
            <p>
              It breaks <code>{FIRST}</code>, and that failure takes <b>{followers}</b> more tests with it.
            </p>
            <h2>Why, in the maintainer&rsquo;s words</h2>
            <blockquote>{c.because}</blockquote>
            <h2>The pile</h2>
            <p className="meta">{site.pool}</p>
            <p className="meta">The map draws 82 agent runs; 2 of them ran no test and are not counted here.</p>
            <p className="meta">
              The score is a cut-off, not an exact probability: one run can count on both sides.
            </p>
          </section>
        </div>

        <section>
          <h2>Why did the last agent not press re-run?</h2>
          <ol className="steps">
            <li>
              <h3>It asked, and Meko answered in {answer.seconds} s</h3>
              <pre>{answer.lines.join("\n")}</pre>
            </li>
            <li>
              <h3>It ran the check on its own run</h3>
              <pre>shrug check 1 → exit 0: fails with the suspect, passes without it</pre>
            </li>
            <li>
              <h3>The check rests on the case file</h3>
              <p>
                The case is a versioned artifact in Meko (first version <code>2930e940f471</code>, read back by its hash) and a shared
                entry both of Meko&rsquo;s searches find (<code>428ee258</code>).{" "}
                <a href={`${REPO}/blob/main/evidence/p1b/case-1.json`}>The file</a> ·{" "}
                <a href={`${REPO}/blob/main/evidence/p1b/logs/prove-1.log`}>the experiment&rsquo;s log</a>
              </p>
            </li>
            <li>
              <h3>The case rests on the shrugs</h3>
              <p>
                {failed.length} failed runs, from {sessions} of 12 agent sessions. <a href="#shrugged">Who shrugged, below.</a>
              </p>
            </li>
          </ol>
        </section>

        <section id="shrugged">
          <h2>Who shrugged</h2>
          <p>
            A phrase search found a sentence for {said.length + aside.length} of the {pile.runs.length} runs. Read by hand,{" "}
            {said.length} wave the failure away; they are below, word for word, the agent&rsquo;s own formatting included.{" "}
            {shrugs.length - said.length - aside.length} more failed runs were followed by no sentence: running again can also
            be looking into it, so those are never counted as waved away.
          </p>
          <ul className="shrugs">
            {said.map((r) => (
              <li key={r.run}>
                <q><Words text={r.words} /></q>
                <span className="meta">
                  {r.tool === "cursor" ? "Cursor" : "Claude Code"} · agent {r.agent} · run <code>{r.run.slice(0, 12)}</code>
                </span>
              </li>
            ))}
          </ul>
          <h3 className="tight">The other {aside.length} sentences the search picked up</h3>
          <ul className="note">
            {aside.map((r) => (
              <li key={r.run}>
                <q><Words text={r.words} /></q> Not a shrug: {r.aside}.
              </li>
            ))}
          </ul>
        </section>

        <section>
          <h2>Shrug&rsquo;s reasoning, as Meko&rsquo;s decision trace keeps it</h2>
          <p>
            Shrug writes why it answered into the message. This is what Meko&rsquo;s trace returns for the moment an agent was
            told the cause, read from {site.trace.where}, datapack <code>{site.trace.datapack}</code>.
          </p>
          <pre className="trace">{`conversation ${site.trace.conversation}
message      ${site.trace.message}
model        ${site.trace.model}   (Meko's own)

${site.trace.reasoning}`}</pre>
        </section>
      </main>
    </>
  );
}
