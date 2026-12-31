# Agentcove on Cloudflare and Render, for free

| Part | Where | Why there |
| --- | --- | --- |
| The website (`frontend/`), and the way to `/v1/…` and `/mcp` | One Cloudflare Worker, `agentcove`, built with [OpenNext](https://opennext.js.org/cloudflare) | Free up to 100,000 requests a day; files cost nothing |
| The API (`backend/`) with its search file | One [Render](https://render.com/docs/free) web service, `agentcove-api` | The search file is larger than 1 GB. A Worker has 128 MB of memory, and Cloudflare's containers need the paid plan |
| Accounts and profiles | Aiven (PostgreSQL) and Clerk, as before | |

Visitors only ever talk to Cloudflare. Cloudflare Pages is not used: Cloudflare runs sites that make pages on request on Workers.

## What the free plans allow

- Cloudflare: 100,000 requests a day and about 10 ms of CPU for each ([limits](https://developers.cloudflare.com/workers/platform/limits/)).
- Render: 512 MB of memory, a tenth of a CPU, 750 hours a month (one service all month) and 5 GB of traffic. A service sleeps after
  15 quiet minutes and takes about a minute to wake; the Worker's timer asks every ten minutes. Without a payment method nothing can be
  billed: past a limit the service stops until the next month. Render says free services are not meant for production, and may
  suspend one that itself causes unusually much traffic.
- Pages that are the same for everybody are made while building, every four hours. Lists are kept near the visitor for five minutes.

## Setting it up

1. Render: a web service from `render.yaml`, with the values it asks for. `SITE_URL` is the public address; `CORS_ORIGINS` is a list, `["https://…"]`.
2. Repository variables: `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_SITE_URL` and `API_URL` (without a slash at the end) and `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`.
3. Repository secret `CLOUDFLARE_API_TOKEN`, made from Cloudflare's template "Edit Cloudflare Workers".
4. Worker secrets, with `wrangler secret bulk`: `OAN_SITE_SECRET` and `CRON_SECRET`, the same as on Render.

From then on every merge into main is deployed on both. A new search file reaches Render with its next deployment. Database migrations are still run by hand.

## Files

- `frontend/wrangler.jsonc`, `frontend/open-next.config.ts`: what the Worker has
- `frontend/cloudflare/`: the start of the Worker, the way to the API, and the timer that takes the place of Vercel's schedule
- `render.yaml`, `backend/render.Dockerfile`: the API
- `.github/workflows/cloudflare.yml`: builds and tries both with the limits above, then deploys main
