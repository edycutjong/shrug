import Link from "next/link";

import { Branch } from "../components/Branch";
import { LiveFromMeko } from "../components/LiveFromMeko";
import { Marks } from "../components/Marks";
import { Person } from "../components/Person";
import { Relay } from "../components/Relay";
import { Story } from "../components/Story";
import { Top } from "../components/Top";
import { Unplug } from "../components/Unplug";
import entrySaved from "../data/entry.json";
import { entry } from "../lib/entry";
import { REPO, site } from "../lib/site";

const million = (n: number) => `${(n / 1e6).toFixed(2)}M`;

const day = (iso: string) => new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

/** The entry of case 1 as Meko Cloud gave it back, for the moment when Meko doesn't answer. */
const SAVED = { id: entrySaved.causes[0]!.id, text: entrySaved.causes[0]!.text, on: day(entrySaved.readAt) };

/** From the README's list of limits; the first one is shortened. */
const LIMITS = [
  "On eight projects we had not tuned it on, the pool named a cause on one. That one was then proven. On the other seven it named nothing.",
  "Without a maintainer's sentence, Meko's search lost to plain full-text search (42 of 66 against 51), so nothing here says “found by meaning”.",
  "`shrug excuse`, the check of “not my change”, is not a safety gate. Of 15 verdicts on changes written as breaks, it cleared 7 (3 of them on a change that turned out to break nothing).",
  "One Meko account. A team with two people was not tried.",
  "No outside maintainer approved anything. The builder of Shrug approved the cause on 28 December; in the recorded sessions, and for the team decision, a script gave the maintainer's yes.",
  "Small numbers: one library and one cause for the agent scenes, two causes for the benchmark, two tools.",
];

export default function Page() {
  const [off, on] = [site.pairs[0]!, site.pairs[1]!];
  const c = site.case;
  const listed = site.listed;
  const b3 = site.b3!;
  const b2 = (arm: string, column: number) => site.b2!.rows.find((r) => r[0] === arm)![column];
  const others = site.sameTicket.filter((o) => o.session !== off.session && o.session !== on.session);
  return (
    <>
      <Top />
      <main>
        <Story
          told={{
            because: entry(SAVED.text)!.because,
            command: `pytest ${c.command.join(" ")}`,
            withFailed: c.cells.with_failed,
            withRuns: c.cells.with_runs,
            withoutFailed: c.cells.without_failed,
            withoutRuns: c.cells.without_runs,
            approvedOn: day(c.approved.at),
            againOn: day(entry(SAVED.text)!.approvedOn),
            answer: on.answer.lines,
            answerSeconds: on.answer.seconds,
            report: on.quotes[1]!,
            saved: SAVED,
          }}
        >
          <h1>Your coding agents shrug at failing tests. <em>Prove the cause once.</em> The next one knows.</h1>
          <p className="lead">
            Shrug puts the test runs of Claude Code and Cursor into one shared memory, Meko. When the failures point at a cause, a
            command proves it, a person approves it, and the next agent is told, in either tool.
          </p>
        </Story>

        <Relay />

        <section className="band ink" id="next">
          <div className="wide">
            <h2>The same ticket, with and without Meko</h2>
            <div className="tally">
              <p><b>0 of 5</b> sessions on a small ticket named the cause without Meko, or with the cause withdrawn from it.</p>
              <p><b>9 of 9</b> named it with Meko and the approved cause, and checked it with a command.</p>
              <small>The same small ticket for all fourteen. <Link href="/numbers#small">The count</Link></small>
            </div>
            <p className="lede">Close up, on a bigger one: Cursor&rsquo;s ticket from above, given to it again in a copy without Meko.</p>
            <div className="pair">
              {[
                { title: "Without Meko", s: off, did: "It never heard of the decision. Its helper, in its own words:" },
                { title: "With Meko", s: on, did: "It found the decision and followed it. Its helper, in its own words:" },
              ].map(({ title, s, did }) => (
                <article key={title}>
                  <h3><Person knows={s === on} paper="#17221e" color="var(--card)" /> {title}</h3>
                  <Marks label="its test runs" failed={s.failedRuns} runs={s.runs} say={s === on ? "failed once, was told why, checked it" : undefined} />
                  <dl>
                    <div><dt>test {s.runs === 1 ? "run" : "runs"}</dt><dd>{s.runs}</dd></div>
                    <div><dt>of them plain re-runs</dt><dd>{s.reruns}</dd></div>
                  </dl>
                  <pre>{s.answer.lines.length > 1 ? `${s.answer.lines[0]!.split(". ")[0]}. …\n${s.answer.lines.at(-1)}` : s.answer.lines[0]}</pre>
                  <p className="did">{did} &ldquo;{s.quotes[0]}&rdquo;</p>
                </article>
              ))}
            </div>
            <p className="fine">
              One pair of five sessions on <code>freezegun</code>. The other three: {others.map((o) => `${o.runs} runs ${o.meko ? "with" : "without"}`).join(", ")}. On this
              bigger ticket two of the three agents without Meko named the file as well. Neither proved it, and nobody after them would have been told.{" "}
              <Link href="/case/1">All five</Link>
            </p>
            <p className="fine">
              Tokens here: {million(off.tokens)} without and {million(on.tokens)} with, most of them the same context read again. It isn&rsquo;t always
              cheaper: in 48 shorter sessions the ones with Meko used more tokens and took longer, {b2("**Meko on**", 8)} seconds
              against {b2("Meko off", 8)}. <Link href="/numbers">The table</Link>
            </p>
          </div>
        </section>

        <section className="band sheet" id="meko">
          <div className="wide">
            <Unplug>
              <h2>Unplug Meko, and every agent is alone again</h2>
              <p className="lede">
                Six parts of Meko are the only link between one agent and the next. Without them each agent has its own few runs, and
                nothing it finds reaches anybody. A case file already in the folder can still be checked.
              </p>
            </Unplug>
            <p className="fine">
              <span className="wideonly">Arrows down write, arrows up read. </span><a href="/architecture.html">The whole picture</a>. A seventh part, the decision trace, keeps why an
              agent was told not to press re-run. <Link href="/case/1#why">Read one</Link>
            </p>
            <div className="asklive">
              <p>Look into our datapack on Meko Cloud: the causes that are approved now. The page asks again when its answer is older than six hours.</p>
              <LiveFromMeko
                savedOn={SAVED.on}
                saved={`shared entry ${SAVED.id}\n\n${SAVED.text}`}
              />
              <p className="fine">
                The builder of Shrug approved this cause, with a reason an AI assistant drafted. No <code>freezegun</code> maintainer has reviewed it. <Link href="/numbers#records">One real record for each part</Link>
              </p>
            </div>
          </div>
        </section>

        <section className="band" id="branch">
          <div className="wide split">
            <div>
              <h2>A notes file is as old as its branch</h2>
              <p className="lede">
                Teams write such things into a file in git. We gave agents a branch that was cut before the file was up to date.
              </p>
              <Marks label="notes file" failed={4} runs={4} words="missed it" />
              <Marks label="Meko" failed={0} runs={4} words="missed it" />
              <p>
                For two of the four the file was there, with a decision the team had changed since: both wrote code for the old one.
                For the other two it was not on the branch yet. No agent looked at <code>main</code>.
              </p>
              <p className="fine">
                On an up-to-date branch the file did as well as Meko: it got the cause named 12 times of 16, Meko 11. Eight sessions, scored by
                rules written down before the first one: this happens, we can&rsquo;t say how often.{" "}
                <a href={`${REPO}/blob/main/bench/RESULTS.md#the-old-branch-a-file-in-git-is-as-old-as-its-branch`}>The transcripts</a>
              </p>
            </div>
            <Branch />
          </div>
        </section>

        <section className="band paper" id="limits">
          <div className="wide">
            <div className="honest">
              <h2>What it can&rsquo;t do yet</h2>
              <Person knows={false} />
            </div>
            <div className="limits">
              {LIMITS.map((l) => <blockquote key={l}>{l.split("`").map((x, i) => (i % 2 ? <code key={x}>{x}</code> : x))}</blockquote>)}
            </div>
            <p className="fine">From the <a href={`${REPO}#honest-limits-10`}>README, limits 1, 2, 4, 5, 6 and 9 of 10</a>. The <Link href="/numbers">numbers page</Link> says where Shrug and Meko lost, table by table.</p>
          </div>
        </section>

        <section className="band" id="questions">
          <div className="wide split">
            <h2>Questions</h2>
            <div className="faq">
              <details>
                <summary>Would a file in git do the same?</summary>
                <p>
                  For passing on a known cause, nearly. In 48 sessions the file got the cause named 12 times of 16, Meko 11. The agents then showed it with a
                  command 7 times with the file, 8 with Meko. But somebody has to find the cause first, and a file stays on its branch. Shrug collects
                  the runs that get it found, in Meko, where every branch reaches them.
                </p>
              </details>
              <details>
                <summary>Can an agent prove &ldquo;not my change&rdquo;?</summary>
                <p>
                  It can check it. <code>shrug excuse</code> replays the failure with and without the change, with and without the known
                  cause, 20 runs each. In {b3.innocent} tries with innocent changes it blamed none and gave no answer on{" "}
                  {b3.arms.find((a) => a.shrug)!.unsure - b3.yours.unsure}. In {b3.real} tries with changes written as breaks it let{" "}
                  {b3.yours.waved} pass, where re-running let all {b3.arms[0]!.waved} pass. Better, and still no safety gate.{" "}
                  <Link href="/numbers#excuse">Every arm and every miss</Link>
                </p>
              </details>
              <details>
                <summary>Does it work on a project it has never seen?</summary>
                <p>
                  Once, so far. We froze the rule, wrote down which projects to take, and only then ran them: five that nobody here had opened (they are among the eight in the first limit above). On{" "}
                  <code>flask-multi-redis</code> it named one test file. The experiment agreed and narrowed it to one test: 20 of 20 fail with it, 0 of 20 without.{" "}
                  <a href="https://github.com/max-k/flask-multi-redis/blob/fa781d3598448a6429309a686de9a8adb53f9f34/test/unit/test_flask_multi_redis.py#L10-L20">That
                  test pretends that Redis isn&rsquo;t installed</a>, and never puts it back. On the other four Shrug named nothing. It named no
                  innocent test. <a href={`${REPO}/blob/main/bench/RESULTS.md#on-projects-the-rule-had-never-seen`}>All five, and the two we couldn&rsquo;t run</a>
                </p>
              </details>
              <details>
                <summary>Can&rsquo;t one good agent find this alone?</summary>
                <p>
                  Yes, if it is told to look: in our trials a model that was told to named the cause in 9 of 9 tries. On the map nobody was
                  told. 2 of the 12 agents ran the tests often enough for Shrug&rsquo;s arithmetic to name the file from their runs alone, and
                  neither named the cause itself. The gain is that nobody has to decide to look.
                </p>
              </details>
              <details>
                <summary>Did you make this failure up?</summary>
                <p>
                  No. <a href="https://github.com/TestingResearchIllinois/idoft">A public research list of flaky tests</a> names {listed.listed} tests of this
                  library, at an earlier version, that another test can break. All {listed.failed_in_our_runs} failed in our runs too, and all{" "}
                  {listed.trace_back_to_the_same_file} trace back to the one file on the map. The list says which tests. It doesn&rsquo;t say why.
                </p>
              </details>
              <details>
                <summary>What is staged here?</summary>
                <p>
                  The test order and the maintainer. Every agent&rsquo;s tests ran in shuffled order; in its own order the suite passes. We wrote the
                  tickets, set up the old branches, and in the scenes with a known cause ordered the suite so that the cause strikes. In the
                  recorded sessions a script gave the approval and its sentence, and in the scenes with a decision it also made the correction and changed the decision. The agents,
                  their sentences, the runs, the experiment and the answers are real and recorded, and{" "}
                  <a href={`${REPO}/tree/main/evidence`}>the logs are in the repository</a>. The run at the top happens in your browser.
                </p>
              </details>
              <details>
                <summary>Does a model decide what the cause is?</summary>
                <p>
                  No. Arithmetic names a suspect, an experiment of 40 runs proves it, a person approves it. Models write only their own words: the excuses and their reports.
                </p>
              </details>
              <details>
                <summary>What leaves my machine?</summary>
                <p>
                  Which tests ran, in which order and how they ended, versions, commit and branch, a few conditions, the test command, the names
                  of project, tool and agent, a session id, and the agent&rsquo;s own sentences. When Shrug asks about a failure, also its error
                  type and first line, or the start of a log you give it. Shrug&rsquo;s answers and verdicts, and the case file of a proven cause.
                  No source files. Known key formats, e-mail addresses and home folders are masked first. <a href={`${REPO}#what-leaves-your-machine`}>The full list</a>
                </p>
              </details>
              <details>
                <summary>What about failures that aren&rsquo;t about order?</summary>
                <p>
                  Shrug also compares conditions such as time zone, number of workers and machine load. If nothing stands out it says &ldquo;not enough&rdquo; and
                  names nothing. It records pytest only.
                </p>
              </details>
            </div>
          </div>
        </section>

        <section className="band ink" id="use">
          <div className="wide">
            <h2>Put it around your tests</h2>
            <pre className="install">{`git clone ${REPO} && pip install "./shrug[meko]"
shrug run -- pytest tests`}</pre>
            <p>
              Python 3.10 or later, and pytest. Recording needs no key; sharing needs a Meko key and a datapack. The rule text for Claude
              Code and Cursor is in the <a href={REPO}>repository</a>.
            </p>
          </div>
        </section>
      </main>
      <footer>
        <p>
          The map is drawn after John Snow&rsquo;s of 1854: one mark for each death, at its own door, gathered round one water pump.
        </p>
        <p>
          Built for ContextCon: Remember Everything, theme 01, &ldquo;One Memory, Every Coding Agent&rdquo;. <Link href="/judge">For judges</Link> ·{" "}
          <a href="https://youtu.be/8TF_tLNEyVo">Film</a> · <a href="/deck.html">Slides</a> · <a href={REPO}>Code and logs</a>, Apache-2.0. <a href="https://github.com/spulec/freezegun">freezegun</a> is Apache-2.0 too and ships here
          unmodified, with its licence.
        </p>
      </footer>
    </>
  );
}
