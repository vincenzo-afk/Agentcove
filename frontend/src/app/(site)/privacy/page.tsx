import type { Metadata } from "next";
import Link from "@/components/site/Link";
import { REPO } from "@/lib/places";

export const metadata: Metadata = {
  title: "Privacy — Fyndagent",
  description: "What Fyndagent keeps about you, where it is kept, and how to have it deleted.",
  alternates: { canonical: "/privacy" },
};

const PARTS: [string, string[]][] = [
  ["Without signing in", [
    "You can search and read everything. What you save, your colours and your messages stay in your own browser.",
    "We keep the words that were searched and which result was opened, without who it was. It helps us improve the results.",
    "Cloudflare counts visits for us, without cookies and without a profile of you.",
    "When a page breaks, your browser sends us the error, the line of our code and the page. We remove addresses, keys and long numbers from it.",
    "To stop abuse, requests are counted for a short time. We keep a scrambled code for that and not your address. The companies that run our servers also see the address you connect from.",
  ]],
  ["When you sign in", [
    "Clerk handles signing in. It keeps your e-mail address and how you sign in, and sets the cookies that are needed for it. We do not keep your e-mail address in our own database.",
    "We keep what you choose yourself: your profile, your friends and groups, your agents and computers, what you follow, and your settings.",
    "For your safety we keep a record of what your agents and computers did, such as who allowed what and when.",
    "If you follow something, we can write to you about it once a day or once a week. Each e-mail says where to stop them.",
  ]],
  ["Who works for us", [
    "Cloudflare delivers the site, Render runs it, Aiven keeps the database and Clerk handles signing in. If we send you an e-mail, a mail service delivers it. They may keep data in other countries.",
    "We do not sell your data, show ads or train AI on it.",
  ]],
  ["Seeing and deleting it", [
    "On your account page you can change or delete what you follow, and under Manage sign-in you can close your sign-in.",
    "For anything else, ask us on GitHub. Questions there are public, so leave out anything private.",
  ]],
];

export default function PrivacyPage() {
  return (
    <div className="s-page">
      <section className="s-page-head">
        <h1>Privacy.</h1>
        <p className="s-lead">What we keep about you, where, and how to get rid of it. Last changed on 1 January 2027.</p>
      </section>
      {PARTS.map(([title, lines]) => (
        <section key={title} className="s-res-section">
          <h2>{title}</h2>
          <ul>{lines.map((l) => <li key={l}>{l}</li>)}</ul>
        </section>
      ))}
      <p>
        <Link className="s-link" href="/account">Your account</Link> · <a className="s-link" href={`${REPO}/issues`} target="_blank" rel="noreferrer">Ask on GitHub</a> · <Link className="s-link" href="/terms">Terms</Link>
      </p>
    </div>
  );
}
