/** What broke while the server drew a page. Next.js calls this; the API writes it down. */
export async function onRequestError(error: unknown, request: { path: string }, context: { routePath: string }) {
  if (process.env.NODE_ENV !== "production") return;
  const e = error as Error;
  await fetch(`${process.env.API_BASE_URL || "http://localhost:8000/v1"}/crashes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ kind: "page", message: `${e?.name || "Error"}: ${e?.message || e}`.slice(0, 2000), place: context.routePath, path: request.path.split("?")[0] }),
    signal: AbortSignal.timeout(3000),
  }).catch(() => undefined);
}
