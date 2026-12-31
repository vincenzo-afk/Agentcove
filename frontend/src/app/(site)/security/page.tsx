import type { Metadata } from "next";
import Link from "@/components/site/Link";
import { Unavailable } from "@/components/catalogue/Unavailable";
import { getSecurityFlagged } from "@/lib/intel";

// From the database, which is not there while the website is built: a page made then would say 0.
export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Security reports — Agentcove",
  description: "Resources where an automated security check found a problem, such as known advisories for the published package.",
  alternates: { canonical: "/security" },
};

export default async function SecurityPage() {
  const data = await getSecurityFlagged();
  if (!data) return <Unavailable />;
  return (
    <div className="s-page">
      <section className="s-page-head">
        <span className="s-eyebrow">Security</span>
        <h1>Problems we found.</h1>
        <p className="s-lead">
          We test some of the listings. The ones that failed a test are shown here. If something is missing from this page, that does not
          mean it is safe: we may not have tested it yet. Open any listing to see what was tested.
        </p>
        <p className="s-toolbar">
          <Link href="/security/overview" className="s-btn s-btn-sm">Protect your agents</Link>
          <Link href="/security/check" className="s-btn s-btn-sm s-btn-ghost">Check a text</Link>
        </p>
      </section>
      {data.items.length === 0 ? (
        <p className="s-muted">Nothing we tested has a failed check right now.</p>
      ) : (
        <ul className="s-feed">
          {data.items.map((r) => (
            <li key={r.slug}>
              <Link className="s-link" href={`/security/${r.slug}`}>{r.name}</Link>
              <p className="s-muted">
                {r.flagged} failed · {r.checked} of {r.checks.length} checks run
              </p>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
