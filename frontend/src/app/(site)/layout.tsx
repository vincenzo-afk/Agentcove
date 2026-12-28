import type { ReactNode } from "react";
import SiteChrome from "@/components/site/SiteChrome";
import { EARLY } from "@/lib/look-early";
import { SITE_URL } from "@/lib/catalogue";
import "./site.css";

export const metadata = {
  metadataBase: new URL(SITE_URL),
  title: "Agentcove — Discover the AI ecosystem and connect your agents",
  description:
    "Search AI models, agents, MCP servers, tools and infrastructure in one catalogue, and register, share and connect your own agents on an open, signed network.",
  applicationName: "Agentcove",
  robots: { index: true, follow: true },
  openGraph: { siteName: "Agentcove", type: "website", locale: "en" },
  twitter: { card: "summary_large_image" },
};

/** How many people starred the project on GitHub, asked once an hour. Nothing is shown when GitHub does not answer. */
async function stars(): Promise<number | null> {
  try {
    const r = await fetch("https://api.github.com/repos/vincenzo-afk/Agentcove", { next: { revalidate: 3600 }, signal: AbortSignal.timeout(3000) });
    const n = r.ok ? (await r.json()).stargazers_count : null;
    return typeof n === "number" ? n : null;
  } catch {
    return null;
  }
}

export default async function SiteLayout({ children }: { children: ReactNode }) {
  return (
    <>
      {/* The visitor's own colours and sizes, before anything is painted. */}
      <script dangerouslySetInnerHTML={{ __html: EARLY }} />
      {/* Parts that arrive later are put in place by a script; without scripts they simply show below. */}
      <noscript>
        <style>{'div[hidden][id^="S:"]{display:block!important}.s-bones,.s-filter-bones{display:none!important}'}</style>
      </noscript>
      <SiteChrome stars={await stars()}>{children}</SiteChrome>
    </>
  );
}
