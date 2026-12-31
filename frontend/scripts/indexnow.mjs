// Tells Bing, Yandex, Seznam and Naver which pages there are (https://www.indexnow.org). Run after every launch. Only public
// addresses are sent. The file named after the key, in public/, proves that the site is ours. Google does not take part.
import { readdirSync } from "node:fs";

const site = process.argv[2].replace(/\/$/, "");
const key = readdirSync(new URL("../public/", import.meta.url)).find((f) => /^[0-9a-f]{32}\.txt$/.test(f)).slice(0, 32);
const map = await (await fetch(`${site}/sitemap.xml`)).text();
const urlList = [...map.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1].replaceAll("&amp;", "&")).filter((u) => u.startsWith(site)).slice(0, 10_000);
if (!urlList.length) throw new Error("the sitemap is empty");
const answer = await fetch("https://api.indexnow.org/indexnow", {
  method: "POST",
  headers: { "Content-Type": "application/json; charset=utf-8" },
  body: JSON.stringify({ host: new URL(site).host, key, keyLocation: `${site}/${key}.txt`, urlList }),
});
console.log(`${urlList.length} addresses, answer ${answer.status}`);
if (!answer.ok) process.exit(1);
