import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const GATHER = /GATHER = `(.*)`;/s.exec(readFileSync(new URL("../src/lib/gather.ts", import.meta.url), "utf8"))[1];

/** A page that is still arriving, with time in our hands. */
function page() {
  const timers = new Map(), heard = {};
  let n = 0;
  const self = {}, document = { readyState: "loading", addEventListener: (name, f) => (heard[name] = f) };
  vm.runInNewContext(GATHER, { self, document, setTimeout: (f) => (timers.set(++n, f), n), clearTimeout: (i) => timers.delete(i) });
  return { self, document, timers, done: () => ((document.readyState = "interactive"), heard.readystatechange()) };
}

test("pieces are handed over together and in order once the page is complete", () => {
  const p = page(), got = [];
  p.self.__next_f.push([0]);
  p.self.__next_f.push = (x) => got.push(x[0]); // what Next.js does when it starts
  p.self.__next_f.push([1]);
  assert.deepEqual(got, []);
  p.done();
  assert.deepEqual(got, [0, 1]);
  p.self.__next_f.push([2]);
  assert.deepEqual(got, [0, 1, 2]);
});

test("a slow list does not hold up the rest, and nothing is lost when Next.js starts last", () => {
  const p = page(), got = [];
  p.self.__next_f.push([0]);
  p.self.__next_f.push([1]);
  assert.equal(p.timers.size, 1);
  [...p.timers.values()][0]();
  assert.deepEqual([...p.self.__next_f].map((x) => x[0]), [0, 1]);
  p.self.__next_f.push = (x) => got.push(x[0]);
  p.self.__next_f.push([2]);
  p.done();
  assert.deepEqual(got, [2]);
});

test("Next.js gets everything at once when it starts after the page is complete, before it can close the page", () => {
  const p = page(), got = [];
  p.self.__next_f.push([0]);
  p.document.readyState = "interactive";
  p.self.__next_f.forEach((x) => got.push(x[0]));
  p.self.__next_f.push = (x) => got.push(x[0]);
  assert.deepEqual(got, [0]);
});
