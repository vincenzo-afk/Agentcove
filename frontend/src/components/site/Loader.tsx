"use client";

import { usePathname, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useRef, useState, type CSSProperties, type ReactNode } from "react";

import { Logo } from "@/components/site/Logo";

export type Sign = "mark" | "chat" | "people" | "mesh" | "stack" | "radar" | "news" | "link" | "scale";
const late = (i: number) => ({ "--i": i }) as CSSProperties;

/** What is on its way, as a small picture that moves: words being typed, two people finding each other, a search going round. */
function Picture({ sign }: { sign: Exclude<Sign, "mark"> }) {
  return (
    <svg className={`s-sign-pic is-${sign}`} viewBox="0 0 48 48" aria-hidden>
      {sign === "chat" && (
        <>
          <path className="line" d="M8 10h32a3 3 0 0 1 3 3v17a3 3 0 0 1-3 3H20l-8 7v-7H8a3 3 0 0 1-3-3V13a3 3 0 0 1 3-3z" />
          {[15, 24, 33].map((x, i) => <circle key={x} className="dot" cx={x} cy="21.5" r="2.6" style={late(i)} />)}
        </>
      )}
      {sign === "people" && (
        <>
          <path className="line dim" d="M10 24h28" />
          <circle className="dot left" cx="10" cy="24" r="5" />
          <circle className="dot right" cx="38" cy="24" r="5" />
          <circle className="ring" cx="24" cy="24" r="9" />
        </>
      )}
      {sign === "mesh" && (
        <>
          <path className="line dim" d="M10 10h28v28H10z" />
          {[[10, 10], [38, 10], [38, 38], [10, 38]].map(([x, y], i) => <circle key={i} className="dot" cx={x} cy={y} r="4" style={late(i)} />)}
          <circle className="runner" cx="10" cy="10" r="2.4" />
        </>
      )}
      {sign === "stack" && [0, 1, 2].map((i) => <rect key={i} className="card" x="10" y="14" width="28" height="20" rx="3" style={late(i)} />)}
      {sign === "radar" && (
        <>
          <circle className="line dim" cx="24" cy="24" r="19" />
          <circle className="line dim" cx="24" cy="24" r="10" />
          <path className="hand" d="M24 24V5" />
          {[[33, 15], [34, 32], [14, 30]].map(([x, y], i) => <circle key={i} className="dot" cx={x} cy={y} r="2.4" style={late(i)} />)}
        </>
      )}
      {sign === "news" && [10, 19, 28, 37].map((y, i) => <rect key={y} className="row" x="7" y={y} width={[34, 26, 34, 18][i]} height="3.4" rx="1.7" style={late(i)} />)}
      {sign === "link" && (
        <>
          <path className="line left" d="M21 15h-6a9 9 0 0 0 0 18h6" />
          <path className="line right" d="M27 15h6a9 9 0 0 1 0 18h-6" />
          <path className="line pin" d="M17 24h14" />
        </>
      )}
      {sign === "scale" && [9, 18, 27, 36].map((x, i) => <rect key={x} className="bar" x={x} y="8" width="4.6" height="32" rx="2.3" style={late(i)} />)}
    </svg>
  );
}

/**
 * Our own loading signs. Without a name it is the mark, which turns while its three agents light up one after another.
 * CSS only, asleep out of sight, and still when the visitor asked for less motion.
 */
export function Loader({ text = "Loading", big = false, sign = "mark" }: { text?: ReactNode; big?: boolean; sign?: Sign }) {
  return (
    <span className={big ? "s-loader is-big" : "s-loader"} role="status">
      {sign === "mark" ? <Logo busy /> : <Picture sign={sign} />}
      <span>{text}</span>
    </span>
  );
}

/** Card-shaped placeholders whose dots light up in turn, for a grid that is still on its way. */
export function CardsLoading({ n = 6, text = "Loading" }: { n?: number; text?: string }) {
  return (
    <div className="s-ghosts" role="status">
      <span className="sr-only">{text}</span>
      {Array.from({ length: n }, (_, i) => (
        <div key={i} className="s-ghost" style={{ animationDelay: `${i * 110}ms` }} aria-hidden>
          <i />
          <b />
          <b />
          <b />
        </div>
      ))}
    </div>
  );
}

/**
 * The outline of the entries that come next, drawn inside the list itself so they
 * take the very places the real ones will have. Say what is loading beside it.
 */
export function Skeletons({ cards, n = cards ? 6 : 4 }: { cards: boolean; n?: number }) {
  return Array.from({ length: n }, (_, i) => {
    const style = { animationDelay: `${i * 120}ms` };
    return cards ? (
      <div key={`ghost-${i}`} className="s-res s-bones is-lit-across" style={style} aria-hidden>
        <div className="s-res-title">
          <span className="s-res-logo" />
          <div>
            <b />
            <b />
          </div>
        </div>
        <b />
        <b />
        <b />
        <div className="s-res-foot">
          <b />
          <b />
        </div>
      </div>
    ) : (
      <li key={`ghost-${i}`} className="s-feed-item s-bones is-written" style={style} aria-hidden>
        <b />
        <b />
        <b />
        <b />
      </li>
    );
  });
}

/** A whole list, and the filters beside it, that are still on their way. */
export function ListBones() {
  return (
    <div className="s-res-grid" role="status">
      <span className="sr-only">Loading</span>
      <Skeletons cards n={9} />
    </div>
  );
}
export function FilterBones() {
  return (
    <div className="s-filterbox s-filter-bones" aria-hidden>
      {[60, 85, 70, 80, 45, 75, 65].map((w, i) => (
        <b key={i} style={{ width: `${w}%`, animationDelay: `${i * 90}ms` }} />
      ))}
    </div>
  );
}

/** The sign that fits where somebody is going. */
const GOING: [RegExp, Sign][] = [
  [/^\/(chat|prompts)/, "chat"],
  [/^\/(friends|published|publishers|u|p|following|collaborate)(\/|$)/, "people"],
  [/^\/(mesh|map|hosts)/, "mesh"],
  [/^\/(saved|collections|stack|new$|datasets|r\/)/, "stack"],
  [/^\/(explore|free|rent|lucky)/, "radar"],
  [/^\/(news|updates|releases|announcements|research|conferences|hackathons)/, "news"],
  [/^\/(connect|pair|account)/, "link"],
  [/^\/(models|arena|benchmarks|compare|pricing|trends|hardware|reports|model-history)/, "scale"],
];
const signFor = (path: string) => GOING.find(([where]) => where.test(path))?.[1] ?? "mark";

/** For moves made by code (a search, a form), which leave no link click to notice. */
export const announceMove = () => window.dispatchEvent(new Event("fyndagent-move"));

/** Words for somebody who waits: after a while they say why. */
function Patient({ words }: { words: string[] }) {
  const [n, setN] = useState(0);
  useEffect(() => {
    if (n + 1 >= words.length) return;
    const t = setTimeout(() => setN(n + 1), n ? 6000 : 2500);
    return () => clearTimeout(t);
  }, [n, words.length]);
  return (
    <span className="s-patient">
      <span key={n}>{words[n]}</span>
    </span>
  );
}
const SEARCHING = ["Searching", "Still searching", "Nobody asked this lately, so it takes a little longer"];
const OPENING = ["Opening", "Still opening", "It is on its way"];

function Watch() {
  const path = usePathname();
  const query = useSearchParams().toString();
  const [moving, setMoving] = useState<Sign | null>(null);
  const [searching, setSearching] = useState(false);
  const [there, setThere] = useState(0);
  const was = useRef(false);
  was.current = moving !== null;
  useEffect(() => {
    if (was.current) setThere((n) => n + 1); // the line runs to its end
    setMoving(null);
    setSearching(false);
  }, [path, query]);
  // The page itself shows a search that is running, see the end of site.css.
  useEffect(() => {
    const root = document.documentElement;
    if (moving && searching) root.dataset.going = "search";
    return () => void delete root.dataset.going;
  }, [moving, searching]);
  useEffect(() => {
    const start = () => (setMoving("radar"), setSearching(true)); // what code opens is a search
    const onClick = (e: MouseEvent) => {
      if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const a = (e.target as Element | null)?.closest?.("a");
      if (!a?.href || (a.target && a.target !== "_self") || a.hasAttribute("download")) return;
      const to = new URL(a.href, location.href);
      if (to.origin !== location.origin || to.pathname.endsWith(".xml")) return;
      if (to.pathname + to.search !== location.pathname + location.search) setMoving(signFor(to.pathname)), setSearching(to.pathname.startsWith("/explore") && to.searchParams.has("q"));
    };
    document.addEventListener("click", onClick);
    window.addEventListener("fyndagent-move", start);
    return () => {
      document.removeEventListener("click", onClick);
      window.removeEventListener("fyndagent-move", start);
    };
  }, []);
  // A move that was stopped, or went to the same place, must not leave the sign on.
  useEffect(() => {
    if (!moving) return;
    const t = setTimeout(() => setMoving(null), 20_000);
    return () => clearTimeout(t);
  }, [moving]);
  if (!moving) return there ? <i key={there} className="s-topline is-there" aria-hidden /> : null;
  return (
    <>
      <i className="s-topline" aria-hidden />
      <div className="s-moving">
        <Loader text={<Patient key={String(searching)} words={searching ? SEARCHING : OPENING} />} sign={moving} />
      </div>
    </>
  );
}

/** Shows that the next page is on its way. Appears only when it takes longer than a blink. */
export function RouteProgress() {
  return (
    <Suspense fallback={null}>
      <Watch />
    </Suspense>
  );
}
