# Agentcove on Cloudflare and Render, for free

| Part | Where | Why there |
| --- | --- | --- |
| What visitors reach, with the website's files | One Cloudflare Worker, `agentcove` | Free up to 100,000 requests a day; files cost nothing |
| The pages (`frontend/`) and the API with its search file (`backend/`) | One [Render](https://render.com/docs/free) web service, `agentcove` | The search file is larger than 1 GB and a Worker has 128 MB of memory. Making a page takes 36–47 ms of CPU, more than the 10 ms a free Worker has |
| Accounts and profiles | Aiven (PostgreSQL) and Clerk | |

Visitors only ever talk to Cloudflare. The server answers nobody who does not know the secret it shares with the Worker.

## What the free plans allow

- Cloudflare: 100,000 requests a day and about 10 ms of CPU for each ([limits](https://developers.cloudflare.com/workers/platform/limits/)).
- Render: 512 MB of memory, a tenth of a CPU, 5 GB of traffic a month, and 750 hours a month for all free services of an account
  together (one service, all month). A service sleeps after 15 quiet minutes and takes about a minute to wake; the Worker's timer
  asks every ten minutes. Without a payment method nothing can be billed: past a limit the service stops until the next month.
  Render says free services are not meant for production.
- Pages and lists that are the same for everybody are kept near the visitor. A copy older than five minutes is still shown at once and
  renewed behind the visitor's back; for a day it also stands in when the server does not answer.

## Setting it up

1. Repository variables: `SITE_URL` (the public address, without a slash at the end), `CLOUDFLARE_ACCOUNT_ID` and
   `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`. Run the workflow "Cloudflare" once: it builds the website and keeps it in the release `site`.
2. Render: a web service from `render.yaml`, with the values it asks for. `SITE_URL` is as above; `CORS_ORIGINS` is a list, `["https://…"]`.
3. Repository variables `RENDER_SERVICE_ID` and `SERVER_URL` (the service's `https://….onrender.com`); repository secrets
   `RENDER_API_KEY` and `CLOUDFLARE_API_TOKEN` (from Cloudflare's template "Edit Cloudflare Workers").
4. Worker secrets, with `wrangler secret bulk`: `OAN_SITE_SECRET` and `CRON_SECRET`, the same as on Render.

From then on every merge into main that changes the site is deployed on both, and so is every new search file. Database migrations are still run by hand.

## Files

- `frontend/wrangler.jsonc`, `frontend/cloudflare/`: the Worker, with the timer that takes the place of Vercel's schedule
- `render.yaml`, `infra/render/`: the server; nginx in front of the website and the API
- `.github/workflows/cloudflare.yml`: builds and tries it all with the limits above, then deploys main
