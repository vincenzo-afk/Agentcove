"use client";

import Link from "@/components/site/Link";
import { useEffect } from "react";
import { oneOf } from "@/lib/plain";
import { forget, remember, useLook, useSeen } from "@/lib/look";

type Topic = { slug: string; name: string; body: string; count?: number };

/** What this visitor chose and opened, first on the home page. Nothing at all for somebody new. */
export function Yours({ topics }: { topics: Topic[] }) {
  const look = useLook();
  const seen = useSeen();
  const mine = look.topics.flatMap((slug) => topics.find((t) => t.slug === slug) ?? []);
  if (!mine.length && !seen.length) return null;
  return (
    <section className="s-section s-yours" aria-label="Yours">
      {mine.length > 0 && (
        <>
          <h2>Yours</h2>
          <div className="s-cat-grid">
            {mine.map((t) => (
              <Link key={t.slug} href={`/explore/${t.slug}`} className="s-cat" data-hover>
                <h3>{t.name}</h3>
                <p>{t.body}</p>
                {t.count ? <span className="s-cat-count">{t.count.toLocaleString("en-GB")} to choose from</span> : null}
              </Link>
            ))}
          </div>
        </>
      )}
      {seen.length > 0 && (
        <>
          <div className="s-yours-head">
            <h2>Opened lately</h2>
            <button type="button" className="s-look-link" onClick={forget}>
              Clear
            </button>
          </div>
          <ul className="s-yours-seen">
            {seen.map((s) => (
              <li key={s.slug}>
                <Link href={`/r/${s.slug}`} prefetch={false} data-hover>
                  <b>{s.title}</b>
                  <small>{oneOf(s.kind)}</small>
                </Link>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

/** Notes, in this browser only, that a listing was opened. */
export function Opened({ slug, title, kind }: { slug: string; title: string; kind: string }) {
  useEffect(() => remember({ slug, title, kind }), [slug, title, kind]);
  return null;
}
