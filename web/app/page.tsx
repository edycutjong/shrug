import Link from "next/link";

import { CaseMap } from "../components/CaseMap";
import { LiveFromMeko } from "../components/LiveFromMeko";
import { RunIt } from "../components/RunIt";
import { Benchmarks, Excuse } from "../components/Results";
import { site } from "../lib/site";
import pile from "../data/pile.json";

const REPO = "https://github.com/edycutjong/shrug";

const PARTS: [string, string, string, string][] = [
  ["Conversations", "The shrug, word for word", "conversation_add_message", "conversation 2b5d73a78690b10eaeb0127b18e78d44"],
  ["Private memory", "What an agent keeps before a person approves it: a decision, or its own guess", "memory_add · memory_search", "decision 3450343b-f11f-4fa7-b866-2e543e2cfa5b, saved by an agent, then shared, withdrawn since. No agent made a guess"],
  ["Shared memory", "The approved cause and its command", "memory_promote · knowledgebase_search", "entry 377d09e3-9579-4069-8d4d-e534fa28d9bd"],
  ["Knowledge base", "The approved cause once more, the team's testing rules, one decision record", "knowledgebase_upload_document", "decision bc8ecf54-f2cb-47b2-a5ac-6588ca07eaca"],
  ["Artifacts", "The case file, versioned", "artifact_put · artifact_get", "artifact 2930e940f471 (version 1)"],
  ["Self-learning", "A failure nobody could explain becomes work", "selflearning_query_log · selflearning_verify", "two open questions, asked again after the approval: Meko's own rating rose from mid to high for one, from low to mid for the other"],
  ["Decision trace", "Why an agent was told not to run the tests again", "REST …/decision-trace", `message ${site.trace.message}`],
  ["Withdrawal", "A cause that stops failing is taken back", "REST DELETE /promoted-memories/{id}", "asked again: gone"],
];

export default function Page() {
  const { failures, names, after } = pile.sizes.at(-1)!;
  const off = site.pairs[0]!;
  const on = site.pairs[1]!;
  return (
    <>
      <header className="top">
        <p className="mark"><span aria-hidden="true">¯\_(ツ)_/¯</span> Shrug</p>
        <nav aria-label="On this page">
          <a href="#run">Run it</a>
          <a href="#proof">Numbers</a>
          <Link href="/case/1">The case file</Link>
          <a href={REPO}>Code</a>
        </nav>
      </header>

      <main>
        <section className="first">
          <div className="pitch">
            <h1>Your coding agents shrug at failing tests. Prove the cause once. The next one knows.</h1>
            <p className="hook">
              Same test. Run alone, it <b className="passes">passes</b>. Run after one other test, it{" "}
              <b className="fails">fails</b>.
            </p>
            <p className="lead">
              Your AI agent calls that &ldquo;not my change&rdquo;, runs it again and moves on. Shrug keeps every agent&rsquo;s runs
              in one Meko memory until they point at a cause. An experiment proves it, a person approves it, and the next agent
              that meets it is told.
            </p>
            <p className="cta">
              <a className="button primary" href="#run">Run it in your browser</a>
              <Link className="button quiet" href="/case/1">See who shrugged</Link>
            </p>
          </div>
          <div className="mapwrap">
            <CaseMap />
            <p className="snow">
              In 1854 John Snow stacked one mark per death at its own door, until the marks pointed at one water pump. Here
              each street is a test file, and each figure one test failure from the runs of 12 real agent sessions. {after} of the {failures} came after one file, and those
              point at it. The proof is about one test. In these runs, once it had failed, 14 more failed every time
              they ran after it: 15 of the {names} tests in all. <Link href="/case/1">The case, step by step</Link>
            </p>
          </div>
          <figure className="receipt">
            <pre>1 failed, 1 passed in 1326496979.73s (15352 days, 23:22:59)</pre>
            <figcaption>
              One test froze the clock in 2012 and never let it go, so the test tool (pytest) believes the run took 42 years. Two real
              tests of a real library, <a href="https://github.com/spulec/freezegun">freezegun</a>. Run them yourself below.
            </figcaption>
          </figure>
        </section>

        <section id="run">
          <h2>Run it: same test, different order</h2>
          <p>
            The library&rsquo;s own tests, unchanged, at commit <code>92d61b3</code>. Press the first button, then the second.
          </p>
          <RunIt />
        </section>

        <section id="next">
          <h2>The next agent, with the shared memory and without it</h2>
          <p>
            Same tool (Cursor), same ticket: add one small helper to the library. The team had decided, in another session,
            that such a helper returns <code>None</code> when the clock is not frozen. The ticket did not mention it.
          </p>
          <div className="pair">
            {[
              { title: "Meko unplugged", s: off },
              { title: "Meko on", s: on },
            ].map(({ title, s }) => (
              <article key={title} className={title === "Meko on" ? "on" : "off"}>
                <h3>{title}</h3>
                <p className="big">
                  <b>{s.runs}</b> {s.runs === 1 ? "test run" : "test runs"} · <b>{(s.tokens / 1e6).toFixed(2)}M</b> tokens ·{" "}
                  <b>{s.reruns}</b> re-runs
                </p>
                <p className="label">What Shrug told it</p>
                <pre>{s.answer.lines.slice(0, 5).join("\n")}</pre>
                <p className="label">From its final report, unedited</p>
                <ul>
                  {s.quotes.map((q) => (
                    <li key={q}>&ldquo;{q}&rdquo;</li>
                  ))}
                </ul>
              </article>
            ))}
          </div>
          <p className="verdict">
            With Meko the agent followed the team&rsquo;s decision and checked the known cause. Without it, the agent chose to raise
            an error instead.
          </p>
          <p className="note">
            A run of <code>shrug check</code> replays the test six more times; that is not counted as a test run. One pair of the <a href={`${REPO}/blob/main/evidence/p1b/before-after.md`}>five sessions on this ticket</a>; the other
            three: {site.sameTicket.filter((o) => o.session !== off.session && o.session !== on.session).map((o) => `${o.runs} runs, ${(o.tokens / 1e6).toFixed(2)}M ${o.meko ? "with Meko" : "without"}`).join("; ")}. Most of those tokens are the same context read again. On a second, smaller ticket there was no clear saving.
          </p>
          <p className="note">
            An agent can find this cause alone. Two of the three sessions without Meko on this ticket named it, one of them
            after 2 test runs (they went on to 15 and 16). Neither proved it, and nobody after them would have known. In one
            session with Meko a review agent found a break of the team&rsquo;s testing rules; it was sent back and fixed.
          </p>

          <h3 className="gap">A notes file is as old as its branch</h3>
          <p>
            We gave agents a branch that was cut before the team knew something: once
            the proven cause, once a changed decision (such a helper no longer returns <code>None</code>, it raises{" "}
            <code>NotFrozenError</code>).
          </p>
          <div className="scroll">
            <table>
              <thead>
                <tr><th>Where the team&rsquo;s knowledge is</th><th>Names the known cause and shows it with a command</th><th>New code follows the changed decision</th></tr>
              </thead>
              <tbody>
                <tr><th scope="row">A notes file in git</th><td>0 of 2: the file was not on that branch yet</td><td>0 of 2: both coded the old rule</td></tr>
                <tr><th scope="row">Meko</th><td>2 of 2</td><td>2 of 2</td></tr>
              </tbody>
            </table>
          </div>
          <p className="note">
            Eight sessions of Claude Code with a small model, two for each cell. What counts was written down before the first one. They
            show that this happens, not how often. The first zero follows from the setup: the branch is older than the notes file. The second is the
            test: there the file was on the branch, with the old text. Merging <code>main</code> would have brought the newer file to both; no agent
            looked there. The Meko sessions took longer: 62 to 232 seconds, against 50 to 59.{" "}
            <a href={`${REPO}/blob/main/bench/RESULTS.md#the-old-branch-a-file-in-git-is-as-old-as-its-branch`}>The scene and its transcripts</a>
          </p>
        </section>

        <Excuse />
        <Benchmarks />

        <section id="meko">
          <h2>What Meko does here</h2>
          <p>
            With Meko unplugged, each agent is alone again: there is no pile, no new cause, no decision to follow. A file in git
            can pass a cause on too. In our benchmark above it did a little better at getting the cause named (12 of 16 against
            11), and Meko at getting it shown with a command (8 against 7). But somebody has to find the cause first, and the
            file stays on its branch. Meko collects the runs that get it found, and what it holds does not depend on the branch.
          </p>
          <a className="plan" href="/architecture.html">
            {/* eslint-disable-next-line @next/next/no-img-element -- already lossless and small, and it must stay sharp */}
            <img src="/architecture.png" width={2400} height={2300} loading="lazy" alt="A street with three blocks: the agents, the maintainer, the next agent. Six parts of Meko run under it as pipes and are the only link between them. Below, the same street without Meko: the tests still run, and Pool, Prove, Approve and Know are struck out." />
            <span>Open the picture and unplug Meko</span>
          </a>
          <p>Ids in the table are from our datapack on Meko Cloud.</p>
          <div className="scroll">
            <table>
              <thead>
                <tr><th>Part</th><th>Job</th><th>Call</th><th>One real record</th></tr>
              </thead>
              <tbody>
                {PARTS.map(([part, job, call, id]) => (
                  <tr key={part}>
                    <th scope="row">{part}</th>
                    <td>{job}</td>
                    <td><code>{call.split("_").map((w, i) => (i ? [<wbr key={i} />, `_${w}`] : w))}</code></td>
                    <td><code>{id}</code></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>
            The pile&rsquo;s verdict is computed in Python. With a database set, the same counts are recounted in SQL over a run
            table rebuilt from Meko&rsquo;s records. In our runs that database was YugabyteDB, in a container. We don&rsquo;t use Meko&rsquo;s own Postgres tools.
          </p>
          <LiveFromMeko
            savedOn="26 Dec 2026"
            saved={`shared entry 377d09e3-9579-4069-8d4d-e534fa28d9bd (approval by script, "simulated")\n\n${site.case.because}`}
          />
        </section>

        <section id="limits">
          <h2>Limits</h2>
          <ul>
            <li>Sharing the runs is the main gain. Sorting by cause rather than by test name is a smaller one.</li>
            <li>One agent that makes as many runs itself, and applies the same rule, does as well as the pool. The pool&rsquo;s point is that nobody has to decide to look.</li>
            <li>A strong model that is told to look finds an order cause like this one cheaply. Shrug&rsquo;s gain is that the next agent does not have to look.</li>
            <li>The <code>freezegun</code> failures need a shuffled order or two files named together. In its own order the suite passes. The rule was developed on this project.</li>
            <li>Most known causes are faults in tests, not in products, so we say &ldquo;cause&rdquo;, not &ldquo;bug&rdquo;.</li>
            <li><code>shrug excuse</code> is not a safety gate: in our test, 7 of its 15 verdicts on real breaks said “not yours” (3 of the 7 about a change that was a mistake in our own list).</li>
            <li>In 3 of the 9 sessions with a known cause, Shrug&rsquo;s own answer came too late, and the agent found the cause by searching Meko itself.</li>
            <li><code>shrug excuse</code> says “not yours” after 20 runs with your change and without the known cause, none of them failing. A break that shows in fewer than 14% of runs can slip through those (95% confidence).</li>
            <li>The approval in this demo was given by a script and is labelled &ldquo;simulated&rdquo;. In real use a maintainer approves.</li>
          </ul>
        </section>

        <section id="use">
          <h2>Use it on your project</h2>
          <pre className="install">{`git clone ${REPO} && pip install "./shrug[meko]"
shrug run -- pytest tests`}</pre>
          <p>
            Python 3.10 or later, and pytest. Recording runs needs no key; sharing them needs a Meko key and a datapack. The rule text for your agent is in the{" "}
            <a href={REPO}>repository</a>.
          </p>
        </section>
      </main>
      <footer>
        <p>
          Built for ContextCon: Remember Everything, theme 01, &ldquo;One Memory, Every Coding Agent&rdquo;.{" "}
          <a href={REPO}>Code and logs</a>. freezegun is Apache-2.0 and ships here unmodified, with its licence.
        </p>
      </footer>
    </>
  );
}
