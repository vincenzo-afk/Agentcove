import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import test from "node:test";

const script = readFileSync(new URL("../scripts/snapshots.mjs", import.meta.url), "utf8");
const list = (name) => new RegExp(`${name}[^"]*"([^"]+)"`).exec(script)[1].split(" ");

test("a page that is given as a file does not read its address on the server", () => {
  const plain = list("PLAIN = new Set\\(");
  assert.ok(plain.length > 10);
  for (const path of plain) {
    assert.ok(list("PAGES =").includes(path), path);
    const file = new URL(`../src/app/(site)${path === "/" ? "" : path}/page.tsx`, import.meta.url);
    assert.ok(existsSync(file), path);
    assert.doesNotMatch(readFileSync(file, "utf8"), /searchParams|headers\(\)|cookies\(\)/, path);
  }
});

test("no movement is defined twice: the later one would silently take the place of the first", async () => {
  const css = await (await import("node:fs/promises")).readFile(new URL("../src/app/(site)/site.css", import.meta.url), "utf8");
  const names = [...css.matchAll(/@keyframes ([\w-]+)/g)].map((m) => m[1]);
  assert.deepEqual(names.filter((n, i) => names.indexOf(n) !== i), []);
});
