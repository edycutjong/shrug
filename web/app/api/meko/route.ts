import { unstable_cache } from "next/cache";

// One fixed read on one fixed datapack: the list of shared causes. Nothing from the request is used.
// The answer is kept for six hours in the data cache, so Meko is asked at most four times a day.
const API = "https://api.mekodata.ai/api/v1";
const DATAPACK = "24f696fa-3e7e-463d-a588-2571b7fde5a2";
const HEAD = /\[shrug cause\/1\] case (\d+) · key (\w+) · proof (\w+)/;
const SIX_HOURS = 6 * 60 * 60;

export const dynamic = "force-dynamic";

type Row = { id: string; data?: string };

const read = unstable_cache(
  async () => {
    const key = process.env.MEKO_API_KEY;
    if (!key) throw new Error("no key on this server");
    const answer = await fetch(`${API}/promoted-memories?datapack_id=${DATAPACK}&page=1&page_size=100`, {
      headers: { Authorization: `Bearer ${key}`, Accept: "application/json", "User-Agent": "shrug-web/0.1" },
      signal: AbortSignal.timeout(6000),
      cache: "no-store",
    });
    if (!answer.ok) throw new Error(`Meko answered ${answer.status}`);
    const body = (await answer.json()) as { data?: { promoted_memories?: Row[] }; promoted_memories?: Row[] };
    const rows = (body.data ?? body).promoted_memories;
    if (!rows) throw new Error("Meko answered in a shape we don't know");
    const causes = rows.filter((r) => HEAD.test(r.data ?? "")).slice(0, 3);
    return {
      readAt: new Date().toISOString(),
      causes: causes.map((r) => ({ id: r.id, text: (r.data ?? "").slice(0, 1500) })),
    };
  },
  ["meko-shared-causes", process.env.VERCEL_DEPLOYMENT_ID ?? "local"],
  { revalidate: SIX_HOURS },
);

export async function GET() {
  try {
    return Response.json({ ok: true, where: "Meko Cloud", ...(await read()) });
  } catch {
    // no detail: an error text could carry something about the account
    return Response.json({ ok: false }, { status: 503, headers: { "Cache-Control": "no-store" } });
  }
}
