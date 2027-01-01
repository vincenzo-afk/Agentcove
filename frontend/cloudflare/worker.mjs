// What visitors reach. Files of the website are here and never get as far as this code; everything else is asked of the
// server behind it (env.SERVER, see infra/render), and what is the same for everybody is kept near the visitor.

/** Pages that show what somebody has just changed, or that belong to one person. */
const OWN = /^\/(api|u|p|published|v1|mcp)(\/|$)/;
/** Here somebody signs in, which happens in the browser: the page is the same for everybody, but what may stand behind its "?" is not. */
const DOOR = /^\/(account|pair|moderate)(\/|$)/;
/** Lists of the API that are the same for everybody. */
const SAME = /^\/v1\/(catalogue\/(categories|resources|highlights|changes|suggest)|intel\/(?!account|submit|moderation)|arena)(\/|$)/;

/** The address from before the project was renamed. Its links lead to the new one (env.SITE); what a browser or a program kept there goes on working. */
const BEFORE = "agentcove.dpdns.org";
const STAYS = /^\/(api|v1|mcp|well|_next|saved|chat)(\/|$)/;
function moved(request, env) {
  const at = new URL(request.url);
  if (!env.SITE || at.hostname !== BEFORE || new URL(env.SITE).hostname === BEFORE) return null;
  if (!/^(GET|HEAD)$/.test(request.method) || request.headers.has("rsc") || STAYS.test(at.pathname)) return null;
  return Response.redirect(new URL(env.SITE).origin + at.pathname + at.search, 301);
}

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
const making = new Map(); // what is being made, and since when
const LONGEST = 30_000;
const FULL = () => new Response(null, { status: 503, headers: { "X-Full": "1" } });

/**
 * Many ask at once for something nobody has a copy of: one of them asks the server, the others wait here for that copy. Gives the copy,
 * or null to the one who has to ask, who says made() afterwards. Who leaves early never says it, so it is forgotten after a while.
 */
async function waited(key) {
  const busy = () => Date.now() - (making.get(key) ?? 0) < LONGEST;
  for (let turn = 0; turn < 125; turn++) { // 25 seconds
    // Whether it is made is known here and costs nothing to ask, so nobody waits longer than needed. Elsewhere it may be ready sooner.
    if (!busy() || turn % 10 === 9) {
      const copy = await caches.default.match(key);
      if (copy) return copy;
      if (!busy()) { // nobody makes it, or it was an answer that is not kept
        making.set(key, Date.now());
        return null;
      }
    }
    await new Promise((r) => setTimeout(r, 200));
  }
  return FULL();
}
const made = (key) => making.delete(key);
/** Written by a page that could not reach the API, and by one that broke halfway. Such an answer is not kept. */
const BROKEN = /data-away|data-dgst="(?!BAILOUT|NEXT_)/;

/** Next.js calls every page it makes on request private. The site says itself (next.config.js) which of them are the same for everybody. */
const common = (answer) => /^public/.test(answer.headers.get("vercel-cdn-cache-control") || "");
/** "no-store" would also keep a browser from going back to a page at once. */
const forBrowser = (rule) => (/no-store/.test(rule) ? "private, no-cache" : rule || "no-cache");

/** The page as it was when this version was put online, for the first visitor anywhere. See scripts/snapshots.mjs. */
async function ready(request, env, part) {
  const { pathname, search, origin } = new URL(request.url);
  const asked = search && /^\?q=([a-z0-9]+(?:\+[a-z0-9]+)*)$/.exec(search)?.[1]; // the searches the site itself suggests are there too
  if (part || (search && !(asked && pathname === "/explore")) || !env.ASSETS || !(Date.now() - Number(env.TAKEN) < WEEK) || !/^\/[a-z0-9-]*(\/[a-z0-9-]+)?$/.test(pathname) || /^\/(r|v1)\//.test(pathname)) return null;
  const file = await env.ASSETS.fetch(new URL(`/_kept/${asked ? `explore~q~${asked.replaceAll("+", "-")}` : pathname.slice(1).replace("/", "~") || "home"}`, origin)).catch(() => null);
  if (file?.status !== 200) return null;
  const out = new Response(file.body, file);
  for (const h of ["etag", "x-robots-tag"]) out.headers.delete(h);
  out.headers.set("Cache-Control", "private, no-cache");
  out.headers.set("X-Copy", "launch");
  return out;
}

/**
 * Two more names for a page: /_part/explore.rsc is what the browser needs to go there, whole and so the same for everybody
 * (src/lib/parts.ts), and /_page/explore is the page as the server makes it now. The launch stores the answers of both as files,
 * which reach visitors without this code; what has no file comes here. /explore/q/voice-agent is the search for these words.
 */
function named(request) {
  const url = new URL(request.url);
  const [, kind, name] = /^\/_(part|page)\/([\w./-]+)$/.exec(url.pathname) || [];
  if (!kind || request.method !== "GET" || (kind === "part") !== name.endsWith(".rsc")) return null;
  const path = `/${name.replace(/\.rsc$/, "")}`.replace(/^\/home$/, "/");
  if (/^\/(api|v1|mcp|_\w+)(\/|$)/.test(path)) return null;
  const [, where, words] = /^(\/explore(?:\/[a-z0-9-]+)?)\/q\/([a-z0-9-]+)$/.exec(path) || [];
  const real = new URL(where || path, url.origin);
  if (words) real.searchParams.set("q", words.replaceAll("-", " "));
  if (kind === "part") real.searchParams.set("_rsc", "1");
  return { request: new Request(real, { headers: kind === "part" ? { rsc: "1" } : {} }), take: url.searchParams.get("take") || "" };
}

/** The same search typed in another way, or reached from an advertisement, is the same page: one copy does for all of them. */
function plainly(request) {
  const url = new URL(request.url);
  if (request.method !== "GET" || !url.search) return request;
  for (const k of [...url.searchParams.keys()]) if (/^(utm_\w+|fbclid|gclid|msclkid)$/.test(k)) url.searchParams.delete(k);
  const q = url.searchParams.get("q");
  if (q !== null && /^\/(explore(\/[a-z0-9-]+)?|v1\/catalogue\/(resources|suggest))$/.test(url.pathname)) url.searchParams.set("q", q.trim().replace(/\s+/g, " ").toLowerCase());
  return url.href === request.url ? request : new Request(url, request);
}

/** An agent that prefers plain text gets it at the same address. */
function wording(request) {
  const url = new URL(request.url);
  const wants = request.headers.get("accept") || "";
  if (request.method !== "GET" || !/^\/(r\/[^/.]+|explore(\/[a-z0-9-]+)?)$/.test(url.pathname) || !/text\/markdown/.test(wants)) return request;
  const html = wants.indexOf("text/html");
  if (html >= 0 && html < wants.indexOf("text/markdown")) return request;
  url.pathname += ".md";
  return new Request(url, request);
}

const SOON = 1_800; // in seconds: for so long an answer to an AI is kept at all

/**
 * AI apps all ask the MCP server the same first questions, and often the same later ones. The server marks an answer that is the
 * same for everybody, and then it is kept near whoever asks. Nothing with a key in it, or from a web page, comes this way.
 */
async function talk(request, env, ctx, visitor) {
  const pass = (body) => ask(new Request(request.url, { method: "POST", headers: request.headers, body }), env, visitor).get();
  const body = await request.text();
  let m;
  try { m = body.length < 20_000 && JSON.parse(body); } catch { /* the server says what is wrong with it */ }
  const id = JSON.stringify(m?.id);
  if (!m || Array.isArray(m) || m.jsonrpc !== "2.0" || typeof m.method !== "string" || !/^("[\w.:-]{1,200}"|-?\d{1,15})$/.test(id ?? "") || (m.params !== undefined && (m.params === null || typeof m.params !== "object" || Array.isArray(m.params)))) return pass(body);
  const { _meta, clientInfo, capabilities, ...params } = m.params || {};
  const said = JSON.stringify([m.method, params, _meta?.["io.modelcontextprotocol/protocolVersion"] ?? null, ...["mcp-protocol-version", "mcp-method", "mcp-name", "accept"].map((h) => request.headers.get(h))]);
  const sum = [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(said)))].map((b) => b.toString(16).padStart(2, "0")).join("");
  const key = new URL(`/mcp?said=${sum}&kept=${env.VERSION || "1"}`, request.url).href;
  const start = `{"jsonrpc":"2.0","id":${id}`;
  const fresh = async () => {
    const answer = await pass(body);
    if (answer.status !== 200 || answer.headers.get("x-fyndagent-same") !== "1") return answer;
    const text = await answer.text();
    if (text.startsWith(start)) await caches.default.put(key, new Response(text.slice(start.length), { headers: { "Cache-Control": `public, max-age=${SOON}`, "X-Kept-At": String(Date.now()) } })).catch(() => {});
    return new Response(text, { headers: { "Content-Type": "application/json", "Cache-Control": "no-store" } });
  };
  const copy = (await caches.default.match(key)) ?? (await waited(key));
  if (!copy) {
    const answer = fresh().finally(() => made(key));
    ctx.waitUntil(answer.catch(() => {})); // also when the one who asked has left: others wait for it
    return answer;
  }
  if (copy.status !== 200) return copy;
  if (Date.now() - Number(copy.headers.get("x-kept-at")) > NEW && !asking.has(key)) {
    asking.add(key);
    ctx.waitUntil(fresh().then((r) => r.body?.cancel()).catch(() => {}).finally(() => asking.delete(key)));
  }
  return new Response(start + (await copy.text()), { headers: { "Content-Type": "application/json", "Cache-Control": "no-store", "X-Copy": "1" } });
}

/** What is the same for everybody comes from a copy near the visitor, which is renewed behind their back. */
async function near(asked, env, ctx, visitor) {
  const { pathname } = new URL(asked.url);
  if (pathname === "/mcp" && asked.method === "POST" && /^application\/json\b/.test(asked.headers.get("content-type") || "") && !["authorization", "origin", "x-clerk-token"].some((h) => asked.headers.has(h))) return talk(asked, env, ctx, visitor);
  const other = named(asked);
  const request = other ? other.request : plainly(wording(asked));
  const { same, name, get } = ask(request, env, visitor);
  if (!same) return get();
  const key = new URL(request.url);
  // Copies of pages of an older website name files that may be gone. What the API says names none, so it stays through a launch.
  key.searchParams.set("kept", pathname.startsWith("/v1/") ? "api" : env.VERSION || "1");
  if (name) key.searchParams.set("part", name);
  if (other?.take) key.searchParams.set("take", other.take);
  let copy = await caches.default.match(key.href);
  const renew = async (shown) => {
    const answer = await get();
    if (answer.status !== 200 || answer.headers.has("set-cookie") || (!common(answer) && /no-store|private/.test(answer.headers.get("cache-control") || ""))) {
      if (shown) made(key.href);
      return answer;
    }
    const put = keep(shown ? answer.clone() : answer).catch((e) => console.error("not kept:", String(e)));
    if (!shown) return put;
    ctx.waitUntil(put.finally(() => made(key.href)));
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
    const first = other ? null : await ready(request, env, name);
    if (first) {
      behind();
      return first;
    }
    copy = await waited(key.href);
    if (!copy) {
      const answer = renew(true).catch((e) => (made(key.href), Promise.reject(e)));
      ctx.waitUntil(answer.catch(() => {})); // also when the one who asked has left: others wait for it
      return answer;
    }
    if (copy.status !== 200) return copy;
  }
  if (Date.now() - Number(copy.headers.get("x-kept-at")) > NEW) behind();
  const out = new Response(copy.body, copy);
  out.headers.set("Cache-Control", forBrowser(copy.headers.get("x-kept-rule")));
  for (const h of ["x-kept-rule", "x-kept-at", "age", "expires"]) out.headers.delete(h);
  out.headers.set("X-Copy", "1");
  return out;
}

const waking = (request, busy = false) =>
  (request.headers.get("accept") || "").includes("text/html")
    ? new Response(
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="refresh" content="8"><title>Fyndagent</title>' +
          "<style>body{display:grid;place-content:center;min-height:100vh;margin:0;font:18px system-ui;background:#fff;color:#000;text-align:center}@media(prefers-color-scheme:dark){body{background:#000;color:#fff}}</style>" +
          `<p><strong>${busy ? "Many people are here right now." : "Fyndagent is waking up."}</strong><p>This page opens by itself in a moment.</html>`,
        { status: 503, headers: { "Content-Type": "text/html; charset=utf-8", "Retry-After": "30", "Cache-Control": "no-store" } },
      )
    : Response.json({ detail: busy ? "Many people are here right now. Try again in half a minute." : "Fyndagent is waking up. Try again in a minute." }, { status: 503, headers: { "Retry-After": "30", "Cache-Control": "no-store" } });

export default {
  async fetch(request, env, ctx) {
    try {
      const answer = moved(request, env) || await near(request, env, ctx, request.headers.get("CF-Connecting-IP") || "unknown");
      if (answer.status === 502 || answer.status === 504) return waking(request);
      // The door of the server lets in only as many at once as it can serve (infra/render/nginx.conf).
      return answer.status === 503 && answer.headers.has("x-full") ? waking(request, true) : answer;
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
