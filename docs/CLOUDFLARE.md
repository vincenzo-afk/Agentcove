# Agentcove on Cloudflare

One Worker, `agentcove`, answers everything:

| Address | Who answers |
| --- | --- |
| `/v1/…`, `/mcp` | The API (`backend/`), unchanged, in one Cloudflare Container with its search file inside |
| everything else | The website (`frontend/`), built with [OpenNext](https://opennext.js.org/cloudflare) |

Cloudflare Pages is not used: the website makes its pages on request, and Cloudflare runs such sites on Workers.
The database (Aiven) and signing in (Clerk) stay where they are.

## Why a container

The search file is larger than 1 GB and is read by Python. A Worker has 128 MB of memory, a free D1 database holds 500 MB.
Containers are part of the Workers Paid plan only ([prices](https://developers.cloudflare.com/containers/pricing/)).

## Setting it up

1. Repository variables: `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_SITE_URL` (for example `https://agentcove.name.workers.dev`,
   without a slash at the end) and `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`.
2. Repository secret: `CLOUDFLARE_API_TOKEN`, made from Cloudflare's template "Edit Cloudflare Workers", with Containers: Edit added.
3. Worker secrets, with `wrangler secret bulk`: `DATABASE_URL`, `JWT_PRIVATE_KEY_PEM`, `JWT_PUBLIC_KEY_PEM`,
   `CLERK_SECRET_KEY`, `CRON_SECRET`, `OAN_SITE_SECRET`. Without `DATABASE_URL` the site only shows the catalogue.

From then on `.github/workflows/cloudflare.yml` deploys every merge into main, and again when a new search file is ready.
Database migrations are still run by hand.

## Files

- `frontend/wrangler.jsonc`: what the Worker has
- `frontend/cloudflare/`: the start of the Worker, the way to the API, and the timer that takes the place of Vercel's schedule
- `backend/cloudflare.Dockerfile`: the container
