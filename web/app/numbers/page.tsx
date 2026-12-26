import type { Metadata } from "next";

import { Benchmarks, Excuse } from "../../components/Results";
import { Top } from "../../components/Top";
import entrySaved from "../../data/entry.json";
import { CASE_FILE, REPO, site } from "../../lib/site";

export const metadata: Metadata = { title: "The numbers, losses included · Shrug", alternates: { canonical: "/numbers" } };

const PARTS: [string, string, string, string][] = [
  ["Conversations", "The shrug, word for word", "conversation_add_message", "conversation 2b5d73a78690b10eaeb0127b18e78d44"],
  ["Private memory", "A decision as the agent noted it, before a person makes it the team's", "memory_add · memory_search", `decision ${site.relay.memory}, saved by Claude Code, shared after a yes, followed by Cursor, withdrawn since. An agent's own guess about a cause would go here too; none was saved`],
  ["Shared memory", "The approved cause and its command", "memory_promote · knowledgebase_search", `entry ${entrySaved.causes[0]!.id}, the one that stands now`],
  ["Knowledge base", "The team's testing rules and a decision record; the approved cause too, so that Meko's other search finds it", "knowledgebase_upload_document", "decision bc8ecf54-f2cb-47b2-a5ac-6588ca07eaca"],
  ["Artifacts", "The case file, versioned", "artifact_put · artifact_get", `${site.versions.length} versions, below. The newest: ${site.versions.at(-1)!.hash.slice(0, 12)}`],
  ["Self-learning", "A failure nobody could explain becomes work", "selflearning_query_log · selflearning_verify", "two open questions, asked again after one approval: Meko's own rating rose from mid to high for one, from low to mid for the other. After three later approvals neither rose, and after the last one the first fell back to mid"],
  ["Decision trace", "Why an agent was told not to run the tests again", "REST …/decision-trace", `message ${site.trace.message}`],
  ["Withdrawal", "A cause that stops failing is taken back", "REST DELETE /promoted-memories/{id}", "asked again: gone"],
];

const again = site.versions.filter((v) => v.what === "withdrawn").length;
const day = (at: string) => new Date(at).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", timeZone: "UTC" });

export default function Numbers() {
  const { sameTicket } = site;
  return (
    <>
      <Top />
      <main className="numbers">
        <h1>The numbers, losses included</h1>
        <p className="lead">
          The front page shows the short version. These are the main tables behind it: what was measured, and where Shrug or Meko lost. The
          rest is in <a href={`${REPO}/blob/main/bench/RESULTS.md`}>the results file</a>. All of it was recorded on real runs, and the logs are
          in the repository.
        </p>
        <p>
          <b>One model alone can find such a cause.</b> Told to look for it, a model named it in 9 of 9 tries. Nobody told the agents on the
          map to look, and none of the seven that met failures and finished named it. That is the gap the pool fills: nobody has to decide to look.
        </p>
        <Benchmarks />
        <Excuse />

        <section id="branch">
          <h2>A notes file is as old as its branch</h2>
          <p>
            We gave agents a branch that was cut before the team knew something: once the proven cause, once a changed decision (a helper no
            longer returns <code>None</code>, it raises <code>NotFrozenError</code>).
          </p>
          <div className="scroll">
            <table>
              <thead>
                <tr><th>Where the team&rsquo;s knowledge is</th><th>Names the known cause and shows it with a command</th><th>New code follows the changed decision</th></tr>
              </thead>
              <tbody>
                <tr><th scope="row">A notes file in git</th><td>0 of 2: the file was not on that branch yet</td><td>0 of 2: both coded the old rule</td></tr>
                <tr className="ours"><th scope="row">Meko</th><td>2 of 2</td><td>2 of 2</td></tr>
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

        <section id="sessions">
          <h2>One ticket, five sessions</h2>
          <p>Same tool (Cursor), same ticket. A run of <code>shrug check</code> replays the test six more times; that is not counted as a test run.</p>
          <div className="scroll">
            <table>
              <thead>
                <tr><th>Session</th><th>Test runs</th><th>Plain re-runs</th><th>Tokens</th><th>Named the cause</th><th>Showed it with a command</th></tr>
              </thead>
              <tbody>
                {sameTicket.map((o) => (
                  <tr key={o.session} className={o.meko ? "ours" : ""}>
                    <th scope="row">{o.meko ? "with Meko" : "without Meko"}</th>
                    <td>{o.runs}</td>
                    <td>{o.reruns}</td>
                    <td>{(o.tokens / 1e6).toFixed(2)} million</td>
                    <td>{o.named ? "yes" : "no"}</td>
                    <td>{o.checked ? "yes" : "no"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="note">
            Most of those tokens are the same context read again. On a second, smaller ticket there was no clear saving. In one session with Meko
            a review agent found a break of the team&rsquo;s testing rules; it was sent back and fixed.{" "}
            <a href={`${REPO}/blob/main/evidence/p1b/before-after.md`}>Every session</a>
          </p>
        </section>

        <section id="records">
          <h2>One real record for each part of Meko</h2>
          <p>The ids are from our datapack on Meko Cloud.</p>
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
          <h3>The run table, in SQL</h3>
          <p>
            Every count behind a suspect exists twice: in Python, and in this query on YugabyteDB, over a run table that{" "}
            <code>shrug rebuild</code> fills from Meko&rsquo;s records. The second count paid for itself: once the two
            differed at one condition, and the error was in our Python. Now they agree on all 192.{" "}
            <a href={`${REPO}/blob/main/evidence/p1b/rebuild-yugabytedb.log`}>The log of that evening</a>
          </p>
          <details className="sql">
            <summary>The query</summary>
            <pre className="trace">{site.sql}</pre>
          </details>
          <p className="note">
            The table is optional and ran in our own container. It is not Meko&rsquo;s own Postgres: Meko Cloud offers our key {site.tools} tools,
            and none of them is for a database. <a href={`${REPO}/blob/main/evidence/p4b/meko-tools.json`}>The list</a>
          </p>
          <h3>One case, {site.versions.length} versions</h3>
          <p>
            Each time the cause was proven, approved or withdrawn, the whole case file went into Meko as a new version. The entry names the hash of
            its version, so the file can be checked. <a href={CASE_FILE}>The newest one, straight from Meko</a>
          </p>
          <ol className="versions">
            {site.versions.map((v) => (
              <li key={v.version} className={v.what}>
                <b>{v.what}</b>
                <span>{day(v.at)}</span>
                <code>{v.hash.slice(0, 12)}</code>
              </li>
            ))}
          </ol>
          <p className="note">
            Withdrawn and approved again {again} times, always by our script: to show a withdrawal or repeat a scene, and the last time so
            that the entry itself says who approved it.
          </p>
          <h3>How long an answer takes</h3>
          <p>
            Shrug asked Meko {site.times.answers.answers} times in agents&rsquo; sessions, right after a failed run. {site.times.answers.named_the_cause} times
            it named the cause: half of those took {site.times.answers.median_seconds} seconds or less, the slowest {site.times.answers.slowest_seconds}. {site.times.answers.too_late.length} times
            it gave up at its limit, 3 seconds and later 5, and the agent&rsquo;s own test run was not held up any longer.{" "}
            <a href={`${REPO}/blob/main/evidence/p4b/answer-times.json`}>The counts</a>
          </p>
        </section>

        <section id="limits">
          <h2>Limits</h2>
          <p>These are about the numbers above. <a href={`${REPO}#honest-limits-10`}>All ten limits</a> are in the README.</p>
          <ul>
            <li>Sharing the runs is the main gain. Sorting by cause rather than by test name is a smaller one.</li>
            <li>One agent that makes as many runs itself, and applies the same rule, does as well as the pool. The pool&rsquo;s point is that nobody has to decide to look.</li>
            <li>A strong model that is told to look finds an order cause like this one cheaply. Shrug&rsquo;s gain is that the next agent does not have to look.</li>
            <li>The <code>freezegun</code> failures need a shuffled order or two files named together. In its own order the suite passes. The rule was developed on this project.</li>
            <li>The cause proven here is a fault in tests, not in the product, so we say &ldquo;cause&rdquo;, not &ldquo;bug&rdquo;.</li>
            <li><code>shrug excuse</code> is not a safety gate: in our test, 7 of its 15 verdicts on changes written as breaks said “not yours” (3 of the 7 about a change that was a mistake in our own list).</li>
            <li>In 3 of the 9 sessions with a known cause, Shrug&rsquo;s own answer came too late, and the agent found the cause by searching Meko itself.</li>
            <li><code>shrug excuse</code> says “not yours” after 20 runs with your change and without the known cause, none of them failing. A break that shows in fewer than 14% of runs can slip through those (95% confidence).</li>
            <li>The approval in this demo was given by a script and is labelled &ldquo;simulated&rdquo;, in the entry and in the file. In real use a maintainer approves.</li>
          </ul>
        </section>
      </main>
      <footer>
        <p><a href={REPO}>Code and logs</a>, Apache-2.0.</p>
      </footer>
    </>
  );
}
