// What our own pages ask the API goes the same way as what visitors ask, so that the API knows it is us and does not
// count all visitors as one. Imported before the website's code, which keeps the fetch it finds when it starts.
import { env } from "cloudflare:workers";
import { askApi, isApi, outside } from "./api.mjs";

globalThis.fetch = (input, init) => {
  let url;
  try {
    url = new URL(typeof input === "string" ? input : input instanceof URL ? input.href : input.url);
  } catch {
    return outside(input, init);
  }
  if (url.origin !== new URL(env.API_URL).origin || !isApi(url.pathname)) return outside(input, init);
  const asked = typeof input === "object" && !(input instanceof URL) ? input : null;
  return askApi(env, {
    url: url.href,
    method: (init?.method || asked?.method || "GET").toUpperCase(),
    headers: init?.headers || asked?.headers || {},
    body: init?.body ?? asked?.body,
    signal: init?.signal ?? undefined,
  }, null);
};
