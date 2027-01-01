# Fyndagent on Cloudflare and Render, for free

| Part | Where | Why there |
| --- | --- | --- |
| What visitors reach, with the website's files | One Cloudflare Worker, `fyndagent` | Free up to 100,000 requests a day; files cost nothing |
| The pages (`frontend/`) and the API with its search file (`backend/`) | One [Render](https://render.com/docs/free) web service, `fyndagent` | The search file is larger than 1 GB and a Worker has 128 MB of memory. Making a page takes 36–47 ms of CPU, more than the 10 ms a free Worker has |
| Accounts and profiles | Aiven (PostgreSQL) and Clerk | |

Visitors only ever talk to Cloudflare. The server answers nobody who does not know the secret it shares with the Worker.

## What the free plans allow

- Cloudflare: 100,000 requests a day and about 10 ms of CPU for each ([limits](https://developers.cloudflare.com/workers/platform/limits/)).
- Render: 512 MB of memory, a tenth of a CPU, 5 GB of traffic a month, and 750 hours a month for all free services of an account
  together (one service, all month). A service sleeps after 15 quiet minutes and takes about a minute to wake; two
  things keep it awake: the Worker's timer asks every five minutes, and `infra/render/wake.sh` lets the service ask for its own public
  address just as often (`KEEP_AWAKE=false` on the service switches that off). One service that never sleeps uses up to 744 of the 750
  hours, so other free services of the same account have almost nothing left: put them elsewhere, or on another plan. Without a payment method nothing can be billed: past a limit the service stops until the next month.
  Render says free services are not meant for production.
- Pages and lists that are the same for everybody are kept near the visitor. A copy older than five minutes is still shown at once and
  renewed behind the visitor's back; for a day it also stands in when the server does not answer.
  Every launch starts with new copies, because their key holds the version. Next.js calls pages it makes on request private; `next.config.js`
  marks those that are the same for everybody with `Vercel-CDN-Cache-Control: public`, and the Worker goes by that. A page that says it could
  not load something (`data-away`) is not kept.
- The launch ends by storing the main pages among the Worker's files (`scripts/snapshots.mjs`), and `fresh.yml` does it again every three hours.

## Many visitors at once

- **Files** are free and unlimited, and reach visitors without the Worker. They are: the main pages that read nothing behind a `?`
  (`/`, `/start`, `/connect` …), and under `/_part/` what a browser needs to go from one page to another (`src/lib/parts.ts`).
  The other main pages are under `/_kept/` and are given out by the Worker until a place has its own copy.
- **Searches**: however it is typed (`Voice  Agent`, `voice agent`) and whichever page it is typed on, it is one search with one copy. A search of plain
  words has an address of its own, `/_part/explore/q/voice-agent.rsc`. The searches which the search box suggests (`src/lib/examples.json`) are
  stored at every launch like the main pages, so they never wait for the server.
- **The Worker** counts: lists, searches, pages of single listings, the API and `/mcp`. 100,000 a day.
- **The server** makes only what nobody has asked for lately. `infra/render/nginx.conf` lets in 30 pages and 60 answers at once; whoever
  does not fit in is told "Many people are here right now" and the page opens by itself a little later.
- **MCP**: an answer that the server marks with `X-Fyndagent-Same: 1` (public, read-only, no key) is kept for everybody who asks the same.
- `/_page/<page>` is a main page as the server makes it now, for the script that stores them.

Every pull request is tried with 10,000 simulated visitors who arrive within three minutes (`frontend/scripts/crowd.mjs`), against a server with a
tenth of a CPU and 512 MB. The script refuses `https://` addresses: trying it on the live site would use up the day's requests.

What code cannot lift:

| Limit | Reached at about | Way out |
| --- | --- | --- |
| Accounts: a development instance of Clerk takes **100 users** | 100 sign-ups | A production instance, which needs a domain of one's own |
| 100,000 Worker requests a day | 10,000 visitors with ten counted requests each | Cloudflare's paid plan |
| 5 GB of traffic a month at Render | depends on how many different things people search for | Render's paid plan |

## Setting it up

1. Repository variables: `SITE_URL` (the public address, without a slash at the end), `CLOUDFLARE_ACCOUNT_ID` and
   `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY`. Run the workflow "Cloudflare" once: it builds the website and keeps it in the release `site`.
2. Render: a web service from `render.yaml`, with the values it asks for. `SITE_URL` is as above; `CORS_ORIGINS` is a list, `["https://…"]`.
3. Repository variables `RENDER_SERVICE_ID` and `SERVER_URL` (the service's `https://….onrender.com`); repository secrets
   `RENDER_API_KEY` and `CLOUDFLARE_API_TOKEN` (from Cloudflare's template "Edit Cloudflare Workers").
4. Worker secrets, with `wrangler secret bulk`: `OAN_SITE_SECRET` and `CRON_SECRET`, the same as on Render.

5. Your own address: in Cloudflare open the Worker, **Settings → Domains & Routes → Add → Custom domain**. The domain has to be a zone of the same account.
   Every Worker also answers at `<name>.<account>.workers.dev`, which is good for trying it first.
6. Visits: in Cloudflare under **Analytics → Web Analytics**, add the address. Nothing has to be built in.

From then on every merge into main that changes the site is deployed on both, and so is every new search file. Database migrations are still run by hand.

## Files

- `frontend/wrangler.jsonc`, `frontend/cloudflare/`: the Worker, with the timer that takes the place of Vercel's schedule
- `render.yaml`, `infra/render/`: the server; nginx in front of the website and the API
- `.github/workflows/cloudflare.yml`: builds and tries it all with the limits above, then deploys main and tells search engines
- `frontend/scripts/indexnow.mjs`: which addresses they are told

## What a launch does

Build the website → run it with a tenth of a CPU and 512 MB → visit it through the Worker, 10,000 visitors in three minutes → keep the website in the release
`site` → start the server on Render and wait until it is live → put the Worker online → look at three pages. It takes about fifteen minutes. If
a step fails, the site that is online stays.

## Giving it another name

The name in `wrangler.jsonc` decides which Worker is deployed, so a new name makes a second Worker beside the first. Give the new one its two
secrets, look at it under its `workers.dev` address, move the custom domain to it, and only then delete the old one: its timer runs until then.
