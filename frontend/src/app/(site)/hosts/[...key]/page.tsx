import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Unavailable } from "@/components/catalogue/Unavailable";
import { getHostsOf, usd, type Offer } from "@/lib/intel";

type Props = { params: Promise<{ key: string[] }> };
const keyOf = async (params: Props["params"]) => (await params).key.map(decodeURIComponent).join("/");

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const key = await keyOf(params);
  const m = await getHostsOf(key);
  if (!m) return { title: "Hosts — InterAgent Protocol", robots: { index: false } };
  return {
    title: `${m.name}: ${m.hosts} ${m.hosts === 1 ? "host" : "hosts"} compared — InterAgent Protocol`,
    description: `Where to use ${m.name} and what each company charges per million tokens.`,
    alternates: { canonical: `/hosts/${m.key}` },
  };
}

/** Nothing per token often means a monthly plan, so it is not called free. */
const price = (v: number | null) => (v === null ? "Not given" : v === 0 ? "None" : usd(v));

function Row({ o, model }: { o: Offer; model: string }) {
  return (
    <tr>
      <td>
        {o.docs ? (
          <a className="s-link" href={o.docs} rel="noopener noreferrer nofollow" target="_blank">
            {o.host}
          </a>
        ) : (
          o.host
        )}
        {o.name !== model && <div className="s-muted">{o.name}</div>}
      </td>
      <td className="is-num">{price(o.input)}</td>
      <td className="is-num">{price(o.output)}</td>
      <td className="is-num">{o.context ? o.context.toLocaleString("en-GB") : "—"}</td>
      <td>
        <code className="s-mono">{o.model_id}</code>
      </td>
    </tr>
  );
}

export default async function HostsOfPage({ params }: Props) {
  const m = await getHostsOf(await keyOf(params));
  if (m === undefined) return <Unavailable />;
  if (!m) notFound();
  const none = m.offers.some((o) => o.input === 0);
  return (
    <div className="s-page">
      <nav className="s-crumbs" aria-label="Breadcrumb">
        <Link href="/hosts">Hosts</Link> <span>/</span> <span aria-current="page">{m.name}</span>
      </nav>
      <section className="s-page-head">
        <h1>{m.name}</h1>
        <p className="s-lead">
          {m.hosts === 1 ? "One company runs" : `${m.hosts} companies run`} this model for you.
          {m.cheapest && ` The lowest price for reading is ${usd(m.cheapest.input)} per million tokens, at ${m.cheapest.host}.`}
          {m.open_weights && " Its weights are open, so you can also run it yourself."}
        </p>
        <div className="s-toolbar">
          {m.open_weights && (
            <Link className="s-btn s-btn-sm" href="/rent">
              Rent a GPU
            </Link>
          )}
          <Link className="s-btn s-btn-sm s-btn-ghost" href={`/explore/models?q=${encodeURIComponent(m.name)}`}>
            Find the model
          </Link>
        </div>
      </section>
      <div className="s-itable-wrap">
        <table className="s-itable">
          <thead>
            <tr>
              <th>Host</th>
              <th>Reading / 1M</th>
              <th>Writing / 1M</th>
              <th>Tokens at once</th>
              <th>Name to use</th>
            </tr>
          </thead>
          <tbody>
            {m.offers.map((o) => (
              <Row key={o.host_id} o={o} model={m.name} />
            ))}
          </tbody>
        </table>
      </div>
      {none && <p className="s-note">“None” means no price per token. It may be free, or part of a monthly plan.</p>}
      <p className="s-muted">
        Source:{" "}
        <a className="s-link" href={m.source.url} rel="noopener noreferrer" target="_blank">
          {m.source.name}
        </a>{" "}
        ({m.source.license}), read every six hours. We have not tested these companies. A very low price can mean a smaller or slower version of the model.
      </p>
    </div>
  );
}
