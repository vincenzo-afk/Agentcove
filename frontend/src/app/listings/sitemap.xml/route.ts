import { getSitemap, SITE_URL } from "@/lib/catalogue";

// Made when it is asked for: the listings are in the database, which is not there while the website is built.
export const dynamic = "force-dynamic";

/** The pages of single listings, the latest changes first. The rest is in the sitemap of the site itself. */
export async function GET() {
  const listings = (await getSitemap())?.resources;
  // An empty list would tell search engines that the pages are gone. This tells them to come back.
  if (!listings?.length) return new Response("Try again later.", { status: 503, headers: { "Retry-After": "600", "Cache-Control": "no-store" } });
  const rows = listings.map((r) => `<url><loc>${SITE_URL}/r/${encodeURIComponent(r.slug)}</loc>${r.updated_at ? `<lastmod>${new Date(r.updated_at).toISOString()}</lastmod>` : ""}</url>`);
  return new Response(`<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${rows.join("\n")}\n</urlset>\n`, {
    headers: { "Content-Type": "application/xml; charset=utf-8", "Cache-Control": "public, s-maxage=3600" },
  });
}
