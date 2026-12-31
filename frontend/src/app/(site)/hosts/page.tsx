import type { Metadata } from "next";
import Link from "@/components/site/Link";
import { Unavailable } from "@/components/catalogue/Unavailable";
import { Chips, Pager, ResultsBar, SearchForm } from "@/components/intel/Pager";
import { getHosts, pages, usd, type Search } from "@/lib/intel";

export const metadata: Metadata = {
  title: "Who hosts which AI model, and for how much — Fyndagent",
  description: "Compare the companies that run an AI model for you: price per million tokens, how much text it takes at once and where to sign up.",
  alternates: { canonical: "/hosts" },
};

export default async function HostsPage({ searchParams }: { searchParams: Promise<Search> }) {
  const params = await searchParams;
  const data = await getHosts(params);
  if (!data) return <Unavailable />;
  return (
    <div className="s-page">
      <section className="s-page-head">
        <span className="s-eyebrow">Hosts</span>
        <h1>Same model, many hosts, very different prices.</h1>
        <p className="s-lead">
          {data.companies.toLocaleString("en-GB")} companies run AI models for you. Pick a model to see all of them side by side, the cheapest first. Prices are in US
          dollars per million tokens, about 750,000 English words.
        </p>
        <SearchForm base="/hosts" params={params} placeholder="Model or company, e.g. glm, gpt, groq" keep={["sort", "weights"]} />
        <Chips look="tabs" base="/hosts" params={params} name="weights" label="Access" options={[["open", "Open"], ["closed", "Closed"]]} />
      </section>

      <ResultsBar total={data.total} noun={data.total === 1 ? "model" : "models"}>
        <Chips
          look="sort"
          base="/hosts"
          params={{ ...params, sort: params.sort || "hosts" }}
          name="sort"
          label="Order"
          allLabel={null}
          options={[["hosts", "Most hosts"], ["price", "Cheapest"], ["context", "Longest text"], ["name", "Name"]]}
        />
      </ResultsBar>
      {data.items.length ? (
        <div className="s-itable-wrap">
          <table className="s-itable">
            <thead>
              <tr>
                <th>Model</th>
                <th>Hosts</th>
                <th>Reading from</th>
                <th>Writing, same host</th>
                <th>Tokens at once</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((m) => (
                <tr key={m.key}>
                  <td>
                    <Link className="s-link" href={`/hosts/${m.key}`}>
                      {m.name}
                    </Link>
                    <div className="s-muted">{m.open_weights ? "Open weights" : "Closed"}</div>
                  </td>
                  <td className="is-num">{m.hosts}</td>
                  <td className="is-num">
                    {m.cheapest ? usd(m.cheapest.input) : "—"}
                    {m.cheapest && <div className="s-muted">{m.cheapest.host}</div>}
                  </td>
                  <td className="is-num">{m.cheapest && m.cheapest.output !== null ? usd(m.cheapest.output) : "—"}</td>
                  <td className="is-num">{m.context ? m.context.toLocaleString("en-GB") : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="s-empty">
          Nothing matches. <Link href="/hosts">See all models</Link>.
        </p>
      )}
      <Pager base="/hosts" params={params} page={data.page} pages={pages(data)} />
      <p className="s-muted">
        Source:{" "}
        <a className="s-link" href={data.source.url} rel="noopener noreferrer" target="_blank">
          {data.source.name}
        </a>{" "}
        ({data.source.license}), read every six hours. We have not tested these companies. Before you pay, check the price and who runs the service.
      </p>
    </div>
  );
}
