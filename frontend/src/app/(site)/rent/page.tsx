import type { Metadata } from "next";
import Link from "@/components/site/Link";
import { Unavailable } from "@/components/catalogue/Unavailable";
import { Chips, Pager, ResultsBar, SearchForm } from "@/components/intel/Pager";
import { day, first, getRent, pages, type Search } from "@/lib/intel";

export const metadata: Metadata = {
  title: "GPU rental prices by the hour — Fyndagent",
  description: "What it costs to rent an H100, H200, RTX 4090 and other GPUs by the hour, compared across clouds, the cheapest first.",
  alternates: { canonical: "/rent" },
};

const KINDS: Record<string, string> = { "on-demand": "Normal", spot: "Spot", marketplace: "Market", community: "Community", secure: "Secure", serverless: "Serverless", reserved: "Reserved" };
const hour = (v: number) => `$${v.toFixed(v < 0.1 ? 3 : 2)}`;

export default async function RentPage({ searchParams }: { searchParams: Promise<Search> }) {
  const params = await searchParams;
  const data = await getRent(params);
  if (!data) return <Unavailable />;
  const bare = !first(params.q) && data.page === 1;
  return (
    <div className="s-page">
      <section className="s-page-head">
        <span className="s-eyebrow">Rent</span>
        <h1>What a GPU costs by the hour.</h1>
        <p className="s-lead">
          Prices of {data.clouds} clouds for one GPU, in US dollars, the cheapest first{data.date && `. Read on ${day(data.date)}`}. Storage and traffic often cost extra.
        </p>
        <SearchForm base="/rent" params={params} placeholder="GPU or cloud, e.g. h100, 4090, runpod" keep={["kind", "memory"]} />
        <Chips look="tabs" base="/rent" params={params} name="memory" label="Memory of the GPU" allLabel="Any size" options={[["16", "16 GB+"], ["24", "24 GB+"], ["48", "48 GB+"], ["80", "80 GB+"], ["180", "180 GB+"]]} />
      </section>

      {bare && data.gpus.length > 0 && (
        <nav className="s-helpers" aria-label="Most offered GPUs">
          {data.gpus.map((g) => (
            <Link key={g.gpu} href={`/rent?q=${encodeURIComponent(g.gpu_name)}`} rel="nofollow">
              <b>{g.gpu_name}</b>
              <strong>from {hour(g.from)}</strong>
              <span>
                {g.cloud} · {g.clouds} {g.clouds === 1 ? "cloud" : "clouds"}
                {g.memory_gb ? ` · ${g.memory_gb} GB` : ""}
              </span>
            </Link>
          ))}
        </nav>
      )}

      <ResultsBar total={data.total} noun={data.total === 1 ? "price" : "prices"}>
        <Chips look="sort" base="/rent" params={params} name="kind" label="Kind" options={Object.entries(KINDS)} />
      </ResultsBar>
      {data.items.length ? (
        <div className="s-itable-wrap">
          <table className="s-itable">
            <thead>
              <tr>
                <th>GPU</th>
                <th>Cloud</th>
                <th>One hour</th>
                <th>Kind</th>
                <th>Memory</th>
              </tr>
            </thead>
            <tbody>
              {data.items.map((o) => (
                <tr key={`${o.cloud_id} ${o.gpu} ${o.kind}`}>
                  <td>
                    {o.gpu_name}
                    {o.min_gpus > 1 && <div className="s-muted">at least {o.min_gpus} together</div>}
                  </td>
                  <td>
                    <a className="s-link" href={o.url} rel="noopener noreferrer nofollow" target="_blank">
                      {o.cloud}
                    </a>
                  </td>
                  <td className="is-num">
                    {hour(o.usd_hour)}
                    {o.old && o.checked && <div className="s-muted">on {day(o.checked)}</div>}
                  </td>
                  <td>
                    {KINDS[o.kind] ?? o.kind}
                    {o.months && <div className="s-muted">for {o.months} {o.months === 1 ? "month" : "months"}</div>}
                  </td>
                  <td className="is-num">{o.memory_gb ? `${o.memory_gb} GB` : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <p className="s-empty">
          Nothing matches. <Link href="/rent">See all prices</Link>, or look at <Link href="/free-compute">free computers</Link>.
        </p>
      )}
      <Pager base="/rent" params={params} page={data.page} pages={pages(data)} />
      <p className="s-muted">
        Spot machines are cheaper but can be taken away at any time. Market and community machines belong to other people. Reserved prices need a contract. The link behind a cloud is where the price was read. GPU rental price data by{" "}
        <a className="s-link" href={data.source.url} rel="noopener noreferrer" target="_blank">
          {data.source.name}
        </a>
        , {data.source.license}.
      </p>
    </div>
  );
}
