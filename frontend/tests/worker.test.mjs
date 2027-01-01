import assert from "node:assert/strict";
import test from "node:test";
import worker from "../cloudflare/worker.mjs";

const env = { SERVER: "https://server.example", OAN_SITE_SECRET: "s3", CRON_SECRET: "c", VERSION: "v1" };

function world(answer) {
  const store = new Map(), asked = [], later = [];
  globalThis.caches = { default: { match: async (k) => store.get(k)?.clone(), put: async (k, r) => void store.set(k, r) } };
  globalThis.fetch = async (url, init) => (asked.push({ url, ...init }), answer(url, init));
  const visit = async (path, headers = {}, init = {}) => {
    const r = await worker.fetch(new Request("https://site.example" + path, { headers, ...init }), env, { waitUntil: (p) => later.push(p) });
    const text = await r.text();
    await Promise.all(later.splice(0));
    return { r, text };
  };
  return { store, asked, visit };
}
const page = (text, headers = {}) => new Response(text, { headers: { "Cache-Control": "s-maxage=60", ...headers } });

test("a public page is asked for once, renewed behind the visitor's back, and outlives the server", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: 1_000_000 });
  let n = 0, up = true;
  const w = world(() => { if (!up) throw new Error("away"); return page(`page ${++n}`); });
  assert.equal((await w.visit("/explore")).text, "page 1");
  const second = await w.visit("/explore");
  assert.equal(second.text, "page 1");
  assert.equal(second.r.headers.get("cache-control"), "s-maxage=60");
  assert.equal(w.asked.length, 1);
  t.mock.timers.tick(400_000);
  assert.equal((await w.visit("/explore")).text, "page 1"); // at once; the new one is fetched meanwhile
  assert.equal((await w.visit("/explore")).text, "page 2");
  up = false;
  t.mock.timers.tick(400_000);
  assert.equal((await w.visit("/explore")).text, "page 2");
  assert.equal((await w.visit("/new", { accept: "text/html" })).r.status, 503);
});

test("what belongs to one person is never kept", async () => {
  const w = world(() => page("mine"));
  for (const [path, headers] of [["/account?ticket=x", {}], ["/api/session", {}], ["/u/ann", {}], ["/v1/profiles/me", {}], ["/v1/arena", { authorization: "Bearer x" }], ["/v1/arena", { "x-clerk-token": "x" }]])
    for (let i = 0; i < 2; i++) await w.visit(path, headers);
  await w.visit("/explore", {}, { method: "POST", body: "x" });
  assert.equal(w.store.size, 0);
  assert.equal(w.asked.length, 13);
  const cookie = world(() => page("x", { "Set-Cookie": "a=1" }));
  await cookie.visit("/explore");
  assert.equal(cookie.store.size, 0);
  const failed = world(() => new Response("no", { status: 500 }));
  await failed.visit("/explore");
  assert.equal(failed.store.size, 0);
});

test("one visitor's headers do not reach the copy of the others", async () => {
  const w = world((url, init) => page([...new Headers(init.headers).keys()].join()));
  await w.visit("/explore", { cookie: "a=1", "x-forwarded-host": "evil", "x-fyndagent-visitor": "website", "x-fyndagent-site": "guess", "x-odd": "1", "if-none-match": "x" });
  const sent = new Headers(w.asked[0].headers);
  for (const name of ["cookie", "x-forwarded-host", "x-odd", "if-none-match"]) assert.equal(sent.get(name), null, name);
  assert.equal(sent.get("x-fyndagent-site"), "s3");
  assert.notEqual(sent.get("x-fyndagent-visitor"), "website");
  await w.visit("/explore?_rsc=1", { rsc: "1", "next-router-state-tree": "a" });
  await w.visit("/explore?_rsc=1", { rsc: "1", "next-router-state-tree": "b" });
  assert.equal(w.store.size, 3);
  await w.visit("/new?_rsc=1"); // a page under the name of a part
  await w.visit("/new", { rsc: "1" });
  assert.equal(w.store.size, 3);
});

test("the timer keeps the server awake, knocks twice when it slept, and starts the due jobs every half hour", async () => {
  const at = (minute) => ({ scheduledTime: Date.UTC(2027, 0, 1, 9, minute) });
  const paths = (w) => w.asked.map((a) => new URL(a.url).pathname);
  let w = world(() => page("ok"));
  await worker.scheduled(at(5), env);
  assert.deepEqual(paths(w), ["/well"]);
  w = world((url, init) => (url.includes("run-due") && assert.equal(new Headers(init.headers).get("authorization"), "Bearer c"), page("ok")));
  await worker.scheduled(at(30), env);
  assert.deepEqual(paths(w), ["/well", "/v1/internal/run-due"]);
  let n = 0;
  w = world(() => (++n === 1 ? new Response("starting", { status: 503 }) : page("ok")));
  await worker.scheduled(at(0), env);
  assert.deepEqual(paths(w), ["/well", "/well", "/v1/internal/run-due"]);
});

test("links to the address from before lead to the new one, and what was kept there goes on working", async () => {
  const w = world(() => page("here"));
  const go = (url, init) => worker.fetch(new Request(url, init), { ...env, SITE: "https://fyndagent.dpdns.org" }, { waitUntil: () => {} });
  const r = await go("https://agentcove.dpdns.org/explore/voice?page=2");
  assert.equal(r.status, 301);
  assert.equal(r.headers.get("location"), "https://fyndagent.dpdns.org/explore/voice?page=2");
  assert.equal((await go("https://agentcove.dpdns.org//evil.example/x")).headers.get("location"), "https://fyndagent.dpdns.org//evil.example/x");
  for (const path of ["/saved", "/chat", "/v1/agents", "/mcp", "/api/x"]) assert.equal((await go("https://agentcove.dpdns.org" + path)).status, 200, path);
  assert.equal((await go("https://agentcove.dpdns.org/explore", { headers: { rsc: "1" } })).status, 200);
  assert.equal((await go("https://agentcove.dpdns.org/explore", { method: "POST" })).status, 200);
  assert.equal((await go("https://fyndagent.dpdns.org/explore")).status, 200);
  assert.equal((await worker.fetch(new Request("https://agentcove.dpdns.org/explore"), env, { waitUntil: () => {} })).status, 200); // before the move
  assert.ok(w.asked.length);
});

const html = (text, headers = {}) => new Response(text, { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "private, no-cache, no-store", ...headers } });
const COMMON = { "Vercel-CDN-Cache-Control": "public, s-maxage=60" };

test("a page made on request is kept when the site says it is the same for everybody, and only whole", async () => {
  const w = world(() => html("<html>models</html>", COMMON));
  const first = await w.visit("/models");
  assert.equal(first.r.headers.get("cache-control"), "private, no-cache"); // so that going back is instant
  const again = await w.visit("/models");
  assert.equal(again.text, "<html>models</html>");
  assert.equal(again.r.headers.get("x-copy"), "1");
  assert.equal(w.asked.length, 1);
  for (const bad of ['<div data-away="">', '<template data-dgst="123">']) {
    const b = world(() => html(bad, COMMON));
    assert.equal((await b.visit("/models")).text, bad);
    assert.equal(b.store.size, 0);
  }
  const cut = world(() => new Response(new ReadableStream({ start: (c) => (c.enqueue(new TextEncoder().encode("<ht")), c.error(new Error("cut"))) }), { headers: { "Content-Type": "text/html", ...COMMON } }));
  await cut.visit("/models").catch(() => {});
  assert.equal(cut.store.size, 0);
  const own = world(() => html("<html>", {}));
  await own.visit("/models");
  assert.equal(own.store.size, 0);
  const door = world(() => html("<html>", COMMON));
  for (const path of ["/account", "/account?ticket=x", "/pair?a=1"]) await door.visit(path);
  assert.deepEqual([...door.store.keys()].map((k) => new URL(k).pathname), ["/account"]);
});

test("the first visitor gets the page of the launch at once, and the real one is fetched meanwhile", async () => {
  const files = [];
  const ASSETS = { fetch: async (u) => (files.push(new URL(u).pathname), /home|explore~voice/.test(u) ? html("launch", { ETag: "x", "X-Robots-Tag": "noindex" }) : new Response("", { status: 404 })) };
  const now = { ...env, ASSETS, TAKEN: String(Date.now()) };
  const w = world(() => html("new", COMMON));
  const go = async (path, e = now, headers = {}) => {
    const later = [];
    const r = await worker.fetch(new Request("https://site.example" + path, { headers }), e, { waitUntil: (p) => later.push(p) });
    const text = await r.text();
    await Promise.all(later);
    return { r, text };
  };
  for (const path of ["/", "/explore/voice"]) {
    const first = await go(path);
    assert.equal(first.text, "launch");
    assert.equal(first.r.headers.get("x-robots-tag"), null);
    assert.equal((await go(path)).text, "new");
  }
  assert.deepEqual(files, ["/_kept/home", "/_kept/explore~voice"]);
  assert.equal((await go("/models")).text, "new"); // not among them
  const n = files.length;
  for (const path of ["/explore?q=x&page=2", "/r/thing", "/a/b/c"]) assert.equal((await go(path)).text, "new");
  assert.equal(files.length, n);
  w.store.clear();
  assert.equal((await go("/", { ...now, TAKEN: "1" })).text, "new"); // too old
});

test("the two other names of a page", async () => {
  const w = world((url, init) => page(new URL(url).pathname + new URL(url).search + (new Headers(init.headers).get("rsc") ?? "-")));
  assert.equal((await w.visit("/_part/explore/voice.rsc")).text, "/explore/voice?_rsc=11");
  assert.equal((await w.visit("/_part/home.rsc", { "next-router-state-tree": "mine" })).text, "/?_rsc=11");
  assert.equal((await w.visit("/_page/home?take=a")).text, "/-");
  const asked = w.asked.length;
  await w.visit("/_page/home?take=b"); // asked anew, whatever was kept before
  assert.equal(w.asked.length, asked + 1);
  await w.visit("/_part/explore/voice.rsc");
  assert.equal(w.asked.length, asked + 1);
  for (const path of ["/_part/v1/arena.rsc", "/_page/api/session", "/_part/_part/x.rsc"]) assert.equal(new URL((await w.visit(path), w.asked.at(-1).url)).pathname, path);
});

test("an agent that asks for plain text gets it, a browser does not", async () => {
  const w = world((url) => page(new URL(url).pathname));
  assert.equal((await w.visit("/r/mem0", { accept: "text/markdown, text/html;q=0.9" })).text, "/r/mem0.md");
  assert.equal((await w.visit("/r/mem0", { accept: "text/html,*/*" })).text, "/r/mem0");
  assert.equal((await w.visit("/r/mem0.md")).text, "/r/mem0.md");
});

test("a question of an AI that the server calls the same for everybody is asked once", async () => {
  let same = true;
  const w = world(async (_, init) => {
    const { id } = JSON.parse(init.body instanceof ReadableStream ? await new Response(init.body).text() : init.body);
    return new Response(JSON.stringify({ jsonrpc: "2.0", id, result: { n: w.asked.length } }), { headers: { "Content-Type": "application/json", ...(same ? { "X-Fyndagent-Same": "1" } : {}) } });
  });
  const say = async (id, params, headers = {}) => JSON.parse((await w.visit("/mcp", { "content-type": "application/json", ...headers }, { method: "POST", body: JSON.stringify({ jsonrpc: "2.0", id, method: "tools/call", params }) })).text);
  const find = (query) => ({ name: "search_catalogue", arguments: { query } });
  assert.deepEqual(await say(1, find("a")), { jsonrpc: "2.0", id: 1, result: { n: 1 } });
  assert.deepEqual(await say("two", { ...find("a"), _meta: { progressToken: 2 } }), { jsonrpc: "2.0", id: "two", result: { n: 1 } });
  assert.equal((await say(3, find("b"))).result.n, 2);
  assert.equal((await say(4, find("a"), { authorization: "Bearer k" })).result.n, 3); // with a key it is somebody's own
  assert.equal((await say(5, find("a"), { origin: "https://evil.example" })).result.n, 4);
  same = false;
  await say(6, { name: "check_text", arguments: { text: "x" } });
  assert.equal((await say(7, { name: "check_text", arguments: { text: "x" } })).result.n, 6);
  assert.equal((await say('a"b', find("a"))).id, 'a"b'); // an id that would have to be written differently goes to the server
  assert.equal(w.asked.length, 7);
});

test("a full server asks to come back, one that is away is waking up", async () => {
  const full = world(() => new Response("", { status: 503, headers: { "X-Full": "1" } }));
  assert.match((await full.visit("/r/x", { accept: "text/html" })).text, /Many people/);
  const own = world(() => new Response('{"detail":"no mail"}', { status: 503 }));
  assert.equal((await own.visit("/v1/x")).text, '{"detail":"no mail"}');
});

test("when many ask at once for what nobody has yet, the server hears it once", async () => {
  let n = 0;
  const slow = (make) => async () => (await new Promise((r) => setTimeout(r, 250)), make(++n));
  const w = world(slow(() => page("made")));
  const all = await Promise.all(Array.from({ length: 200 }, () => w.visit("/explore?q=crowd")));
  assert.equal(w.asked.length, 1);
  assert.ok(all.every(({ text, r }) => text === "made" && r.status === 200));

  n = 0; // the first try fails: one of the others asks again
  const again = world(slow((i) => (i === 1 ? new Response("", { status: 500 }) : page("made"))));
  const got = await Promise.all(Array.from({ length: 50 }, () => again.visit("/explore?q=twice")));
  assert.equal(again.asked.length, 2);
  assert.equal(got.filter(({ text }) => text === "made").length, 49);

  const body = (id) => JSON.stringify({ jsonrpc: "2.0", id, method: "tools/list" });
  const ai = world(async (_, init) => (await new Promise((r) => setTimeout(r, 250)), new Response(`{"jsonrpc":"2.0","id":${JSON.parse(await new Response(init.body).text()).id},"result":{}}`, { headers: { "X-Fyndagent-Same": "1" } })));
  const said = await Promise.all(Array.from({ length: 60 }, (_, i) => ai.visit("/mcp", { "content-type": "application/json" }, { method: "POST", body: body(i) })));
  assert.equal(ai.asked.length, 1);
  said.forEach(({ text }, i) => assert.equal(JSON.parse(text).id, i));
});

test("one search is asked of the server once, however it is typed and wherever it comes from", async () => {
  const w = world(() => page("results"));
  for (const path of ["/explore?q=voice+agent", "/explore?q=Voice%20Agent", "/explore?q=+voice++agent+&utm_source=x", "/_page/explore/q/voice-agent"]) assert.equal((await w.visit(path)).text, "results", path);
  assert.deepEqual(w.asked.map((a) => a.url), ["https://server.example/explore?q=voice+agent"]);
  await w.visit("/_part/explore/q/voice-agent.rsc", { rsc: "1" });
  await w.visit("/_part/explore/q/voice-agent.rsc", { rsc: "1" });
  const part = new URL(w.asked[1].url);
  assert.equal(part.searchParams.get("q"), "voice agent");
  assert.equal(part.pathname, "/explore");
  assert.equal(new Headers(w.asked[1].headers).get("rsc"), "1");
  await w.visit("/_part/explore/memory/q/local.rsc", { rsc: "1" });
  assert.match(w.asked[2].url, /\/explore\/memory\?.*q=local/);
  assert.equal(w.asked.length, 3);
  await w.visit("/explore?q=voice-agent"); // not the same words
  await w.visit("/explore?q=voice+agent&f.pricing=free");
  assert.equal(w.asked.length, 5);
});

test("a suggested search is there before anybody asked the server", async () => {
  const w = world(() => page("new")), files = [];
  const own = { ...env, TAKEN: String(Date.now()), ASSETS: { fetch: async (u) => (files.push(new URL(u).pathname), new URL(u).pathname === "/_kept/explore~q~make-a-logo" ? page("stored") : new Response("", { status: 404 })) } };
  const go = async (path) => { const later = [], r = await worker.fetch(new Request("https://site.example" + path), own, { waitUntil: (p) => later.push(p) }); const t = await r.text(); await Promise.all(later); return t; };
  assert.equal(await go("/explore?q=Make+a+Logo"), "stored");
  assert.equal(await go("/explore?q=something+else"), "new");
  assert.equal(await go("/explore?q=make+a+logo&page=2"), "new");
  assert.equal(files.length, 2);
  assert.equal(w.asked.length, 3);
});

test("what the API said stays through a launch, a page does not", async () => {
  const w = world(() => page("x"));
  const at = (path, VERSION) => worker.fetch(new Request("https://site.example" + path), { ...env, VERSION }, { waitUntil: () => {} }).then((r) => r.text());
  for (const v of ["v1", "v2"]) for (const path of ["/v1/catalogue/resources?q=a", "/explore?q=a"]) { await at(path, v); await new Promise((r) => setTimeout(r, 5)); }
  assert.deepEqual(w.asked.map((a) => new URL(a.url).pathname), ["/v1/catalogue/resources", "/explore", "/explore"]);
});
