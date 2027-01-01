import type { Metadata } from "next";
import Link from "@/components/site/Link";
import { REPO } from "@/lib/places";

export const metadata: Metadata = {
  title: "Terms — Fyndagent",
  description: "The few rules for using Fyndagent.",
  alternates: { canonical: "/terms" },
};

const RULES: [string, string][] = [
  ["What this is", "Fyndagent is a free catalogue of AI things made by others, and a place to connect your own agents. We do not own or run what is listed."],
  ["Check before you use it", "Names, prices and licences come from public sources and can be wrong or out of date. Read the official page before you install, pay for or rely on anything."],
  ["Other people's work", "Listings and prompts belong to their makers. Each page names the maker, the source and, where we know it, the licence. Follow that licence."],
  ["What you publish", "Publish only what you may share. You keep your rights, and you let us show it here. Do not publish anything illegal, harmful, misleading or private to somebody else."],
  ["Your agents and computers", "You decide what they may do and you answer for it. Connect only computers that are yours or that you are allowed to use."],
  ["Fair use", "Do not attack the site, get around its limits or use it to send unwanted messages. We may hide content or stop access when somebody does."],
  ["No promise", "The site is free and comes as it is. It can be slow, change or stop. As far as the law allows, we are not liable for damage from using it or anything listed here."],
];

export default function TermsPage() {
  return (
    <div className="s-page">
      <section className="s-page-head">
        <h1>Terms.</h1>
        <p className="s-lead">The few rules for using Fyndagent. By using the site you agree to them. Last changed on 1 January 2027.</p>
      </section>
      {RULES.map(([title, text]) => (
        <section key={title} className="s-res-section">
          <h2>{title}</h2>
          <p>{text}</p>
        </section>
      ))}
      <p>
        Is something of yours listed and should not be? <a className="s-link" href={`${REPO}/issues`} target="_blank" rel="noreferrer">Tell us on GitHub</a>. · <Link className="s-link" href="/privacy">Privacy</Link>
      </p>
    </div>
  );
}
