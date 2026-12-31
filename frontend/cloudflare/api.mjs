// The way to the API, which runs on another host (env.API_URL, see render.yaml).

export const outside = globalThis.fetch;
export const isApi = (path) => path === "/mcp" || path === "/v1" || path.startsWith("/v1/");
/** Lists that are the same for everybody. A copy near the visitor spares the small server behind it. */
const SAME = /^\/v1\/(catalogue\/(categories|resources|highlights|changes|suggest)|intel\/(?!account|submit|moderation)|arena)(\/|$)/;
const KEEP = 300;

/** `visitor`: who asks, or null when it is one of our own pages. The API believes it because of the secret beside it. */
export function askApi(env, request, visitor) {
  const from = new URL(request.url);
  const headers = new Headers(request.headers);
  if (visitor !== null || !env.OAN_SITE_SECRET || headers.get("X-Agentcove-Site") !== env.OAN_SITE_SECRET) {
    // What a visitor sends under these names never gets through.
    headers.delete("X-Agentcove-Visitor");
    headers.delete("X-Agentcove-Site");
    if (env.OAN_SITE_SECRET) {
      headers.set("X-Agentcove-Visitor", visitor ?? "website");
      headers.set("X-Agentcove-Site", env.OAN_SITE_SECRET);
    }
  }
  // The API reads no cookies: they are for the website only.
  for (const name of ["host", "cf-connecting-ip", "x-forwarded-for", "x-real-ip", "cookie"]) headers.delete(name);
  const read = request.method === "GET" || request.method === "HEAD";
  const same = request.method === "GET" && SAME.test(from.pathname) && !headers.has("authorization") && !headers.has("x-clerk-token");
  return outside(new URL(from.pathname + from.search, env.API_URL).href, {
    method: request.method,
    headers,
    body: read ? undefined : request.body,
    redirect: "manual",
    signal: request.signal,
    ...(read ? {} : { duplex: "half" }),
    ...(same ? { cf: { cacheEverything: true, cacheTtlByStatus: { "200-299": KEEP, "404": 60, "300-399": 0, "400-403": 0, "405-599": 0 } } } : {}),
  }).then(
    (answer) => (answer.status === 502 || answer.status === 504 ? waking() : answer),
    (error) => {
      console.error("the API did not answer:", String(error));
      return waking();
    },
  );
}

const waking = () =>
  Response.json({ detail: "Agentcove is starting. Try again in a minute." }, { status: 503, headers: { "Retry-After": "30", "Cache-Control": "no-store" } });
