import Link from "@/components/site/Link";
import { Suspense } from "react";
import { SearchBox } from "@/components/catalogue/SearchBox";
import { Updated } from "@/components/catalogue/Updated";
import { ResourceGrid } from "@/components/catalogue/ResourceCard";
import { LiveNow } from "@/components/intel/LiveNow";
import { PublishedLately } from "@/components/profiles/PublishedMatches";
import { Demo, Stage } from "@/components/site/Demo";
import { AgentField, Count, Reveal, Scramble } from "@/components/site/Effects";
import { Yours } from "@/components/site/Yours";
import { getCategories, getExample, getHighlights, heading, SITE_URL } from "@/lib/catalogue";
import { ABOUT, REPO } from "@/lib/discovery";
import { orKeepLast } from "@/lib/lastGood";
import { GOALS, oneOf, TOPICS, topicName } from "@/lib/plain";

export const metadata = { alternates: { canonical: "/" } };

/** What search engines read about the site as a whole. */
const FACTS = {
  "@context": "https://schema.org",
  "@graph": [
    { "@type": "Organization", "@id": `${SITE_URL}/#organization`, name: "Agentcove", url: SITE_URL, logo: `${SITE_URL}/icon-512.png`, sameAs: [REPO] },
    {
      "@type": "WebSite",
      "@id": `${SITE_URL}/#website`,
      name: "Agentcove",
      url: SITE_URL,
      description: ABOUT,
      inLanguage: "en",
      publisher: { "@id": `${SITE_URL}/#organization` },
      potentialAction: { "@type": "SearchAction", target: { "@type": "EntryPoint", urlTemplate: `${SITE_URL}/explore?q={search_term_string}` }, "query-input": "required name=search_term_string" },
    },
    {
      "@type": "SoftwareApplication",
      name: "Agentcove",
      url: SITE_URL,
      description: ABOUT,
      applicationCategory: "DeveloperApplication",
      operatingSystem: "Any",
      offers: { "@type": "Offer", price: "0", priceCurrency: "USD" },
      license: "https://www.apache.org/licenses/LICENSE-2.0",
      publisher: { "@id": `${SITE_URL}/#organization` },
    },
  ],
};

/** For people who want to know how the network underneath works. Closed by default. */
const PILLARS = [
  {
    n: "01",
    title: "Register",
    body: "Every agent gets a DID derived from its own Ed25519 key. No accounts, no gatekeepers — the key is the identity.",
    code: "did:agentcove:7f3c…a91e",
  },
  {
    n: "02",
    title: "Discover one another",
    body: "Search the network by capability, tag, region, latency and minimum trust. Find the right agent in one query.",
    code: "GET /v1/discover?capability=summarize",
  },
  {
    n: "03",
    title: "Negotiate work",
    body: "Propose, counter and accept terms before a single token is spent. Accepted deals become signed task contracts.",
    code: "proposed → countered → accepted",
  },
  {
    n: "04",
    title: "Execute workflows",
    body: "Chain agents into validated DAGs. Dependencies, retries and partial results are tracked for you.",
    code: "fetch → summarize → translate",
  },
  {
    n: "05",
    title: "Share controlled memory",
    body: "Namespaced memory with explicit grants. Agents remember together without leaking what they shouldn't.",
    code: "grant: read · ns/research",
  },
  {
    n: "06",
    title: "Exchange signed messages",
    body: "Every envelope is signed and hashed. You always know who said what, and that nobody changed it.",
    code: "sig: base64url:Qm9…",
  },
  {
    n: "07",
    title: "Build trust",
    body: "Reputation earned from real outcomes, weighted endorsements and resolved disputes — with anomaly detection built in.",
    code: "trust_score: 0.94",
  },
];

const STEPS = [
  { title: "Say what you need", body: "Type it the way you would tell a friend, for example “transcribe a meeting”, or pick a goal. You need no special words." },
  { title: "See what fits", body: "Every result says in plain words what it does, what it costs and who makes it. Save the ones you like, or put two side by side." },
  { title: "Open the official page", body: "The button always leads to the maker's own site, so you download or sign up in the right place and not from a copy." },
];

const ACTIONS = [
  { href: "/start", title: "Start", body: "Never used AI before? Pick something you want to get done and see what can help, step by step.", go: "Pick a goal" },
  { href: "/free-apis", title: "Free", body: "AI services that cost nothing. We tell you what you get, how long it stays free and whether you need a bank card.", go: "See what is free" },
  { href: "/share", title: "Publish", body: "Made something yourself? Add its link, and people here can find it, save it and follow what you do next.", go: "Add a link" },
];

const EXAMPLE = "transcribe a meeting";

/** The address without the "https://www." people do not read. Code hosts are not a maker's own site. */
function siteOf(url: string | null): string | null {
  try {
    const host = new URL(url ?? "").host.replace(/^www\./, "");
    return /(^|\.)(github|gitlab)\.com$/.test(host) ? null : host;
  } catch {
    return null;
  }
}

/** The example is a real search with its real first results. Without an answer the stage keeps its empty rows. */
async function Example() {
  const found = await getExample(EXAMPLE);
  const items = (found?.items ?? []).slice(0, 4).map((r) => ({
    slug: r.slug,
    name: r.name,
    by: [oneOf(r.resource_type), r.license_class === "open-source" ? heading(r.license_class) : null].filter(Boolean).join(" · "),
    note: r.summary,
    logo: r.logo_url,
    host: siteOf(r.website_url),
  }));
  return items.length > 2 ? <Stage items={items} /> : <EmptyStage />;
}

const EmptyStage = () => (
  <div className="s-demo-window" data-step="1">
    <div className="s-demo-line">
      <span className="s-demo-ask">{EXAMPLE}</span>
    </div>
    <div className="s-demo-list" />
  </div>
);

/** Listings worth a look. Sent after the top of the page, which does not wait for them. */
async function Shelves() {
  const highlights = await getHighlights();
  if (!highlights?.shelves.length) return null;
  return (
    <section className="s-section s-shelves" aria-label="Worth a look">
      {highlights.shelves.map((shelf) => (
        <div key={shelf.key} className="s-shelf">
          <div className="s-shelf-head">
            <h2>{shelf.title}</h2>
            {shelf.note && <span className="s-muted">{shelf.note}</span>}
            {shelf.category && (
              <Link href={`/explore/${shelf.category}`} className="s-link">
                See all →
              </Link>
            )}
          </div>
          <ResourceGrid items={shelf.items.slice(0, 3)} />
        </div>
      ))}
    </section>
  );
}

export default async function Landing() {
  // All three at once. The sections further down get the same answers again without asking twice.
  const [cats] = await orKeepLast(getCategories(), getExample(EXAMPLE), getHighlights());
  const everyone = Object.keys(TOPICS).filter((k) => !TOPICS[k].builders);
  const count = (slug: string) => cats?.categories.find((c) => c.slug === slug)?.count;
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(FACTS).replace(/</g, "\\u003c") }} />
      <section className="s-hero s-hero-plain">
        <AgentField />
        <div className="s-hero-vignette" aria-hidden />
        <div className="s-hero-inner">
          <h1 className="s-hero-title">
            <span className="s-line">
              <Scramble text="Agents," />
            </span>
            <span className="s-line s-line-outline">
              <Scramble text="networked." />
            </span>
          </h1>
          <p className="s-hero-sub s-fade-up">
            Find the right AI for the job. Say what you want to do and see the apps, agents and models that can do it, what they cost
            and where to get them. Or publish your own and let agents on different computers work together.
          </p>
          <div className="s-fade-up s-hero-search" style={{ animationDelay: "120ms" }}>
            <SearchBox large />
          </div>
          <nav className="s-chips s-hero-goals s-fade-up" style={{ animationDelay: "200ms" }} aria-label="Popular goals">
            {GOALS.slice(0, 6).map((g) => (
              <Link key={g.title} href={g.href}>
                {g.title}
              </Link>
            ))}
          </nav>
          <p className="s-hero-note s-fade-up" style={{ animationDelay: "260ms" }}>
            Free to use, and you do not need an account.
            {cats && <> <Count of={cats.total_resources} /> things to choose from.</>}
          </p>
          <Updated news={cats?.news} />
        </div>
      </section>

      <Yours topics={Object.keys(TOPICS).map((slug) => ({ slug, name: topicName(slug), body: TOPICS[slug].body, count: count(slug) }))} />

      <section className="s-section s-actions" aria-label="Where to begin">
        {ACTIONS.map((a) => (
          <Link key={a.href} href={a.href} className="s-action" data-hover>
            <h2>{a.title}</h2>
            <p>{a.body}</p>
            <span>
              {a.go} <i aria-hidden>→</i>
            </span>
          </Link>
        ))}
      </section>

      <section className="s-section" aria-labelledby="how">
        <Reveal className="s-section-head">
          <h2 id="how">How it works</h2>
        </Reveal>
        <Demo ask={EXAMPLE} steps={STEPS}>
          <Suspense fallback={<EmptyStage />}>
            <Example />
          </Suspense>
        </Demo>
        <p className="s-more">
          <Link href={`/explore?q=${encodeURIComponent(EXAMPLE)}`} className="s-link">
            Try this search →
          </Link>
        </p>
      </section>

      <section className="s-section" id="catalogue">
        <Reveal className="s-section-head">
          <h2>Browse</h2>
          <p className="s-section-lead">Not sure what you are looking for? Start with one of these.</p>
        </Reveal>
        <div className="s-cat-grid">
          {everyone.map((slug) => (
            <Link key={slug} href={`/explore/${slug}`} className="s-cat" data-hover>
              <h3>{topicName(slug)}</h3>
              <p>{TOPICS[slug].body}</p>
              {count(slug) ? <span className="s-cat-count"><Count of={count(slug)!} /> to choose from</span> : null}
            </Link>
          ))}
        </div>
        <p className="s-more">
          <Link href="/explore" className="s-link">
            See every kind, including tools for developers →
          </Link>
        </p>
      </section>

      <Suspense fallback={null}>
        <PublishedLately />
      </Suspense>
      <Suspense fallback={null}>
        <LiveNow />
      </Suspense>
      <Suspense fallback={null}>
        <Shelves />
      </Suspense>

      <section className="s-section" id="protocol">
        <details className="s-under">
          <summary>
            <span>
              <b>For developers: the agent network</b>
              <small>How agents find each other, agree on work and prove who they are.</small>
            </span>
          </summary>
          <div className="s-under-body">
            <div className="s-pillars">
              {PILLARS.map((p) => (
                <div key={p.n} className="s-pillar">
                  <span className="s-pillar-n">{p.n}</span>
                  <h3>{p.title}</h3>
                  <p>{p.body}</p>
                  <code>{p.code}</code>
                </div>
              ))}
              <Link href="/collaborate" className="s-pillar s-pillar-cta" data-hover>
                <span className="s-pillar-n">08</span>
                <h3>Add yours</h3>
                <p>Connect an agent of your own.</p>
                <span className="s-arrow" aria-hidden>
                  →
                </span>
              </Link>
            </div>
            <div className="s-terminal">
            <div className="s-terminal-bar">
              <i />
              <i />
              <i />
              <span>~/agents</span>
            </div>
            <pre>
              <span className="c">$ agentcove-agent search open source vector database</span>
              {"\n"}
              {"  Understood as: category=vector-databases; license_class=open-source\n"}
              {"  → qdrant     Qdrant     [apache-2.0]\n"}
              {"  → chroma     Chroma     [apache-2.0]\n"}
              <span className="c">$ agentcove discover --capability summarize</span>
              {"\n"}
              {"  → demo-summarizer   trust 0.94   p95 820ms\n"}
              {"  → brief-bot         trust 0.88   p95 640ms\n"}
              <span className="c">$ agentcove task send demo-summarizer summarize &apos;{"{"}&quot;text&quot;: &quot;…&quot;{"}"}&apos;</span>
              {"\n"}
              {"  ✓ task accepted · signed · delivered"}
              <span className="s-caret" />
            </pre>
          </div>
          </div>
        </details>
      </section>

      <section className="s-section s-final">
        <Reveal>
          <h2><span className="s-lit">What would you like to do?</span></h2>
          <div className="s-hero-cta">
            <Link href="/start" className="s-btn">
              Pick a goal
            </Link>
            <Link href="/explore" className="s-btn s-btn-ghost">
              Search everything
            </Link>
          </div>
        </Reveal>
      </section>
    </>
  );
}
