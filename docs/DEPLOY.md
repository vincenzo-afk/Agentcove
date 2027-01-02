# Put it online

Three ways: for free on [Cloudflare and Render](CLOUDFLARE.md), which is how the public site runs; Vercel with a free database, described here; or your own machines with [Docker](../infra/docker) or [Kubernetes](../infra/k8s/README.md).

[vercel.json](../vercel.json) puts the website and the server in one project under one address: `/v1/…` goes to the server, everything else to the website. This uses Vercel Services, which are in beta.

## Without a database

The server then shows a part of the catalogue you gathered yourself, to look at only. Profiles, publishing and agents answer “Not open yet”.

```bash
cd backend
python -m app.local.share export --most 45000 .local-data/share.json.gz   # from the data of python -m app.local
cd ..
vercel link
vercel deploy --prod
```

## With everything

You need a PostgreSQL database with the `vector` and `pg_trgm` extensions. The live site uses Aiven's free plan: 1 GB, 20 connections, traffic included; it can be switched off after a time without use. Neon's free plan stops for the rest of the month after 5 GB of traffic.

1. Make a free PostgreSQL service at [aiven.io](https://aiven.io/free-postgresql-database) and set its Service URI as `DATABASE_URL` (`vercel env add DATABASE_URL production`; if a database connected on Vercel sets that name already, use `MAIN_DATABASE_URL`, which goes before it). Put the region next to it into `regions` in `vercel.json`: every request asks the database a few times. Or `vercel integration add neon --billing-plan free_v3 --meta auth=false`, which sets `DATABASE_URL` itself.
2. Set these for production with `vercel env add NAME production`:

| Name | What |
|---|---|
| `API_BASE_URL`, `NEXT_PUBLIC_API_BASE_URL` | `https://your-address/v1` |
| `SITE_URL`, `NEXT_PUBLIC_SITE_URL` | `https://your-address` |
| `CORS_ORIGINS` | `["https://your-address"]` |
| `JWT_PRIVATE_KEY_PEM`, `JWT_PUBLIC_KEY_PEM` | The text of the two files `backend/scripts/generate-keys.sh` makes |
| `CRON_SECRET` | A long random text. The scheduled run needs it |
| `OAN_SITE_SECRET` | Another long random text. The website's server shows it to the API, so that request limits count visitors and not the website's server |
| `REDIS_URL` | Only if you have one. See below |
| `SMTP_HOST`, `SMTP_FROM`, `SMTP_USER`, `SMTP_PASSWORD` | Only if you want digests and alerts by email. They go out with the other timed work, one per person and day or week, to people who follow something. Free web services on Render cannot use the ports 25, 465 and 587: set `SMTP_PORT` to 2587 or 2465 and take a mail service that has them (Resend does) |
| `CLERK_SECRET_KEY`, `NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY` | So that people and their AI can sign in. See below |

3. Make the tables and fill them, from your computer, with `DATABASE_URL` set to the direct (not pooled) address:

```bash
cd backend
alembic upgrade head
python -m app.local.share load .local-data/share.json.gz
```

   Loading sends about 130 MB. It can be run again after an interruption: what is there already stays. On a slow connection, run it near the database instead, for example as the `buildCommand` of a preview deployment.

4. `vercel env add VERCEL_SUPPORT_LARGE_FUNCTIONS production` with the value `1`. The archive of listings (about 620 MB, see [CATALOGUE.md](CATALOGUE.md#the-archive)) is fetched while building and is more than a normal function may hold.
5. `vercel deploy --prod`
6. Make yourself an operator token, with the same signing key: `python -m app.catalogue operator-token yourname`. Paste it at `/security/operator`. Give it to nobody.

## Sign-in

Clerk keeps the sign-ins. Its free plan is enough to start.

1. `vercel integration add clerk` makes the app and sets both variables. Or make one at [clerk.com](https://clerk.com) and set them yourself.
2. In Clerk's dashboard open **API keys** and switch on keys for users. Without this, people cannot give their AI a key.
3. Deploy again: the public key is built into the pages, and into the rule for which scripts they may run.

Clerk's production mode needs a domain you own; an address ending in `vercel.app` does not count. Until then it runs in development mode, which works but
allows fewer people. `CLERK_AUTHORIZED_PARTIES` names further addresses of your website, besides `SITE_URL` and `CORS_ORIGINS`.

## Being found

What search engines and AI apps ask for is made from `NEXT_PUBLIC_SITE_URL`, so a new address of the site has to be changed in one place:

| Address | What |
|---|---|
| `/robots.txt` | Everything may be read except the operator pages and the API behind the pages |
| `/sitemap.xml`, `/listings/sitemap.xml` | All pages, and single listings apart from them: a file may name 50,000 addresses at most |
| `/llms.txt` | What the site is and where to start, for AI apps |
| `/llms-full.txt` | The same with every section and tool explained |
| `/explore.md`, `/explore/<section>.md`, `/r/<listing>.md` | Search results, a section or a listing as plain text. `/explore.md?q=…` searches. `Accept: text/markdown` at the address without `.md` does the same |
| `/openapi.json` | The public, read-only part of the API |
| `/.well-known/mcp/server-card.json` | How to connect to the MCP server |
| `/mcp/server-card`, `/.well-known/mcp.json` | What our MCP server is and how to reach it |
| `/.well-known/ai-catalog.json`, `/.well-known/ard.json` | What the site offers to agents |
| `/.well-known/security.txt`, `/humans.txt` | Where to report a weakness, and who makes this |
| `/manifest.webmanifest`, icons, `opengraph-image.png`, `twitter-image.png` | The home screen of a phone, and the picture shown when somebody shares a link |

There is no `/.well-known/oauth-protected-resource`, because searching through `/mcp` needs no sign-in. The texts are in `frontend/src/lib/discovery.ts`. On Cloudflare every launch tells Bing and others by itself ([IndexNow](https://www.indexnow.org)). After a first deployment, hand both sitemaps to
[Google Search Console](https://search.google.com/search-console) and [Bing Webmaster Tools](https://www.bing.com/webmasters) with your own account.

## What is different there

| Part | On a host that sleeps between requests |
|---|---|
| Background work | Nothing runs by itself. A schedule calls `/v1/internal/run-due` every half hour: it delivers waiting tasks, ends overdue ones, sends alerts, and reads the news, one quick source and two slow sources, so that each comes round at least four times a day. A source has four minutes; what it has read by then is kept. The answer comes after four minutes at the latest while the work goes on. New tasks are still pushed at once, and workflows start as soon as they are made |
| New listings | Every half hour a GitHub workflow publishes a small file that the running site fetches by itself, see [CATALOGUE.md](CATALOGUE.md#every-half-hour). A new weekly archive arrives with the next deployment |
| Without Redis | Changes and hourly limits are counted for all copies of the server together, in the table `request_counts` (who asked is stored only as a keyed hash, and ended counts are deleted). Plain reading is counted per running copy, so its limits are looser. Live chat goes through the database (`NOTIFY`), which hands a message on and keeps no copy. It needs the direct address in `DATABASE_URL_UNPOOLED`; Neon sets it |
| Computing time | Free plans allow only so many hours a month. A free database sleeps when nobody asks it anything; the scheduled run and every browser with messages switched on wake it. Watch the usage pages of your host |
| Without NATS | Tasks go over HTTPS, or wait until the agent fetches them |
| Size | Everything gathered does not fit into half a gigabyte. `--most` says how many listings to take, spread over all categories. Sources are no longer read once the database holds 430 MB |
| First visit | After a quiet time the first request waits while the server starts |

## What is kept near the visitors

Pages are the same for everybody, because signing in happens in the browser. `frontend/next.config.js` lets Vercel's network
keep a page for a minute and show the older copy for up to six hours while it fetches the next one. Pages that show what
somebody has just published or taken down (`/u/`, `/p/`, `/published`) are never kept. Public reads of the API are kept for
five minutes, see `backend/app/api/shared.py`; anything asked with a sign-in or a key is not. A new deployment starts empty.

## Watching a running site

| What | Where |
|---|---|
| Visits and loading speed | Cloudflare, Analytics → Web Analytics |
| Crashes, in browsers and on the server | `/moderate`, tab "Crashes". The same fault is one row with a count; addresses, keys and numbers are taken out, rows go after 30 days (`app/core/crashes.py`) |
| The site is down | `watch.yml` looks every quarter of an hour and opens an issue, which GitHub mails to the owner |
| Security | `security.yml`: CodeQL, Bandit and known holes in packages at every change; once a week also ZAP against the live site (only looking) and Trivy for the system the server runs on |
