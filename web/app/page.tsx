import { readFileSync } from "node:fs";
import path from "node:path";
import { parse, tally } from "../lib/runs";

const FILE = "tests/test_utils.py";

export default function Page() {
  const runs = parse(readFileSync(path.join(process.cwd(), "../data/runs/freezegun-script.jsonl"), "utf8"));
  const t = tally(runs, FILE);
  return (
    <main>
      <h1>Your coding agents shrug at failing tests.</h1>
      <p>
        One test fails, the agent says &ldquo;unrelated to my change&rdquo;, runs it again and moves on. Shrug will
        keep those shrugs in one shared memory until they point at a cause, and hand the next agent a command that proves it.
      </p>
      <p className="count">
        {t.runs} runs of one real test suite, in {t.runs} orders: {t.failures} failures in {t.tests} different tests. All{" "}
        {t.after} came after <code>{FILE}</code> had run. Before it had run: {t.before} failures in {t.chances} chances.
      </p>
      <p className="muted">
        These runs of <a href="https://github.com/spulec/freezegun">freezegun</a> were made by a script. This page is a first
        version, in progress.
      </p>
    </main>
  );
}
