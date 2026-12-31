import type { MetadataRoute } from "next";
import { getSitemap, SITE_URL } from "@/lib/catalogue";
import { orKeepLast } from "@/lib/lastGood";

export const revalidate = 3600;

/** The pages of single listings, the latest changes first. The rest is in the sitemap of the site itself. */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const [data] = await orKeepLast(getSitemap());
  return (data?.resources || []).map((r) => ({
    url: `${SITE_URL}/r/${r.slug}`,
    ...(r.updated_at ? { lastModified: new Date(r.updated_at) } : {}),
  }));
}
