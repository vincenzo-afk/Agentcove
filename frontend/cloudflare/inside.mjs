// Pages ask the API by this site's own address. Going out to the internet and back in for that would cost a second
// request, and all visitors would count as one caller. So such a question goes straight to the container.
// Imported before the website's code, which keeps the fetch it finds when it starts.
import { env } from "cloudflare:workers";
import { askApi, isApi } from "./api.mjs";

const outside = globalThis.fetch;
globalThis.fetch = (input, init) => {
  let url;
  try {
    url = new URL(typeof input === "string" ? input : input instanceof URL ? input.href : input.url);
  } catch {
    return outside(input, init);
  }
  if (url.origin !== new URL(env.SITE_URL).origin || !isApi(url.pathname)) return outside(input, init);
  return askApi(env, new Request(input, init), null);
};
