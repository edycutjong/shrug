import { sharedCauses } from "../../../lib/meko";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    return Response.json({ ok: true, where: "Meko Cloud", ...(await sharedCauses()) });
  } catch {
    // no detail: an error text could carry something about the account
    return Response.json({ ok: false }, { status: 503, headers: { "Cache-Control": "no-store" } });
  }
}
