import Link from "next/link";

import { REPO } from "../lib/site";

export function Top() {
  return (
    <header className="top">
      <p className="mark">
        <Link href="/"><span aria-hidden="true">¯\_(ツ)_/¯</span> Shrug</Link>
      </p>
      <nav aria-label="Pages">
        <Link href="/case/1">The case</Link>
        <Link href="/numbers">Numbers</Link>
        <a href="/deck.html">Slides</a>
        <a href={REPO}>Code</a>
      </nav>
    </header>
  );
}
