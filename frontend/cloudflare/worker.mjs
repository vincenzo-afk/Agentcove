// What visitors reach. Files of the website are here and never get as far as this code; everything else is asked of the
// server behind it (env.SERVER, see infra/render), and what is the same for everybody is kept near the visitor.

/** Pages that show what somebody has just changed, or that belong to one person. */
const OWN = /^\/(api|u|p|published|account|pair|moderate|v1|mcp)(\/|$)/;
/** Lists of the API that are the same for everybody. */
const SAME = /^\/v1\/(catalogue\/(categories|resources|highlights|changes|suggest)|intel\/(?!account|submit|moderation)|arena)(\/|$)/;

function ask(request, env, visitor) {
  const from = new URL(request.url);
  const headers = new Headers(request.headers);
  for (const name of [...headers.keys()]) if (/^(cf-|x-forwarded-|x-real-ip$|x-agentcove-(site|visitor)$)/.test(name)) headers.delete(name);
  if (!from.pathname.startsWith("/api/")) headers.delete("cookie"); // only there are cookies read
  headers.set("X-Agentcove-Visitor", visitor); // the server believes it because of the secret beside it
  headers.set("X-Agentcove-Site", env.OAN_SITE_SECRET);
  // Next.js answers one address in two ways: as a page, or as the part that changes. The second has _rsc in its address.
  const clear = !headers.has("rsc") || from.searchParams.has("_rsc");
  const same = request.method === "GET" && clear && !headers.has("authorization") && !headers.has("x-clerk-token") && !headers.has("range") &&
    (SAME.test(from.pathname) || !OWN.test(from.pathname));
  return fetch(new URL(from.pathname + from.search, env.SERVER).href, {
    method: request.method,
    headers,
    body: request.body,
    redirect: "manual",
    ...(same ? { cf: { cacheEverything: true, cacheTtlByStatus: { "200-299": 300, "300-308": 60, "404": 60, "400-403": 0, "405-599": 0 } } } : {}),
  });
}

const waking = (request) =>
  (request.headers.get("accept") || "").includes("text/html")
    ? new Response(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="refresh" content="8"><title>Agentcove</title>' +
          "<style>body{display:grid;place-content:center;min-height:100vh;margin:0;font:18px system-ui;background:#fff;color:#000;text-align:center}@media(prefers-color-scheme:dark){body{background:#000;color:#fff}}</style>" +
          "<p><strong>Agentcove is waking up.</strong><p>This page opens by itself in a moment.</html>",
        { status: 503, headers: { "Content-Type": "text/html; charset=utf-8", "Retry-After": "30", "Cache-Control": "no-store" } },
      )
    : Response.json({ detail: "Agentcove is waking up. Try again in a minute." }, { status: 503, headers: { "Retry-After": "30", "Cache-Control": "no-store" } });

export default {
  async fetch(request, env) {
    try {
      const answer = await ask(request, env, request.headers.get("CF-Connecting-IP") || "unknown");
      return answer.status === 502 || answer.status === 504 ? waking(request) : answer;
    } catch (error) {
      console.error("the server did not answer:", String(error));
      return waking(request);
    }
  },

  /** Keeps the server awake, which its free host puts to sleep after 15 quiet minutes, and every half hour lets it do what is due. */
  async scheduled(event, env) {
    const due = env.CRON_SECRET && new Date(event.scheduledTime).getUTCMinutes() % 30 === 0;
    const answer = await ask(
      new Request(`https://agentcove/${due ? "v1/internal/run-due" : "well"}?${event.scheduledTime}`, { headers: due ? { Authorization: `Bearer ${env.CRON_SECRET}` } : {} }),
      env, "timer");
    if (answer.status >= 400) console.error("timer:", answer.status);
    await answer.body?.cancel();
  },
};
