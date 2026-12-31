// Where Cloudflare starts: the website, and in front of it the way to the API.
import "./inside.mjs";
import { askApi, isApi } from "./api.mjs";
import website from "../.open-next/worker.js";

export default {
  async fetch(request, env, ctx) {
    const visitor = request.headers.get("CF-Connecting-IP") || "unknown";
    if (isApi(new URL(request.url).pathname)) return askApi(env, request, visitor);
    const headers = new Headers(request.headers);
    headers.set("X-Forwarded-For", visitor); // only what Cloudflare saw, not what the caller says
    return website.fetch(new Request(request, { headers }), env, ctx);
  },

  /** Keeps the API awake, which its free host puts to sleep after 15 quiet minutes, and every half hour lets it do what is due. */
  async scheduled(event, env) {
    const due = env.CRON_SECRET && new Date(event.scheduledTime).getUTCMinutes() % 30 === 0;
    const answer = await askApi(env, {
      url: `${env.API_URL}/v1/${due ? "internal/run-due" : "catalogue/categories?awake"}`,
      method: due ? "GET" : "HEAD",
      headers: due ? { Authorization: `Bearer ${env.CRON_SECRET}` } : {},
    }, null);
    if (answer.status >= 500) console.error("timer:", answer.status);
    await answer.body?.cancel();
  },
};
