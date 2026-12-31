import assert from "node:assert/strict";
import { test } from "node:test";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";

// The rules of the window under "How it works", without the parts that need the site.
const ts = createRequire(import.meta.url)("typescript");
const source = readFileSync(new URL("../src/lib/demo.ts", import.meta.url), "utf8").replace(/^import .*$/gm, "");
const js = ts.transpileModule(`const heading = (x) => x, oneOf = (x) => x;\n${source}`, { compilerOptions: { module: "ESNext", target: "ES2022" } }).outputText;
const { SCENES, choose, remember, pickOne, script, shorten, START } = await import(`data:text/javascript,${encodeURIComponent(js)}`);

test("no search comes back before all were shown, and the style changes", () => {
  let seen = [];
  const order = [];
  for (let i = 0; i < SCENES.length; i++) {
    const n = choose(seen);
    order.push(n);
    seen = remember(seen, n);
  }
  assert.equal(new Set(order).size, SCENES.length);
  const same = order.filter((n, i) => i && SCENES[n].style === SCENES[order[i - 1]].style).length;
  assert.ok(same <= 6, `${same} times the same style twice in a row`);
  assert.notEqual(choose(seen), order.at(-1));
});

test("another place is pressed than the last time, and only results with a page of their own", () => {
  const items = [null, "a.com", "b.com", null].map((host) => ({ host }));
  for (let i = 0; i < 20; i++) assert.equal(pickOne(items, 1), 2);
  assert.equal(pickOne([{ host: "a.com" }, { host: null }], 0), 0);
});

test("every search ends with its whole words, its results and an opened page", () => {
  for (const scene of SCENES) {
    const parts = script(scene);
    const end = parts.reduce((s, p) => ({ ...s, ...p.change }), START);
    assert.deepEqual([end.text, end.rest, end.step, end.rows, end.hand], [scene.ask, "", 2, "in", "away"], scene.ask);
    assert.equal(end.list, scene.filter ? 1 : 0);
    assert.ok(parts.every((p, i) => !i || p.at >= parts[i - 1].at));
    assert.ok(parts.at(-1).at < 12_000, scene.ask);
    if (scene.style === "finish") assert.ok(scene.ask.startsWith(scene.first), scene.ask);
  }
});

test("results that share a name are shown once", () => {
  const r = (name) => ({ slug: name, name, resource_type: "tools", license_class: "x", summary: "", logo_url: null, website_url: "https://www.a.com/x" });
  const out = shorten(["A", "a", "B", "C", "D", "E"].map(r));
  assert.deepEqual(out.map((x) => x.name), ["A", "B", "C", "D"]);
  assert.equal(out[0].host, "a.com");
});
