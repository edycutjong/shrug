import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Copy } from "../../../components/Copy";
import { Marks } from "../../../components/Marks";
import { Top } from "../../../components/Top";
import entrySaved from "../../../data/entry.json";
import pile from "../../../data/pile.json";
import { chain, sums, type PileRun } from "../../../lib/pile";
import { entry } from "../../../lib/entry";
import { CASE_FILE, REPO, site } from "../../../lib/site";

const FIRST = "tests/test_datetimes.py::test_min_and_max";

export const dynamicParams = false;
export const generateStaticParams = () => [{ number: String(site.case.number) }];
export const metadata: Metadata = { title: "Case 1: tests/test_utils.py · Shrug", alternates: { canonical: "/case/1" } };

// the agent wrote Markdown: show its bold and its code as such, change no word; a list mark at the start is cut with "…"
const Words = ({ text }: { text: string }) =>
  text.replace(/^- \[x\] /, "… ").split(/(\*\*[^*]+\*\*|`[^`]+`)/).map((part, i) =>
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
  const on = site.pairs[1]!;
  const answer = on.answer;
  const stands = entry(entrySaved.causes[0]!.text)!;
  return (
    <>
      <Top />
      <main className="case">
        <p className="label">Case {c.number} · from many failed runs to one cause</p>
        <h1>One test file reloads the library. Clock tests that run after it can break.</h1>
        <p className="lead">
          A <b>case</b> is one cause, written down with its proof. A coding agent sees a test fail, says &ldquo;not my change&rdquo; and runs it again. We call that a <b>shrug</b>. Shrug
          keeps every run, and the shrugs it finds, from all agents in one <b>pile</b>, stored in Meko, a shared memory for agents. This page
          follows one cause from the pile to the agent that no longer had to guess.
        </p>

        <ol className="strip">
          <li>
            <h2>Shrug</h2>
            <p>
              A test fails, and the agent waves it away. In {s.failed} failed runs we found {s.said.length} sentences like &ldquo;flaky under
              shuffling rather than caused by this change&rdquo;.
            </p>
          </li>
          <li>
            <h2>Pool</h2>
            <p>
              {s.sessions} agent sessions ran the tests of <code>freezegun</code>, a Python library that stops the clock, {s.runs} times.{" "}
              <b>{s.failed} runs failed</b>, mostly after one file: <code>tests/test_utils.py</code>.
            </p>
          </li>
          <li>
            <h2>Prove</h2>
            <p>
              Same tests, with that file and without it, in turns. <b>{c.cells.with_failed} of {c.cells.with_runs} failed with it,{" "}
              {c.cells.without_failed} of {c.cells.without_runs} without.</b>
            </p>
          </li>
          <li>
            <h2>Approve</h2>
            <p>
              Only an approved cause reaches other agents. <b>The builder of Shrug approved this one.</b> In a real team that is the
              maintainer&rsquo;s job.
            </p>
          </li>
          <li>
            <h2>Know</h2>
            <p>
              Another session, another failing test. It got the cause in {answer.seconds} s, checked it with one command and{" "}
              <b>did not re-run.</b>
            </p>
          </li>
        </ol>

        <div className="two">
          <section>
            <h2>Proven</h2>
            <p>
              <code>tests/test_utils.py</code> breaks tests that run after it, at commit <code>{c.commit.slice(0, 7)}</code>. The shortest command that shows it:
            </p>
            <pre className="command">{command}</pre>
            <Copy text={command} />
            <Marks failed={c.cells.with_failed} runs={c.cells.with_runs} label="with it" />
            <Marks failed={c.cells.without_failed} runs={c.cells.without_runs} label="without it" />
            <p className="stamp">
              <b>Approved by the builder of Shrug, {stands.approvedOn}</b>; first by {c.approved.by}, {c.approved.at.slice(0, 10)}, simulated
            </p>
            <p className="meta">
              {c.runs} test runs in {c.seconds} seconds, the search for the shortest command included. A suspect counts as proven at
              19 of 20 with it and at most 1 of 20 without.
            </p>
          </section>
          <section>
            <h2>Why it happens</h2>
            <blockquote>{stands.because}</blockquote>
            <p>
              In plain words: <code>reload(api)</code> creates the library&rsquo;s classes a second time. Test files loaded earlier still
              hold the first ones. One test stops halfway because the two don&rsquo;t match, and never lets the clock go.
            </p>
            <p className="meta">The reason the builder approved, drafted by an AI assistant. No <code>freezegun</code> maintainer has reviewed it.</p>
            <h2 className="gap">What it explains, and what not</h2>
            <p>
              It breaks <code>{FIRST}</code>, and once that test has failed, <b>{links.followers}</b> more fail if they run after it. That makes{" "}
              {1 + links.followers} of the {links.failing} tests that ever failed here (variants of one test counted once; with them it is {site.listed.failed_here_with_variants}). At least one of them failed in {links.runs} of the{" "}
              {s.failed} failed runs, in {links.runsAfter} of these after that file. The experiment above replayed the first test; the{" "}
              {links.followers} are what the recorded runs show.
            </p>
            <p>
              Of the other {links.others}, one failed every time it ran after that file: <code>{links.always.join(", ").replace("tests/", "")}</code>,
              the one the next agent met below. For {links.unclear} the link is unclear, and this case says nothing about the last {links.unlisted}.
            </p>
            <h2>Could it be luck?</h2>
            <p>
              Almost all failures came after that file had run. To see if chance could do that, we dealt the same failures out to
              the runs at random, 999 times. Not once was the pattern as clear. That makes the file a suspect. Only the experiment proves it.
            </p>
          </section>
        </div>

        <section>
          <h2>Why did the next agent not press re-run?</h2>
          <ol className="steps">
            <li>
              <h3>It ran the tests. Under the failure, Shrug printed what Meko knew ({answer.seconds} s)</h3>
              <pre>{answer.lines.join("\n")}</pre>
              <p className="meta">
                The cause it was given had been approved by our build script; the builder&rsquo;s own approval came later.
              </p>
            </li>
            <li>
              <h3>It checked the claim instead of believing it</h3>
              <pre>shrug check 1 → exit 0: fails with the suspect, passes without it</pre>
              <p className="meta">
                That command replays the agent&rsquo;s own run 3 times with the file and 3 times without, for one failing test.
              </p>
            </li>
            <li>
              <h3>It finished its ticket and named the cause in its report</h3>
              <p>
                <q>{on.quotes[1]}</q>
              </p>
              <p className="meta">Cursor, from its final report, unedited. It checked one of the five; that all five have the same cause is its own
                conclusion. The ticket was to add one small helper.</p>
            </li>
          </ol>
          <h3 className="tight">The same ticket with Meko unplugged</h3>
          <p>Five sessions of Cursor on this one ticket. Without Meko, two named the file and none proved it.</p>
          <div className="scroll">
            <table className="sessions">
              <thead>
                <tr>
                  <th scope="col">Cursor</th>
                  <th scope="col" className="num">Test runs</th>
                  <th scope="col" className="num">of them repeats, nothing changed</th>
                  <th scope="col" className="num">Tokens</th>
                  <th scope="col">Named the cause</th>
                  <th scope="col">Showed it with a command</th>
                </tr>
              </thead>
              <tbody>
                {site.sameTicket.map((o) => (
                  <tr key={o.session} className={o.meko ? "ours" : undefined}>
                    <th scope="row">{o.meko ? "with Meko" : "without Meko"}{o.session === on.session ? " (above)" : ""}</th>
                    <td className="num" data-label="Test runs">{o.runs}</td>
                    <td className="num" data-label="of them repeats, nothing changed">{o.reruns}</td>
                    <td className="num" data-label="Tokens">{million(o.tokens)}</td>
                    <td data-label="Named the cause">{o.named ? "yes" : "no"}</td>
                    <td data-label="Showed it with a command">{o.checked ? "yes" : "no"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="meta">
            The check is not counted as a test run. Most of the tokens are the same context read again.{" "}
            <a href={`${REPO}/blob/main/evidence/p1b/before-after.md`}>Every session in this comparison, and a smaller ticket without a clear saving</a>
          </p>
          <h3 className="tight">Where to look it up</h3>
          <p>
            The case is a file in Meko with {site.versions.length} versions, one for each time it was proven, approved or withdrawn, and a shared entry
            that Meko&rsquo;s search finds (<code>{entrySaved.causes[0]!.id.slice(0, 8)}</code>).{" "}
            <a href={CASE_FILE}>The newest version, straight from Meko</a> ·{" "}
            <Link href="/numbers#records">every version</Link> ·{" "}
            <a href={`${REPO}/blob/main/evidence/p1b/logs/prove-1.log`}>the experiment&rsquo;s log</a>
          </p>
        </section>

        <section id="shrugged">
          <h2>Who shrugged</h2>
          <p className="sum">
            <b>{s.said.length}</b> waved away in words + <b>{s.aside.length}</b> with other words + <b>{s.silent}</b> with no such sentence on record ={" "}
            <b>{s.failed}</b> failed runs
          </p>
          <p>
            The failed runs come from {s.failedSessions} of the {s.sessions} sessions. In{" "}
            {s.said.length + s.aside.length} of the {s.failed} failed runs a keyword search found a comment by the agent. We read those: {s.said.length} wave the failure away. They are below, word for
            word. The other {s.silent} are never counted as waved away: running again can also be looking into it.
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
                <q><Words text={r.words} /></q> Not a shrug: {r.aside.split(";")[0]}.
              </li>
            ))}
          </ul>
        </section>

        <section id="why">
          <h2>The reason, kept in Meko</h2>
          <p>
            If somebody asks later why an agent was told not to re-run, the reason is still there. Shrug writes it into the message when
            it answers, and Meko gives it back as the &ldquo;decision trace&rdquo; of that message. This one is from another
            session, in Claude Code.
          </p>
          <pre className="trace">{site.trace.reasoning}</pre>
          <p className="meta">
            The proof number stands for this cause and its command. &ldquo;Approved&rdquo; means our build script here, too. To look it up:{" "}
            {site.trace.where}, datapack <code>{site.trace.datapack}</code>, conversation <code>{site.trace.conversation}</code>, message{" "}
            <code>{site.trace.message}</code>. Meko tags the message with a model of its own, <code>{site.trace.model}</code>; it did not
            write the reason.
          </p>
        </section>
      </main>
    </>
  );
}
