# The website

What a visitor finds, and what whoever changes it should know. Words and layout are in [UX_REDESIGN.md](UX_REDESIGN.md), the listings in
[CATALOGUE.md](CATALOGUE.md).

## Pages

| Place | Pages |
|---|---|
| Find | `/` search and goals · `/start` pick a goal · `/explore` 30 categories with filters · `/collections` · `/compare` · `/stack` plan a set of tools · `/hardware` what runs on your computer · `/publishers` |
| Arena | `/arena` · `/models` · `/benchmarks` · `/compare/models` · `/arena/progress` · `/arena/speed` |
| Free and prices | `/free` · `/free-apis` · `/free-compute` · `/pricing` · `/hosts` · `/rent` |
| New | `/news` · `/announcements` · `/new` · `/trends` · `/reports` · `/releases` · `/research` · `/hackathons` · `/conferences` · `/prompts` · `/datasets` |
| Yours | `/profile` · `/account` · `/saved` · `/following` · `/updates` · `/chat` · `/friends` |
| Work together | `/connect` your AI app · `/mesh` a group of computers · `/collaborate` · `/hub` try an agent · `/share` publish |

## How it works, shown and not told

The window under "How it works" on the first page makes real searches while somebody looks at it (`components/site/Demo.tsx`, `lib/demo.ts`):

- **Never the same twice.** There are 20 searches. The browser remembers which were shown (`oan.demo.v1` in localStorage), and none comes back
  before all others were seen. The order is by chance, and two of the same style do not follow each other if it can be avoided.
- **Five styles**: typed letter by letter; with a slip that is put right; finished from a suggestion; started from a goal; made shorter with a filter.
- **Another result each time.** The hand goes to a different row, not always the first, and what opens is that listing.
- **It is real.** Names, pictures and texts come from the search at that moment. If a search does not answer, the last one stays.
- It waits while the pointer rests on it and stops when it is out of view. "Try this search" opens the same search, "Another" goes on, "Pause" stops it.
  With calm movement it stands still.

To add a search, add a line to `SCENES` in `lib/demo.ts`. `tests/demo.test.mjs` checks the rules above.

## Movement

| Where | What | File |
|---|---|---|
| End of every page | A board of dots: small pictures of what AI does turn into one another, and make room for the pointer | `Board.tsx`, `lib/dots.ts` |
| Cards under "Browse" | A picture in dots for each kind, which swell when the pointer comes | `Dots.tsx` |
| Menu | One line that glides from link to link | `SiteChrome.tsx` |
| From a card to its page | Name and picture travel along | `Living.tsx` |
| While scrolling | Sections arrive once; the header steps aside and comes back | `Effects.tsx` |
| Dark and light | The new colours spread from the button | `lib/look.ts` |
| Sign in and out | A scene of its own | `Gate.tsx`, `Farewell.tsx` |

Rules: things arrive fast and settle slowly, nothing stops dead or jumps, nothing bounces, and nothing draws while it is out of sight. Whoever asks
the computer for less movement, or picks **Calm** under Look, gets a page that stands still. Ask `calm()` before moving anything from a script.

## Look

The half-filled circle in the menu opens the visitor's own settings: dark, light or automatic, text size, spacing, cards or rows, movement, pointer,
topics and history. **Pictures** can be grey, like the site, or in their own colours. All of it stays in the browser.

## Being found, and counting visits

- Search engines get `/sitemap.xml` and `/listings/sitemap.xml`; after every launch `scripts/indexnow.mjs` tells those that take part in
  [IndexNow](https://www.indexnow.org) (Bing, Yandex, Seznam, Naver) which pages there are. Google does not take part and needs its Search Console once.
- AI apps get `/llms.txt` and the files under `/.well-known/`; see [DEPLOY.md](DEPLOY.md#being-found).
- Visits are counted by [Cloudflare Web Analytics](https://developers.cloudflare.com/web-analytics/): no cookies, no profile of anybody. The numbers are
  in the Cloudflare dashboard under Analytics.

## The old names

The project was Agentcove until January 2027, and InterAgent Protocol and OpenAgentNet before. Whoever set something up then has to change nothing:

| Old | Still works |
|---|---|
| github.com/vincenzo-afk/Agentcove | GitHub leads to the new address |
| `did:agentcove:…` | Accepted wherever `did:fyndagent:…` is |
| `AGENTCOVE_…`, `IAP_…` and `OAN_…` settings | Read when the `FYNDAGENT_…` one is missing |
| Commands `agentcove`, `agentcove-mcp`, `agentcove-agent` | Start the new ones |
| Keys in `~/.agentcove`, files in `~/Agentcove` | Keys are copied to the new place; the folder goes on being used |
| `/.well-known/agentcove.txt` as proof for a claim | Accepted |
| `/api/agentcove/…` and the old headers | Led to the new ones |
