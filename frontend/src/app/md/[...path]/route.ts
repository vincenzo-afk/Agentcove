import { markdown } from "@/lib/markdown";

/** Behind /r/<slug>.md and /explore/<section>.md, see next.config.js. */
export async function GET(request: Request, { params }: { params: Promise<{ path: string[] }> }) {
  const query: Record<string, string[]> = {};
  const url = new URL(request.url);
  for (const k of url.searchParams.keys()) query[k] = url.searchParams.getAll(k);
  const body = await markdown((await params).path, { ...query, ...(query.q ? { q: query.q[0].slice(0, 300) } : {}) });
  const headers = { "Content-Type": "text/markdown; charset=utf-8", "X-Robots-Tag": "noindex" };
  if (body === undefined) return new Response("Fyndagent could not answer just now. Try again in a minute.\n", { status: 503, headers: { ...headers, "Retry-After": "30", "Cache-Control": "no-store" } });
  if (body === null) return new Response("There is no such page. Search at /explore.md?q=…\n", { status: 404, headers });
  return new Response(body, { headers: { ...headers, "Cache-Control": "public, max-age=300", "Access-Control-Allow-Origin": "*" } });
}
