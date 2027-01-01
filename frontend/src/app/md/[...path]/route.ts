import { markdown } from "@/lib/markdown";

/** Behind /r/<slug>.md and /explore/<section>.md, see next.config.js. */
export async function GET(request: Request, { params }: { params: Promise<{ path: string[] }> }) {
  const asked = new URL(request.url).searchParams;
  const query = Object.fromEntries([...new Set(asked.keys())].map((k) => [k, asked.getAll(k)]));
  const q = asked.get("q");
  const body = await markdown((await params).path, { ...query, ...(q ? { q: q.slice(0, 300) } : {}) });
  const headers = { "Content-Type": "text/markdown; charset=utf-8", "X-Robots-Tag": "noindex" };
  if (body === undefined) return new Response("Fyndagent could not answer just now. Try again in a minute.\n", { status: 503, headers: { ...headers, "Retry-After": "30", "Cache-Control": "no-store" } });
  if (body === null) return new Response("There is no such page. Search at /explore.md?q=…\n", { status: 404, headers });
  return new Response(body, { headers: { ...headers, "Cache-Control": "public, max-age=300", "Access-Control-Allow-Origin": "*" } });
}
