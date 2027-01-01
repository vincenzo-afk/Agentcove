// node scripts/snapshots.mjs <address of the site> <folder of the Worker's files> [how many pages at most]
// Stores the main pages of the site that has just been put online, for the first visitor anywhere. See cloudflare/worker.mjs.
import { appendFile, mkdir, writeFile } from "node:fs/promises";

const [site, files, most] = process.argv.slice(2);
const PAGES =
  "/ /start /explore /free /free-apis /free-compute /models /connect /collaborate /arena /hardware /share /account /pair /map /mesh /friends /chat /saved /updates /new /news /research /datasets /benchmarks /compare /collections /stack /hosts /pricing /prompts /trends /security /releases /publishers /conferences /hackathons /announcements /hub /model-history /reports /lucky /rent /profile /following"
    .split(" ");
const until = Date.now() + 8 * 60_000;
const BROKEN = /data-away|data-dgst="(?!BAILOUT|NEXT_)/;

async function page(path) {
  for (let turn = 0; turn < 3 && Date.now() < until; turn++) {
    try {
      const r = await fetch(site + path, { redirect: "manual", signal: AbortSignal.timeout(60_000), headers: { "User-Agent": "Fyndagent-launch" } });
      const text = await r.text();
      if (r.status >= 300 && r.status < 500) return null;
      if (r.ok && /^public/.test(r.headers.get("vercel-cdn-cache-control") || "") && text.includes("</html>") && !BROKEN.test(text)) return { text, headers: r.headers };
    } catch {
      /* once more */
    }
  }
  return null;
}

const home = await page("/");
if (!home) throw new Error("the first page did not answer");
const sections = [...new Set([...home.text.matchAll(/href="(\/explore\/[a-z0-9-]+)"/g)].map((m) => m[1]))].slice(0, 30);
const todo = [...PAGES, ...sections].slice(0, Number(most) || undefined);
await mkdir(`${files}/_kept`, { recursive: true });
let kept = 0;
// Two at a time: the server has a tenth of a CPU.
await Promise.all(
  [0, 1].map(async () => {
    for (let path; (path = todo.shift()); ) {
      const got = await page(path);
      if (!got) { console.log("not kept", path); continue; }
      await writeFile(`${files}/_kept/${path.slice(1).replace("/", "~") || "home"}.html`, got.text);
      kept++;
    }
  }),
);
// Files answer with the same protection as the pages themselves.
const same = ["content-security-policy", "x-frame-options", "referrer-policy", "permissions-policy", "cross-origin-opener-policy", "strict-transport-security"];
await appendFile(`${files}/_headers`, `\n/_kept/*\n  X-Robots-Tag: noindex\n${same.filter((h) => home.headers.get(h)).map((h) => `  ${h}: ${home.headers.get(h)}`).join("\n")}\n`);
console.log(`${kept} pages kept`);
if (!home.headers.get("content-security-policy") || kept < 10) process.exit(1);
