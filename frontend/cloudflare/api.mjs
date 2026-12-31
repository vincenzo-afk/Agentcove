import { Container, getContainer } from "@cloudflare/containers";

/** What the API is told. Everything else that is set for the website stays there. */
const TOLD = ["DATABASE_URL", "JWT_PRIVATE_KEY_PEM", "JWT_PUBLIC_KEY_PEM", "CLERK_SECRET_KEY", "NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY",
  "CRON_SECRET", "OAN_SITE_SECRET", "SITE_URL", "CORS_ORIGINS"];
export const ADDRESS = "X-Agentcove-Address";

/** The API with its search file, one copy for everybody. */
export class Api extends Container {
  defaultPort = 8000;
  sleepAfter = "20m"; // the timer in wrangler.jsonc asks every five minutes, so it only sleeps when that is switched off

  constructor(state, env) {
    super(state, env);
    this.envVars = Object.fromEntries(TOLD.filter((k) => env[k]).map((k) => [k, env[k]]));
  }
}

export const isApi = (path) => path === "/mcp" || path === "/v1" || path.startsWith("/v1/");

/** `address`: who asks, or null when it is one of our own pages. What a visitor sends under that name never gets through. */
export async function askApi(env, request, address) {
  const headers = new Headers(request.headers);
  headers.set(ADDRESS, address ?? "website");
  try {
    return await getContainer(env.API).fetch(new Request(request, { headers }));
  } catch (error) {
    console.error("the API did not answer:", String(error));
    return Response.json({ detail: "Agentcove is starting. Try again in a moment." }, { status: 503, headers: { "Retry-After": "20", "Cache-Control": "no-store" } });
  }
}
