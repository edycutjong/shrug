import Link from "next/link";

import { CaseMap } from "../components/CaseMap";
import { LiveFromMeko } from "../components/LiveFromMeko";
import { RunIt } from "../components/RunIt";
import { Benchmarks, Excuse } from "../components/Results";
import { site } from "../lib/site";

const REPO = "https://github.com/edycutjong/shrug";

const PARTS: [string, string, string, string][] = [
  ["Conversations", "The shrug, word for word", "conversation_add_message", "conversation 2b5d73a78690b10eaeb0127b18e78d44"],
  ["Private memory", "An agent's own guess, never shown as fact", "memory_add", "kept per person, never part of an answer"],
  ["Shared memory", "The approved cause and its command", "memory_promote · knowledgebase_search", "entry 377d09e3-9579-4069-8d4d-e534fa28d9bd"],
  ["Knowledge base", "The team's testing rules and one decision record", "knowledgebase_upload_document", "decision bc8ecf54-f2cb-47b2-a5ac-6588ca07eaca"],
  ["Artifacts", "The case file, versioned", "artifact_put · artifact_get", "artifact 2930e940f471 (version 1)"],
  ["Self-learning", "A failure nobody could explain becomes work", "selflearning_query_log · selflearning_verify", "gap: mid before, high after"],
  ["Decision trace", "Why the next agent did not re-run", "REST …/decision-trace", `message ${site.trace.message}`],
  ["Withdrawal", "A cause that stops failing is taken back", "REST DELETE /promoted-memories/{id}", "asked again: gone"],
];

export default function Page() {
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
              each figure is one failed test from the runs of 12 real agent sessions.
            </p>
          </div>
          <figure className="receipt">
            <pre>1 failed, 1 passed in 1326496979.73s (15352 days, 23:22:59)</pre>
            <figcaption>
              That is pytest, a widely used test tool, reporting on two tests in one real library,{" "}
              <a href="https://github.com/spulec/freezegun">freezegun</a>. The first one left the clock frozen on 14 January
              2012, so the tool&rsquo;s own stopwatch reads 42 years. Run it yourself below.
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
            what such a helper returns when the clock is not frozen. Neither agent was told.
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
          <p className="note">
            One pair of the <a href={`${REPO}/blob/main/evidence/p1b/before-after.md`}>five sessions on this ticket</a>; the other
            three: {site.sameTicket.map((o) => `${o.runs} runs, ${(o.tokens / 1e6).toFixed(2)}M ${o.meko ? "with Meko" : "without"}`).join("; ")}. Most of those tokens are the same context read again, and on the smaller ticket Meko made them no fewer.
            A review agent found one testing-rule break in a session with Meko; it was sent back and fixed. Fairness: an
            agent can find this cause alone. Two of the three sessions without Meko on this ticket named it, one of them
            after 2 test runs (they went on to 15 and 16). Neither proved it, and nobody after them would have known.
          </p>

          <h3 className="gap">What a notes file in git can&rsquo;t do</h3>
          <p>
            A branch that was cut last week holds last week&rsquo;s notes. We gave agents such a branch, and the team changed its
            decision in the meantime: a helper that used to return <code>None</code> must now raise <code>NotFrozenError</code>.
          </p>
          <div className="scroll">
            <table>
              <thead>
                <tr><th>Where the team&rsquo;s knowledge is</th><th>Names the known cause and shows it with a command</th><th>New code follows the changed decision</th></tr>
              </thead>
              <tbody>
                <tr><th scope="row">A notes file in git</th><td>0 of 2 sessions</td><td>0 of 2: both coded the outdated rule</td></tr>
                <tr><th scope="row">Meko</th><td>2 of 2 sessions</td><td>2 of 2</td></tr>
              </tbody>
            </table>
          </div>
          <p className="note">
            Eight sessions of Claude Code with a small model, written down before the first one. They show that this happens, not how
            often. Merging <code>main</code> would have helped the file; no agent looked there. The Meko sessions took longer.{" "}
            <a href={`${REPO}/blob/main/bench/RESULTS.md#the-old-branch-what-a-file-in-git-cant-do`}>The scene and its transcripts</a>
          </p>
        </section>

        <Excuse />
        <Benchmarks />

        <section id="meko">
          <h2>What Meko does here</h2>
          <p>
            With Meko unplugged, each agent is alone again: there is no pile, no cause, no decision to follow. A file in git
            can also hand the next agent a cause, and in our benchmark above it did better at that overall. It needs
            somebody to have found the cause first; Meko holds the runs and shrugs that get it found. And it stops at the
            branch: a changed decision or a withdrawn cause reaches every agent through Meko without a pull. Ids are from our datapack on Meko Cloud.
          </p>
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
                    <td><code>{call}</code></td>
                    <td><code>{id}</code></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>
            The pile&rsquo;s verdict is computed in Python. With a database set, the same counts are recounted in SQL over a run
            table rebuilt from Meko&rsquo;s records, here YugabyteDB in a container. Meko&rsquo;s own Postgres tools are switched off
            on Cloud at the moment.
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
            <li>One agent that pays for as many runs itself does as well as the pool. The pool&rsquo;s point is that nobody has to decide to look.</li>
            <li>A strong model that is told to look finds an order cause like this one cheaply. Shrug&rsquo;s gain is that the next agent does not have to look.</li>
            <li>The <code>freezegun</code> failures need a shuffled order or two files named together. In its own order the suite passes. The rule was developed on this project.</li>
            <li>Most known causes are faults in tests, not in products, so we say &ldquo;cause&rdquo;, not &ldquo;bug&rdquo;.</li>
            <li>&ldquo;Not your change&rdquo; rules out, with 95% confidence, only breaks that show in at least 14% of runs.</li>
            <li>The approval in this demo was given by a script and is labelled &ldquo;simulated&rdquo;. In real use a maintainer approves.</li>
          </ul>
        </section>

        <section id="use">
          <h2>Use it on your project</h2>
          <pre className="install">{`git clone ${REPO} && pip install ./shrug
shrug run -- pytest tests`}</pre>
          <p>
            Python 3.10 or later, pytest, and a free Meko key. The rule text for your agent is in the{" "}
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
