import { caseFile } from "../../../../lib/meko";

export const dynamic = "force-dynamic";

/** `curl …/api/case/1` gives a stranger without a key the team's case file out of Meko, ready for `shrug check 1`. */
export async function GET(_: Request, { params }: { params: Promise<{ number: string }> }) {
  const { number } = await params;
  try {
    const file = /^\d{1,4}$/.test(number) ? await caseFile(number) : null;
    if (!file) return Response.json({ error: `no approved case ${/^\d{1,4}$/.test(number) ? number : "with that name"}` }, { status: 404 });
    return new Response(file.text, {
      headers: { "Content-Type": "application/json; charset=utf-8", "X-Proof-Sha256": file.proof },
    });
  } catch {
    return Response.json({ error: "Meko didn't answer" }, { status: 503, headers: { "Cache-Control": "no-store" } });
  }
}
