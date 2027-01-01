// node scripts/snapshots.mjs <address of the site> <folder of the Worker's files> [how many pages at most]
// Stores the main pages of the site that is online among the Worker's files, which Cloudflare gives to any number of visitors without
// counting them and without asking the server:
//   <page>.html           a page whose address takes nothing behind a "?" that the server would have to read
//   _part/<page>.rsc      what the browser needs to go to a page from another one (src/lib/parts.ts)
//   _kept/<page>.html     the other pages, for the Worker, which gives them to the first visitor anywhere (cloudflare/worker.mjs)
// The searches which the search box suggests are among them, as /explore/q/<words>.
// Run at every launch, and again every few hours by .github/workflows/fresh.yml.
import { appendFile, mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname } from "node:path";

const [site, files, most] = process.argv.slice(2);
const PAGES =
  "/ /start /explore /free-apis /free-compute /models /connect /collaborate /arena /hardware /share /account /pair /map /mesh /friends /chat /saved /updates /new /news /research /datasets /benchmarks /compare /collections /stack /hosts /pricing /prompts /trends /security /releases /publishers /conferences /hackathons /announcements /hub /model-history /reports /lucky /rent /profile /following"
    .split(" ");
/** Whose page does not read its address on the server. tests/files.test.mjs compares this with the pages. */
export const PLAIN = new Set(
  "/ /start /connect /collaborate /arena /share /mesh /friends /chat /saved /updates /datasets /collections /security /publishers /hub /profile /following".split(" "),
);
const NO_PART = new Set(["/lucky", "/account", "/pair"]); // must be as OWN in src/lib/parts.ts: nobody asks for these
const take = Date.now().toString(36);
const until = Date.now() + 8 * 60_000;
const BROKEN = /data-away|data-dgst="(?!BAILOUT|NEXT_)/;

async function page(path, part = false) {
  for (let turn = 0; turn < 3 && Date.now() < until; turn++) {
    try {
      const r = await fetch(`${site}/_${part ? "part" : "page"}${path === "/" ? "/home" : path}${part ? ".rsc" : ""}?take=${take}`, { redirect: "manual", signal: AbortSignal.timeout(60_000), headers: { "User-Agent": "Fyndagent-launch" } });
      const text = await r.text();
      if (r.status >= 300 && r.status < 500) return null;
      const whole = part ? /^text\/x-component/.test(r.headers.get("content-type") || "") && text.endsWith("\n") && !/^\w+:E\{(?!"digest":"(BAILOUT|NEXT_))/m.test(text) : text.includes("</html>");
      if (r.ok && /^public/.test(r.headers.get("vercel-cdn-cache-control") || "") && whole && !BROKEN.test(text)) return { text, headers: r.headers };
    } catch {
      /* once more */
    }
  }
  return null;
}

const home = await page("/");
if (!home) throw new Error("the first page did not answer");
const sections = [...new Set([...home.text.matchAll(/href="(\/explore\/[a-z0-9-]+)"/g)].map((m) => m[1]))].slice(0, 30);
const searches = JSON.parse(await readFile(new URL("../src/lib/examples.json", import.meta.url), "utf8")).map((q) => `/explore/q/${q.toLowerCase().replaceAll(" ", "-")}`);
const todo = [...PAGES, ...sections, ...searches].slice(0, Number(most) || undefined);
const save = async (name, text) => {
  await mkdir(dirname(`${files}/${name}`), { recursive: true });
  await writeFile(`${files}/${name}`, text);
};
let [kept, parts] = [0, 0];
// Two at a time: the server has a tenth of a CPU.
await Promise.all(
  [0, 1].map(async () => {
    for (let path; (path = todo.shift()); ) {
      const got = await page(path);
      if (!got) { console.log("not kept", path); continue; }
      const name = path.slice(1) || "index";
      await save(PLAIN.has(path) ? `${name}.html` : `_kept/${name.replaceAll("/", "~")}.html`, got.text);
      kept++;
      const part = NO_PART.has(path) ? null : await page(path, true);
      if (part) { await save(`_part/${path.slice(1) || "home"}.rsc`, part.text); parts++; }
    }
  }),
);
// Files answer with the same protection as the pages themselves.
const same = ["content-security-policy", "x-frame-options", "referrer-policy", "permissions-policy", "cross-origin-opener-policy", "strict-transport-security"];
await appendFile(`${files}/_headers`, `\n/_kept/*\n  X-Robots-Tag: noindex\n/_part/*\n  Content-Type: text/x-component\n  X-Robots-Tag: noindex\n/*\n${same.filter((h) => home.headers.get(h)).map((h) => `  ${h}: ${home.headers.get(h)}`).join("\n")}\n`);
console.log(`${kept} pages kept, ${parts} ways to them`);
if (!home.headers.get("content-security-policy") || kept < 10) process.exit(1);
