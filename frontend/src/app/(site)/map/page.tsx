import type { Metadata } from "next";
import { Unavailable } from "@/components/catalogue/Unavailable";
import { Galaxy } from "@/components/site/Galaxy";
import { getCategories } from "@/lib/catalogue";
import { topicName } from "@/lib/plain";

// From the database, which is not there while the website is built.
export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Map — Fyndagent",
  description: "All of AI on one page: every topic as a circle that grows with the number of tools, models and agents in it.",
  alternates: { canonical: "/map" },
};

export default async function MapPage() {
  const data = await getCategories();
  if (!data) return <Unavailable />;
  const topics = data.categories.filter((c) => c.count > 0).map((c) => ({ slug: c.slug, name: topicName(c.slug), count: c.count }));
  return (
    <div className="s-page">
      <section className="s-page-head">
        <span className="s-eyebrow">Map</span>
        <h1>Everything at a glance.</h1>
        <p className="s-lead">
          {data.total_resources.toLocaleString("en-GB")} listings in {topics.length} topics. The larger the circle, the more there is. The sizes are evened out so that you can read them all; the numbers are exact.
        </p>
      </section>
      <Galaxy topics={topics} />
    </div>
  );
}
