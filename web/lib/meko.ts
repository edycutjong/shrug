import { createHash } from "node:crypto";
import { unstable_cache } from "next/cache";

// Fixed reads on one fixed datapack. Nothing from a request reaches Meko: a case number only picks from what came back.
// The answers are kept for six hours in the data cache, so Meko is asked a few times a day at most.
const API = "https://api.mekodata.ai/api/v1";
const DATAPACK = "24f696fa-3e7e-463d-a588-2571b7fde5a2";
const HEAD = /\[shrug cause\/1\] case (\d+) · key (\w+) · proof ([0-9a-f]{64})/;
const SIX_HOURS = 6 * 60 * 60;
const BUILD = process.env.VERCEL_DEPLOYMENT_ID ?? "local";

async function ask(path: string): Promise<Record<string, unknown>> {
  const key = process.env.MEKO_API_KEY;
  if (!key) throw new Error("no key on this server");
  const answer = await fetch(API + path, {
    headers: { Authorization: `Bearer ${key}`, Accept: "application/json", "User-Agent": "shrug-web/0.1" },
    signal: AbortSignal.timeout(6000),
    cache: "no-store",
  });
  if (!answer.ok) throw new Error(`Meko answered ${answer.status}`);
  const body = (await answer.json()) as { data?: Record<string, unknown> };
  return body.data ?? body;
}

/** The causes the team approved, as they stand in Meko's shared memory. */
export const sharedCauses = unstable_cache(
  async () => {
    const got = await ask(`/promoted-memories?datapack_id=${DATAPACK}&page=1&page_size=100`);
    const rows = got.promoted_memories as { id: string; data?: string }[] | undefined;
    if (!rows) throw new Error("Meko answered in a shape we don't know");
    const causes = rows.filter((r) => HEAD.test(r.data ?? "")).slice(0, 3);
    return {
      readAt: new Date().toISOString(),
      causes: causes.map((r) => ({ id: r.id, text: (r.data ?? "").slice(0, 1500) })),
    };
  },
  ["meko-shared-causes", BUILD],
  { revalidate: SIX_HOURS },
);

/** The bytes are what the shared entry names: a file with another hash is refused. */
export function checked(base64: string, proof: string): string {
  const bytes = Buffer.from(base64, "base64");
  const hash = createHash("sha256").update(bytes).digest("hex");
  if (hash !== proof) throw new Error("the file does not match the hash in the shared entry");
  return bytes.toString("utf-8");
}

/** The case file behind a shared cause, from Meko's artifacts, checked against the hash in the entry. */
export const caseFile = unstable_cache(
  async (number: string) => {
    const { causes } = await sharedCauses();
    const proof = causes.map((c) => HEAD.exec(c.text)).find((m) => m?.[1] === number)?.[3];
    if (!proof) return null;
    const got = await ask(`/datapacks/${DATAPACK}/artifacts/${proof}`);
    return { proof, text: checked(String(got.content_base64 ?? ""), proof) };
  },
  ["meko-case-file", BUILD],
  { revalidate: SIX_HOURS },
);
