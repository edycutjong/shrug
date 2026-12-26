import type { Metadata } from "next";
import Link from "next/link";

import { Person } from "../components/Person";
import { Top } from "../components/Top";

export const metadata: Metadata = { title: "No such page | Shrug" };

export default function NotFound() {
  return (
    <>
      <Top />
      <main className="case lost">
        <Person knows={false} paper="var(--bg)" />
        <h1>No such page.</h1>
        <p className="lead">
          This address leads nowhere, and we can prove it: 404. The experiment is on <Link href="/">the front page</Link>, and{" "}
          <Link href="/case/1">the case</Link> shows how one failure got its cause.
        </p>
      </main>
    </>
  );
}
