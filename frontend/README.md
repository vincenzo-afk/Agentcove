# The website

Next.js 15 with the App Router: the public site under `src/app/(site)` and the operator dashboard beside it. What a visitor finds, and the rules for
movement and words, are in [docs/WEBSITE.md](../docs/WEBSITE.md) and [docs/UX_REDESIGN.md](../docs/UX_REDESIGN.md).

```bash
pnpm install
API_BASE_URL=http://localhost:8000/v1 pnpm dev     # http://localhost:3000
```

For real listings without a database, start the API with `python -m app.local` in `backend/`.

| Path | What |
|---|---|
| `src/app/(site)/` | The public pages, and `site.css` with all of their looks |
| `src/app/api/fyndagent/` | The relay that adds the sign-in to requests, so that scripts never see it |
| `src/components/site/` | Header, footer, demonstration, effects |
| `src/components/catalogue/`, `intel/`, `profiles/` | Search and lists, news and prices, people |
| `src/lib/` | Reading the API, plain words (`plain.ts`), the visitor's look (`look.ts`), the demonstration (`demo.ts`) |
| `cloudflare/` | The Worker in front of everything |
| `scripts/` | Small programs for a launch |
| `tests/` | Tests that need no browser |

Before a pull request:

```bash
npx tsc --noEmit && pnpm lint
node --test tests/*.test.mjs
pnpm build
```

