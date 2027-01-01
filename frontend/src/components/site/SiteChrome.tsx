"use client";

import Link from "@/components/site/Link";
import dynamic from "next/dynamic";
import { usePathname } from "next/navigation";
import { ReactNode, useEffect, useRef, useState } from "react";
import { calm, useLook } from "@/lib/look";
import { FOOTER, type Item, LINKS, MORE, REPO, YOU } from "@/lib/places";
import { watchForCrashes } from "@/lib/crash";
import { askForWholePages } from "@/lib/parts";
import { moveOldSignIns } from "@/lib/session";
import { Board } from "@/components/site/Board";
import { ScrollEffects } from "@/components/site/Effects";
import { Farewell, InLight } from "@/components/site/Farewell";
import { Logo } from "@/components/site/Logo";
import { Signs } from "@/components/site/Live";
import { RouteProgress } from "@/components/site/Loader";

if (typeof window !== "undefined" && process.env.NODE_ENV === "production") {
  askForWholePages();
  watchForCrashes();
}

const LookPanel = dynamic(() => import("@/components/site/Look"), { ssr: false });
const Still = dynamic(() => import("@/components/site/Still"), { ssr: false });
const Living = dynamic(() => import("@/components/site/Living"), { ssr: false });
const Shared = dynamic(() => import("@/components/site/Shared"), { ssr: false });
const Command = dynamic(() => import("@/components/site/Command"), { ssr: false });

function isActive(path: string, link: Item) {
  return path === link.href || path.startsWith(link.href + "/") || (link.also || []).some((p) => path.startsWith(p));
}

function More({ path }: { path: string }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => setOpen(false), [path]);
  useEffect(() => {
    if (!open) return;
    const away = (e: PointerEvent | FocusEvent) => !box.current?.contains(e.target as Node) && setOpen(false);
    const esc = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      setOpen(false);
      box.current?.querySelector("button")?.focus();
    };
    document.addEventListener("pointerdown", away);
    document.addEventListener("focusin", away);
    document.addEventListener("keydown", esc);
    return () => {
      document.removeEventListener("pointerdown", away);
      document.removeEventListener("focusin", away);
      document.removeEventListener("keydown", esc);
    };
  }, [open]);
  const here = MORE.some((g) => g.links.some(([href]) => path === href || path.startsWith(href + "/")));
  return (
    <div className="s-more-menu" ref={box}>
      <button type="button" aria-expanded={open} aria-controls="more-menu" className={here ? "is-active" : ""} onClick={() => setOpen(!open)}>
        More
        <svg viewBox="0 0 10 6" width="10" height="6" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden>
          <path d="m1 1 4 4 4-4" />
        </svg>
      </button>
      <div id="more-menu" className="s-more-panel" hidden={!open}>
        {MORE.map((g) => (
          <section key={g.title}>
            <h2>{g.title}</h2>
            <ul>
              {g.links.map(([href, name, body]) => (
                <li key={href}>
                  <Link href={href} onClick={() => setOpen(false)} aria-current={path === href ? "page" : undefined}>
                    <b>{name}</b>
                    <small>{body}</small>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </div>
  );
}

/** GitHub takes a star only from its own page, so this opens it there. */
function Star({ stars }: { stars: number | null }) {
  return (
    <a href={REPO} target="_blank" rel="noreferrer" className="s-btn s-btn-sm s-btn-ghost s-star" title="Star this project on GitHub">
      <svg viewBox="0 0 16 16" width="16" height="16" fill="currentColor" aria-hidden>
        <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z" />
      </svg>
      Star
      {!!stars && <b aria-label={`${stars} stars so far`}>{stars.toLocaleString("en")}</b>}
    </a>
  );
}

export default function SiteChrome({ children, stars }: { children: ReactNode; stars: number | null }) {
  const path = usePathname();
  const [scrolled, setScrolled] = useState(false);
  const [away, setAway] = useState(false);
  const [open, setOpen] = useState(false);
  const [look, setLook] = useState(false);
  const [command, setCommand] = useState(false);
  useLook(); // puts the visitor's own settings on the page

  useEffect(() => {
    let last = window.scrollY;
    const onScroll = () => {
      const y = window.scrollY;
      setScrolled(y > 12);
      if (Math.abs(y - last) < 8) return; // a trembling finger is not a direction
      setAway(y > last && y > 400);
      last = y;
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);
  useEffect(() => {
    setOpen(false);
    setAway(false);
  }, [path]);
  useEffect(() => void moveOldSignIns(), []);
  useEffect(() => {
    const press = (e: KeyboardEvent) => {
      const bar = (e.ctrlKey || e.metaKey) && !e.shiftKey && !e.altKey && e.key.toLowerCase() === "k";
      const slash = e.key === "/" && !e.ctrlKey && !e.metaKey && !e.altKey && !(e.target as Element).closest?.("input, textarea, select, [contenteditable]");
      if (e.defaultPrevented || !(bar || slash) || document.querySelector("dialog[open]")) return;
      e.preventDefault();
      setCommand(true);
    };
    document.addEventListener("keydown", press);
    return () => document.removeEventListener("keydown", press);
  }, []);
  // Another page comes in softly. Not the first one, which is there already.
  const before = useRef(path);
  useEffect(() => {
    if (before.current === path) return;
    before.current = path;
    if (!calm()) document.getElementById("content")?.animate([{ opacity: 0.15 }, { opacity: 1 }], { duration: 480, easing: "cubic-bezier(0.16, 1, 0.3, 1)" });
  }, [path]);

  // The line under the menu glides to the page that was opened.
  const mark = useRef<{ left: number; width: number } | null>(null);
  useEffect(() => {
    const link = document.querySelector<HTMLElement>(".s-nav nav > a.is-active:not(.s-you)");
    const was = mark.current;
    mark.current = link && link.offsetWidth ? { left: link.offsetLeft, width: link.offsetWidth } : null;
    if (!link || !was || !mark.current || was.left === mark.current.left || calm()) return;
    link.animate([{ transformOrigin: "0 0", transform: `translateX(${was.left - link.offsetLeft}px) scaleX(${was.width / link.offsetWidth})` }, { transformOrigin: "0 0", transform: "none" }], {
      duration: 620, easing: "cubic-bezier(0.22, 1, 0.36, 1)", pseudoElement: "::after",
    });
  }, [path]);

  return (
    <div className="s-root">
      <ScrollEffects />
      <Living />
      <Farewell />
      <Still />
      <Shared />
      <a href="#content" className="s-skip">
        Skip to the page
      </a>
      <header className={`s-nav ${scrolled ? "is-scrolled" : ""} ${away && !open ? "is-away" : ""}`}>
        <Link href="/" className="s-logo" aria-label="Fyndagent home">
          <Logo />
          Fyndagent
        </Link>
        <button className="s-burger" aria-label="Menu" aria-expanded={open} onClick={() => setOpen(!open)}>
          <span />
          <span />
        </button>
        <nav className={open ? "is-open" : ""}>
          {LINKS.map((l) => (
            <Link key={l.href} href={l.href} className={isActive(path, l) ? "is-active" : ""} aria-current={isActive(path, l) ? "page" : undefined}>
              {l.label}
            </Link>
          ))}
          <More path={path} />
          <Signs />
          <button type="button" className="s-look-open" aria-label="Find" aria-haspopup="dialog" aria-keyshortcuts="Control+K /" title="Find anything (Ctrl K)" onClick={() => setCommand(true)}>
            <svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" aria-hidden>
              <circle cx="8.75" cy="8.75" r="5.5" />
              <path d="m13 13 4 4" />
            </svg>
            <span>Find</span>
          </button>
          <button type="button" className="s-look-open" aria-label="Look" aria-haspopup="dialog" title="Colours, text size and more" onClick={() => setLook(true)}>
            <svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden>
              <circle cx="10" cy="10" r="7.25" />
              <path d="M10 2.75a7.25 7.25 0 0 1 0 14.5Z" fill="currentColor" stroke="none" />
            </svg>
            <span>Look</span>
          </button>
          <Link href="/following" className={`s-you ${YOU.some((p) => path.startsWith(p)) ? "is-active" : ""}`} aria-label="Your pages" title="Following, saved, profile and account">
            <svg viewBox="0 0 20 20" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden>
              <circle cx="10" cy="6.75" r="3.5" />
              <path d="M3.25 17.25c.6-3.6 3.3-5.25 6.75-5.25s6.15 1.65 6.75 5.25" strokeLinecap="round" />
            </svg>
            <InLight />
            <span>For you</span>
          </Link>
          <Star stars={stars} />
          <Link href="/share" className="s-btn s-btn-sm">
            Publish
          </Link>
        </nav>
      </header>
      {look && <LookPanel close={() => setLook(false)} />}
      {command && <Command close={() => setCommand(false)} openLook={() => setLook(true)} />}
      <RouteProgress />
      <main id="content">{children}</main>
      <footer className="s-footer">
        <Board />
        <div className="s-footer-cols">
          {FOOTER.map((col) => (
            <nav key={col.title} aria-label={col.title}>
              <h2>{col.title}</h2>
              <ul>
                {col.links.map(([href, label]) => (
                  <li key={href}>
                    {href.startsWith("http") ? (
                      <a href={href} target="_blank" rel="noreferrer">
                        {label}
                      </a>
                    ) : href.endsWith(".xml") ? (
                      <a href={href}>{label}</a>
                    ) : (
                      <Link href={href}>{label}</Link>
                    )}
                  </li>
                ))}
              </ul>
            </nav>
          ))}
        </div>
        <div className="s-footer-row">
          <span>Find, compare and share AI, in plain words.</span>
          <span>
            Every listing links to its official source ·{" "}
            <a href={REPO} target="_blank" rel="noreferrer">
              Open source, star it on GitHub
            </a>{" "}
            · <Link href="/privacy">Privacy</Link> · <Link href="/terms">Terms</Link>
          </span>
        </div>
      </footer>
    </div>
  );
}
