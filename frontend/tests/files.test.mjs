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
