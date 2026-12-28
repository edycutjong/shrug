import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

import { Rows } from "../../components/Rows";
import { Top } from "../../components/Top";
import { REPO, site } from "../../lib/site";

export const metadata: Metadata = {
  title: "For judges: three clicks, five criteria · Shrug",
  description: "What to press first, and where the proof for each judging criterion is. No login, no key.",
  alternates: { canonical: "/judge" },
};

const file = (path: string) => `${REPO}/blob/main/${path}`;

export default function Judge() {
  const { cells } = site.case;
  const approved = site.small.find((s) => s.arm.endsWith("approved"))!;
  const others = site.small.filter((s) => s !== approved);
  const sum = (key: "named" | "sessions") => others.reduce((n, s) => n + s[key], 0);

  const criteria: { name: string; weight: string; see: ReactNode; proof: ReactNode }[] = [
    {
      name: "Use of Meko",
      weight: "30%",
      see: <>Seven parts of Meko, each with a job, and the <Link href="/numbers#records">real record</Link> behind it. <Link href="/#meko">Unplug Meko</Link> and every agent is alone again.</>,
      proof: <a href={file("evidence/p1b/README.md")}>The whole story on Meko Cloud, with ids</a>,
    },
    {
      name: "Impact and usefulness",
      weight: "25%",
      see: <>The same small ticket for fourteen sessions: with the approved cause in Meko {approved.named} of {approved.sessions} named it, without it {sum("named")} of {sum("sessions")}. <Link href="/numbers#small">The count</Link></>,
      proof: <a href={file("evidence/p1b/before-after.md")}>Every session</a>,
    },
    {
      name: "Technical execution",
      weight: "20%",
      see: <><a href="/architecture.html">How it fits together</a>. Six stages of checks, from lint to a deployment that is then tested on the live page.</>,
      proof: <a href={`${REPO}/actions/workflows/ci.yml`}>The runs</a>,
    },
    {
      name: "Innovation",
      weight: "15%",
      see: <>The cause comes out of the pooled runs, by arithmetic, and counts only after an experiment: {cells.with_failed} of {cells.with_runs} runs fail with the suspect, {cells.without_failed} of {cells.without_runs} without. <Link href="/#pool">Replay the pile</Link></>,
      proof: <><a href={file("docs/method.md")}>The rule, written down first</a>, and <a href={file("docs/COMPARISON.md")}>the nearest tools</a></>,
    },
    {
      name: "Presentation",
      weight: "10%",
      see: <><a href="https://youtu.be/8TF_tLNEyVo">The film</a>, 3 minutes 18, and <a href="/deck.html">twelve slides</a>.</>,
      proof: <a href={`${REPO}#readme`}>The README</a>,
    },
  ];

  return (
    <>
      <Top />
      <main className="numbers judge">
        <h1>For judges: three clicks</h1>
        <p className="lead">
          Your coding agents shrug at failing tests. Shrug proves the cause once, and the next agent knows. No login and no key for anything
          on this page.
        </p>

        <section id="path">
          <h2>What to press</h2>
          <ol className="path">
            <li>
              <h3><Link href="/#run">Make two tests take 42 years</Link></h3>
              <p>
                One button on the front page. A real test runs in your browser: it passes alone and fails after one other test. Then you are the next
                agent, and Meko says why. The first run loads about 10 MB.
              </p>
            </li>
            <li>
              <h3><Link href="/case/1#why">Read one decision from its trace</Link></h3>
              <p>Why was an agent told not to press re-run? The reason, as Meko kept it, with the ids to look it up.</p>
            </li>
            <li>
              <h3><Link href="/#relay">Follow one decision from tool to tool</Link></h3>
              <p>Claude Code saves it, Cursor finds it in Meko and follows it, and it ends in the main branch. Its number is the same at every stop.</p>
            </li>
          </ol>
        </section>

        <section id="criteria">
          <h2>The five criteria, and where to look</h2>
          <Rows
            head={["Criterion", "Weight", "Look at", "Proof"]}
            rows={criteria.map((c) => ({ key: c.name, cells: [c.name, c.weight, <span key="see">{c.see}</span>, <span key="proof">{c.proof}</span>] }))}
          />
        </section>

        <section id="terminal">
          <h2>In your own terminal</h2>
          <p>
            With Python 3.10 or newer, <a href="https://docs.astral.sh/uv/">uv</a> and git. No key is needed, and nothing about your run is sent. Shrug says which known case your failure looks
            like, and the last line proves it.
          </p>
          <pre className="trace">{`git clone https://github.com/edycutjong/shrug && git clone https://github.com/spulec/freezegun
cd freezegun && git checkout -q 92d61b3 && uv venv && uv pip install ../shrug python-dateutil
mkdir -p .shrug/cases && curl -sSf https://shrug.edycu.dev/api/case/1 -o .shrug/cases/case-1.json
uv run --no-project shrug run -- pytest tests/test_utils.py tests/test_datetimes.py
uv run --no-project shrug check 1 --test tests/test_datetimes.py::test_min_and_max`}</pre>
        </section>

        <section id="not">
          <h2>What it does not show</h2>
          <ul>
            <li>No outside maintainer has approved a cause. The builder of Shrug approved this one on 28 December; in the recorded agent sessions a script gave the yes, marked &ldquo;simulated&rdquo;.</li>
            <li>One Meko account. A team of two people was not tried.</li>
            <li>On an up-to-date branch a notes file in git did at least as well as Meko: 12 of 16 sessions named the cause with the file, 11 with Meko.</li>
            <li>On eight projects it was not tuned on, Shrug named a cause on one, which was then proven. On the other seven it named nothing.</li>
          </ul>
          <p className="note"><Link href="/#limits">The other limits</Link>, and <a href={file("bench/RESULTS.md")}>every result, losses included</a>.</p>
        </section>
      </main>
    </>
  );
}
