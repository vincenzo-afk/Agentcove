import { unstable_noStore as noStore } from "next/cache";
import Link from "@/components/site/Link";
import { Reload } from "@/components/site/Reload";

/* `data-away` tells the Worker (frontend/cloudflare) not to keep a page with one of these. */

/** One list could not be loaded; the rest of the page is fine. */
export function Sorry() {
  noStore();
  return (
    <div className="s-empty" data-away="">
      <h3>We could not load this</h3>
      <p>It is a problem on our side, not yours. It usually passes within a minute.</p>
      <Reload />
    </div>
  );
}

/** Shown when nothing could be loaded (not the same as "not found"). */
export function Unavailable() {
  noStore(); // never keep this page: the next visitor asks again
  return (
    <div className="s-page" data-away="">
      <section className="s-page-head">
        <h1>Back in a moment.</h1>
        <p className="s-lead">
          We could not load this page. It is a problem on our side, not yours, and it usually passes within a minute.
        </p>
        <div className="s-toolbar">
          <Reload />
          <Link href="/" className="s-btn s-btn-ghost">
            Go to the start page
          </Link>
        </div>
      </section>
    </div>
  );
}
