// Where Cloudflare starts: the website, and in front of it the way to the API.
import "./inside.mjs";
import { askApi, isApi } from "./api.mjs";
import website from "../.open-next/worker.js";

export { Api } from "./api.mjs";
export { DOQueueHandler } from "../.open-next/worker.js";

export default {
  async fetch(request, env, ctx) {
    const address = request.headers.get("CF-Connecting-IP") || "unknown";
    if (isApi(new URL(request.url).pathname)) return askApi(env, request, address);
    const headers = new Headers(request.headers);
    headers.set("X-Forwarded-For", address); // only what Cloudflare saw, not what the caller says
    return website.fetch(new Request(request, { headers }), env, ctx);
  },

  /** Keeps the API awake, and every half hour lets it do what is due. */
  async scheduled(event, env) {
    const due = new Date(event.scheduledTime).getUTCMinutes() % 30 === 0;
    const answer = await askApi(env, new Request(`${env.SITE_URL}/v1/${due && env.CRON_SECRET ? "internal/run-due" : "health"}`,
      { headers: { Authorization: due && env.CRON_SECRET ? `Bearer ${env.CRON_SECRET}` : "" } }), null);
    if (!answer.ok) console.error("timer:", answer.status);
    await answer.body?.cancel();
  },
};
