import { getListings, SITE_URL } from "@/lib/catalogue";

// Made when it is asked for: the listings are in the database, which is not there while the website is built.
export const dynamic = "force-dynamic";

/** The pages of single listings, the latest changes first. The rest is in the sitemap of the site itself. */
export async function GET() {
  const listings = await getListings();
  // An empty list would tell search engines that the pages are gone. This tells them to come back.
  if (!listings.length) return new Response("Try again later.", { status: 503, headers: { "Retry-After": "600", "Cache-Control": "no-store" } });
  const text = new TextEncoder();
  let at = 0;
  // In parts: as one text it would take more memory than the server has to spare.
  const parts = new ReadableStream<Uint8Array>({
    start: (to) => to.enqueue(text.encode('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')),
    pull(to) {
      const some = listings.slice(at, (at += 1000)).map((line) => {
        const [slug, day] = line.split(" ");
        return `<url><loc>${SITE_URL}/r/${encodeURIComponent(slug)}</loc>${day ? `<lastmod>${day}</lastmod>` : ""}</url>\n`;
      });
      to.enqueue(text.encode(some.length ? some.join("") : "</urlset>\n"));
      if (!some.length) to.close();
    },
  });
  return new Response(parts, { headers: { "Content-Type": "application/xml; charset=utf-8", "Cache-Control": "public, s-maxage=3600" } });
}
