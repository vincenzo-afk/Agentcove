// What visitors reach. Files of the website are here and never get as far as this code; everything else is asked of the
// server behind it (env.SERVER, see infra/render), and what is the same for everybody is kept near the visitor.

/** Pages that show what somebody has just changed, or that belong to one person. */
const OWN = /^\/(api|u|p|published|v1|mcp)(\/|$)/;
/** Here somebody signs in, which happens in the browser: the page is the same for everybody, but what may stand behind its "?" is not. */
const DOOR = /^\/(account|pair|moderate)(\/|$)/;
/** Lists of the API that are the same for everybody. */
const SAME = /^\/v1\/(catalogue\/(categories|resources|highlights|changes|suggest)|intel\/(?!account|submit|moderation)|arena)(\/|$)/;

function ask(request, env, visitor) {
  const from = new URL(request.url);
  const headers = new Headers(request.headers);
  for (const name of [...headers.keys()]) if (/^(cf-|x-forwarded-|x-real-ip$|x-(fyndagent|agentcove)-(site|visitor)$)/.test(name)) headers.delete(name);
  if (!from.pathname.startsWith("/api/")) headers.delete("cookie"); // only there are cookies read
  headers.set("X-Fyndagent-Visitor", visitor); // the server believes it because of the secret beside it
  headers.set("X-Fyndagent-Site", env.OAN_SITE_SECRET);
  // A server from before the project was renamed knows these two; needed only while one of the two sides is older.
  headers.set("X-Agentcove-Visitor", visitor);
  headers.set("X-Agentcove-Site", env.OAN_SITE_SECRET);
  // Next.js answers one address in two ways: as a page, or as the part that changes. The second has _rsc in its address.
  const part = headers.has("rsc");
  const clear = part === from.searchParams.has("_rsc");
  const same = request.method === "GET" && clear && !headers.has("authorization") && !headers.has("x-clerk-token") && !headers.has("range") &&
    (SAME.test(from.pathname) || (!OWN.test(from.pathname) && !(DOOR.test(from.pathname) && from.search && !part)));
  // Nothing a single visitor sends may change what the others get: only what belongs to the address goes along, and into the copy's name.
  const parts = ["rsc", "next-router-prefetch", "next-router-segment-prefetch", "next-router-state-tree", "next-url"].map((n) => (part && headers.get(n)) || "");
  if (same) for (const name of [...headers.keys()]) if (!/^(x-fyndagent-|x-agentcove-(site|visitor)$|user-agent$)/.test(name) && !(part && /^(rsc|next-router-.*|next-url)$/.test(name))) headers.delete(name);
  return { same, name: part ? parts.join("|") : "", get: () => fetch(new URL(from.pathname + from.search, env.SERVER).href, {
    method: request.method,
    headers,
    body: request.body,
    redirect: "manual",
    ...(same && !part ? { cf: { cacheEverything: true, cacheTtlByStatus: { "200-299": 60, "300-308": 60, "404": 60, "400-403": 0, "405-599": 0 } } } : {}),
  }) };
}

const NEW = 300_000; // for so long a copy is shown without asking
const KEPT = 86_400; // and for so long in seconds while a newer one is fetched, or while the server is away
const asking = new Set();
const WEEK = 604_800_000;
/** Written by a page that could not reach the API, and by one that broke halfway. Such an answer is not kept. */
const BROKEN = /data-away|data-dgst="(?!BAILOUT|NEXT_)/;

/** Next.js calls every page it makes on request private. The site says itself (next.config.js) which of them are the same for everybody. */
const common = (answer) => /^public/.test(answer.headers.get("vercel-cdn-cache-control") || "");
/** "no-store" would also keep a browser from going back to a page at once. */
const forBrowser = (rule) => (/no-store/.test(rule) ? "private, no-cache" : rule || "no-cache");

/** The page as it was when this version was put online, for the first visitor anywhere. See scripts/snapshots.mjs. */
async function ready(request, env, part) {
  const { pathname, search, origin } = new URL(request.url);
  if (part || search || !env.ASSETS || !(Date.now() - Number(env.TAKEN) < WEEK) || !/^\/[a-z0-9-]*(\/[a-z0-9-]+)?$/.test(pathname) || /^\/(r|v1)\//.test(pathname)) return null;
  const file = await env.ASSETS.fetch(new URL(`/_kept/${pathname.slice(1).replace("/", "~") || "home"}`, origin)).catch(() => null);
  if (file?.status !== 200) return null;
  const out = new Response(file.body, file);
  for (const h of ["etag", "x-robots-tag"]) out.headers.delete(h);
  out.headers.set("Cache-Control", "private, no-cache");
  out.headers.set("X-Copy", "launch");
  return out;
}

/** What is the same for everybody comes from a copy near the visitor, which is renewed behind their back. */
async function near(request, env, ctx, visitor) {
  const { same, name, get } = ask(request, env, visitor);
  if (!same) return get();
  const key = new URL(request.url);
  key.searchParams.set("kept", env.VERSION || "1"); // copies of an older website name files that may be gone
  if (name) key.searchParams.set("part", name);
  const copy = await caches.default.match(key.href);
  const renew = async (shown) => {
    const answer = await get();
    if (answer.status !== 200 || answer.headers.has("set-cookie") || (!common(answer) && /no-store|private/.test(answer.headers.get("cache-control") || ""))) return answer;
    const put = keep(shown ? answer.clone() : answer).catch((e) => console.error("not kept:", String(e)));
    if (!shown) return put;
    ctx.waitUntil(put);
    const out = new Response(answer.body, answer);
    out.headers.set("Cache-Control", forBrowser(answer.headers.get("cache-control")));
    return out;
  };
  const keep = async (answer) => {
    let body = answer.body;
    if (/text\/(html|x-component)/.test(answer.headers.get("content-type") || "")) {
      body = await answer.text(); // fails when the server stopped in the middle
      if (BROKEN.test(body)) return;
    }
    const kept = new Response(body, answer);
    if (typeof body === "string") for (const h of ["content-encoding", "content-length"]) kept.headers.delete(h);
    kept.headers.set("X-Kept-Rule", answer.headers.get("cache-control") || "");
    kept.headers.set("X-Kept-At", String(Date.now()));
    kept.headers.set("Cache-Control", `public, max-age=${KEPT}`);
    kept.headers.delete("vary");
    await caches.default.put(key.href, kept);
  };
  const behind = () => {
    if (asking.has(key.href)) return;
    asking.add(key.href);
    ctx.waitUntil(renew(false).catch(() => {}).finally(() => asking.delete(key.href)));
  };
  if (!copy) {
    const first = await ready(request, env, name);
    if (!first) return renew(true);
    behind();
    return first;
  }
  if (Date.now() - Number(copy.headers.get("x-kept-at")) > NEW) behind();
  const out = new Response(copy.body, copy);
  out.headers.set("Cache-Control", forBrowser(copy.headers.get("x-kept-rule")));
  for (const h of ["x-kept-rule", "x-kept-at", "age", "expires"]) out.headers.delete(h);
  out.headers.set("X-Copy", "1");
  return out;
}

const waking = (request) =>
  (request.headers.get("accept") || "").includes("text/html")
    ? new Response(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="refresh" content="8"><title>Fyndagent</title>' +
          "<style>body{display:grid;place-content:center;min-height:100vh;margin:0;font:18px system-ui;background:#fff;color:#000;text-align:center}@media(prefers-color-scheme:dark){body{background:#000;color:#fff}}</style>" +
          "<p><strong>Fyndagent is waking up.</strong><p>This page opens by itself in a moment.</html>",
        { status: 503, headers: { "Content-Type": "text/html; charset=utf-8", "Retry-After": "30", "Cache-Control": "no-store" } },
      )
    : Response.json({ detail: "Fyndagent is waking up. Try again in a minute." }, { status: 503, headers: { "Retry-After": "30", "Cache-Control": "no-store" } });

export default {
  async fetch(request, env, ctx) {
    try {
      const answer = await near(request, env, ctx, request.headers.get("CF-Connecting-IP") || "unknown");
      return answer.status === 502 || answer.status === 504 ? waking(request) : answer;
    } catch (error) {
      console.error("the server did not answer:", String(error));
      return waking(request);
    }
  },

  /** Keeps the server awake, which its free host puts to sleep after 15 quiet minutes, and every half hour lets it do what is due. */
  async scheduled(event, env) {
    const due = env.CRON_SECRET && new Date(event.scheduledTime).getUTCMinutes() % 30 === 0;
    const knock = async (place, headers = {}) => {
      const answer = await ask(new Request(`https://fyndagent/${place}?${event.scheduledTime}`, { headers }), env, "timer").get();
      await answer.body?.cancel();
      return answer.status;
    };
    // A sleeping server may refuse the first knock while it starts.
    let status = await knock("well").catch(() => 0);
    if (!status || status >= 500) status = await knock("well").catch(() => 0);
    if (status === 200 && due) status = await knock("v1/internal/run-due", { Authorization: `Bearer ${env.CRON_SECRET}` });
    if (status !== 200) console.error("timer:", status);
  },
};
