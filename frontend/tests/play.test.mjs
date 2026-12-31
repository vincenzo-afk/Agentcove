import assert from "node:assert/strict";
import { test } from "node:test";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";

// The rules behind the looks, the command bar, the reels and the map, each file by itself.
const ts = createRequire(import.meta.url)("typescript");
const read = (name) => readFileSync(new URL(`../src/lib/${name}.ts`, import.meta.url), "utf8").replace(/^import .*$/gm, "");
const load = (...names) => import(`data:text/javascript,${encodeURIComponent(ts.transpileModule(names.map(read).join("\n"), { compilerOptions: { module: "ESNext", target: "ES2022" } }).outputText)}`);
const { CHOICES, PRESETS, STYLE, styleCode, styleFrom } = await load("look-early", "look-share");
const { find } = await load("command");
const { places } = await load("places");
const { chance, draw, mix } = await load("chance");
const { DOTS, PICTURE, pack } = await load("dots", "galaxy");
const { TOPICS } = await load("plain");

test("a shared look comes back as it was, and nothing else gets in", () => {
  for (const { style } of PRESETS) assert.deepEqual(styleFrom(styleCode(style)), style);
  for (const k of STYLE) assert.ok(CHOICES[k].length > 1);
  for (const bad of [null, "", "dark", "dark.white.sans.round", "dark.white.sans.round.plain.x", "dark.red.sans.round.plain", "<script>.white.sans.round.plain"]) assert.equal(styleFrom(bad), null);
  assert.equal(new Set(PRESETS.map((p) => styleCode(p.style))).size, PRESETS.length);
});

test("the command bar finds pages by name first and by what they are about after that", () => {
  const all = places().map((p) => ({ id: p.href, ...p }));
  assert.equal(new Set(all.map((p) => p.id)).size, all.length);
  assert.equal(find(all, "hard", 5)[0].href, "/hardware");
  assert.equal(find(all, "MAP", 5)[0].href, "/map");
  assert.ok(find(all, "gpu hour", 5).some((p) => p.href === "/rent"));
  assert.deepEqual(find(all, "  ", 5), []);
  assert.deepEqual(find(all, "zzz", 5), []);
  assert.equal(find(all, "c", 3).length, 3);
});

test("no find comes back before all were shown, and never on two reels", () => {
  const shown = new Set([0, 1, 2]);
  const seen = [];
  for (let i = 0; i < 9; i++) seen.push(draw(12, shown, [0, 1], chance(i)));
  assert.deepEqual([...seen].sort((a, b) => a - b), [3, 4, 5, 6, 7, 8, 9, 10, 11]);
  assert.ok(![0, 1].includes(draw(12, shown, [0, 1])));
  assert.deepEqual(mix([1, 2, 3, 4, 5, 6], chance(7)), mix([1, 2, 3, 4, 5, 6], chance(7)));
});

test("no circle on the map lies on another or outside, on a phone and on a wide screen", () => {
  const counts = Object.keys(TOPICS).map((_, i) => Math.round(2_600_000 / (i + 1) ** 1.4));
  for (const width of [280, 330, 390, 700, 1100, 1220, 1600]) {
    const { stars, height } = pack(counts, width);
    counts.slice(1).forEach((c, i) => assert.ok(c === counts[i] || stars[i + 1].r < stars[i].r, "fewer is smaller"));
    stars.forEach((a, i) => {
      assert.ok(a.x - a.r >= 0 && a.x + a.r <= width && a.y - a.r >= 0 && a.y + a.r <= height, `${i} at ${width}`);
      stars.slice(i + 1).forEach((b) => assert.ok(Math.hypot(a.x - b.x, a.y - b.y) >= a.r + b.r));
    });
  }
  for (const slug of Object.keys(TOPICS)) assert.ok(DOTS[PICTURE[slug]], slug);
});
