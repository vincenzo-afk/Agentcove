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
  for (const [path, headers] of [["/account", {}], ["/api/session", {}], ["/u/ann", {}], ["/v1/profiles/me", {}], ["/v1/arena", { authorization: "Bearer x" }], ["/v1/arena", { "x-clerk-token": "x" }]])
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
