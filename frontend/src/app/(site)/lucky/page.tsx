import type { Metadata } from "next";
import { Unavailable } from "@/components/catalogue/Unavailable";
import { type Find, Reels } from "@/components/site/Reels";
import { getCategories, searchResources } from "@/lib/catalogue";
import { chance, mix } from "@/lib/chance";
import { oneOf } from "@/lib/plain";

// From the database, which is not there while the website is built.
export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Lucky — Fyndagent",
  description: "Three AI tools, models or agents by chance. Hold the one you like and spin the others again.",
  alternates: { canonical: "/lucky" },
};

const TOPICS = 8; // asked for at once
const EACH = 12;
const DEEP = 12; // pages of the most used listings of a topic to choose from

export default async function LuckyPage() {
  const data = await getCategories();
  if (!data) return <Unavailable />;
  const random = chance(Math.floor(Date.now() / 600_000)); // another choice every ten minutes
  const topics = mix(data.categories.filter((c) => c.count > EACH * DEEP), random).slice(0, TOPICS);
  const lists = await Promise.all(topics.map((c) => searchResources({}, { category: c.slug, sort: "popular", page: String(1 + Math.floor(random() * DEEP)), per_page: String(EACH), facets: "false" })));
  const seen = new Set<string>();
  const finds: Find[] = mix(lists.flatMap((l) => l?.items ?? []), random)
    .filter((r) => r.summary?.length > 20 && !seen.has(r.name.toLowerCase()) && seen.add(r.name.toLowerCase()))
    .map((r) => ({ slug: r.slug, name: r.name, kind: r.resource_type, what: oneOf(r.resource_type), by: r.publisher, text: r.summary.slice(0, 160) }));
  if (finds.length < 9) return <Unavailable />;
  return (
    <div className="s-page">
      <section className="s-page-head">
        <span className="s-eyebrow">Lucky</span>
        <h1>Three finds by chance.</h1>
        <p className="s-lead">Out of the most used listings of {topics.length} topics. Hold what you like, spin the rest again, and open any of them.</p>
      </section>
      <Reels finds={finds} />
    </div>
  );
}
