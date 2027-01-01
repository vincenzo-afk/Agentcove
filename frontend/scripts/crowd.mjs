// node scripts/crowd.mjs <address> [visitors] [seconds in which they arrive]
// Simulated visitors, for a copy of the site and not for the live one (its free host counts requests). Each opens the first page, goes
// on to a list, searches, and every fifth is an AI that asks the MCP server. A visitor who is told that it is full comes again, as the
// page shown then does by itself, and so does one who waited in vain, which a slow computer alone can cause. Ends with an error if anybody
// got a wrong answer or none in the end, or if more than 3 of 100 requests were waited for in vain.
import { readFileSync } from "node:fs";
const [site, people = "10000", within = "60"] = process.argv.slice(2);
if (!site || /^https:/.test(site)) throw new Error("only for a copy of the site on this computer");
const N = Number(people);
const PAGES = "/explore /models /free-apis /start /explore/memory /explore/mcp-servers /explore/voice /news".split(" ");
const SEARCHES = "voice agent|write a book|make a video|free gpu|transcribe a meeting|mcp github|local llm|image editing|code review|translate pdf|music|chatbot for a website|read invoices|web scraping|data analysis|slides|3d model|email assistant|browser agent|customer support".split("|");
const BOX = JSON.parse(readFileSync(new URL("../src/lib/examples.json", import.meta.url), "utf8")).map((q) => q.toLowerCase().replaceAll(" ", "-"));
const QUESTIONS = [{ method: "tools/list" }, ...SEARCHES.slice(0, 8).map((query) => ({ method: "tools/call", params: { name: "search_catalogue", arguments: { query } } }))];
/** The first ones of a list are asked for the most. */
const often = (list, i) => list[Math.floor(list.length * ((i * 0.618034) % 1) ** 2)];
const until = Date.now() + Number(within) * 1000 + 240_000;
const took = {}, told = {}, wrong = {};
let [busy, requests, done, vain] = [0, 0, 0, 0];

async function get(kind, path, init, right) {
  const began = Date.now();
  for (;;) {
    let said = "no answer";
    try {
      requests++;
      const r = await fetch(site + path, { ...init, signal: AbortSignal.timeout(90_000) });
      const text = await r.text();
      if (r.status === 200 && right(text)) {
        (took[kind] ??= []).push(Date.now() - began);
        return;
      }
      said = r.status === 503 ? "full" : `${r.status}: ${text.slice(0, 80)}`;
    } catch (e) {
      said = e.cause?.code || e.name;
    }
    if (said !== "full") told[`${kind} ${said}`] = (told[`${kind} ${said}`] || 0) + 1;
    busy += said === "full";
    vain += said === "TimeoutError";
    if ((said !== "full" && !/^(ECONNRESET|UND_ERR_SOCKET|ETIMEDOUT|TimeoutError)$/.test(said)) || Date.now() > until) {
      wrong[`${kind} ${said}`] = (wrong[`${kind} ${said}`] || 0) + 1;
      return;
    }
    await new Promise((r) => setTimeout(r, 6000 + Math.random() * 4000));
  }
}
const html = { headers: { accept: "text/html" } };
const page = (t) => t.includes("</html>");

async function visitor(i) {
  await new Promise((r) => setTimeout(r, (i / N) * within * 1000));
  if (i % 5 === 4) {
    const ask = { jsonrpc: "2.0", id: i, ...often(QUESTIONS, i) };
    await get("AI", "/mcp", { method: "POST", headers: { "content-type": "application/json", accept: "application/json, text/event-stream" }, body: JSON.stringify(ask) }, (t) => t.includes(`"id":${i},`) && t.includes('"result"'));
  } else {
    await get("first page", "/", html, page);
    await get("list", often(PAGES, i), html, page);
    await get("search", `/explore?q=${encodeURIComponent(often(SEARCHES, i))}`, html, page);
    if (i % 4 === 0) await get("search the box suggests", `/_part/explore/q/${BOX[i % BOX.length]}.rsc`, { headers: { rsc: "1" } }, (t) => t.length > 5000 && t.endsWith("\n"));
    if (i % 100 === 0) await get("search nobody did before", `/explore?q=${i}+agent`, html, page);
  }
  done++;
}
const began = Date.now();
const shown = setInterval(() => console.log(`${Math.round((Date.now() - began) / 1000)}s: ${done} visitors served, ${requests} requests, told "full" ${busy} times`), 15_000);
await Promise.all(Array.from({ length: N }, (_, i) => visitor(i)));
clearInterval(shown);
console.log(`${done} visitors in ${Math.round((Date.now() - began) / 1000)}s, ${requests} requests, told "full" ${busy} times`);
for (const [kind, ms] of Object.entries(took)) {
  ms.sort((a, b) => a - b);
  const at = (p) => `${(ms[Math.floor((ms.length - 1) * p)] / 1000).toFixed(2)}s`;
  console.log(`${kind}: ${ms.length} answered, half within ${at(0.5)}, 95 of 100 within ${at(0.95)}, slowest ${at(1)}`);
}
console.log("The first page is a file the server is never asked for: what it took is the delay of this computer, which plays everybody and Cloudflare too.");
if (Object.keys(told).length) console.log("on the way:", told);
if (vain > requests * 0.03) wrong["waited for in vain"] = vain;
if (Object.keys(wrong).length) { console.log("WRONG", wrong); process.exitCode = 1; }
