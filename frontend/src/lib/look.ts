"use client";

/**
 * How the site looks for this visitor. Kept in this browser only; nothing is sent to the server.
 * Every choice becomes a data attribute on <html>, and site.css does the rest.
 */
import { useSyncExternalStore } from "react";
import { CHOICES, LOOK_KEY } from "@/lib/look-early";
import { STYLE } from "@/lib/look-share";

export type Choice = keyof typeof CHOICES;
export type Look = { [K in Choice]: (typeof CHOICES)[K][number] } & { topics: string[]; remember: boolean };

export interface Seen {
  slug: string;
  title: string;
  kind: string;
}

const KEY = LOOK_KEY;
const SEEN = "oan.seen.v1";
export const MOST_TOPICS = 8;
const MOST_SEEN = 6;
const PLAIN: Look = { theme: "dark", size: "normal", space: "normal", list: "cards", motion: "auto", cursor: "ours", pictures: "grey", ink: "white", letters: "sans", corners: "round", backdrop: "plain", topics: [], remember: true };
const NONE: Seen[] = [];

/** Whatever was stored, in the shape the pages rely on. */
export function shapeLook(raw: unknown): Look {
  const r = (raw && typeof raw === "object" ? raw : {}) as Record<string, unknown>;
  const out: Record<string, unknown> = { ...PLAIN };
  for (const k of Object.keys(CHOICES) as Choice[]) if ((CHOICES[k] as readonly unknown[]).includes(r[k])) out[k] = r[k];
  if (Array.isArray(r.topics)) out.topics = Array.from(new Set(r.topics.filter((t): t is string => typeof t === "string" && /^[a-z-]{2,40}$/.test(t)))).slice(0, MOST_TOPICS);
  if (r.remember === false) out.remember = false;
  return out as Look;
}

export function shapeSeen(raw: unknown): Seen[] {
  if (!Array.isArray(raw)) return NONE;
  return raw.filter((x): x is Seen => !!x && [x.slug, x.title, x.kind].every((v) => typeof v === "string" && v.length < 300)).slice(0, MOST_SEEN);
}

const read = (key: string) => {
  try {
    return JSON.parse(localStorage.getItem(key) || "null");
  } catch {
    return null;
  }
};
const write = (key: string, value: unknown) => {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(value));
  } catch {
    /* no room or not allowed: it still counts until the page closes */
  }
};

let look: Look | null = null;
let seen: Seen[] | null = null;
let ready = false;
let tone = "";
const listeners = new Set<() => void>();
const now = () => (look ??= shapeLook(read(KEY)));
const seenNow = () => (seen ??= shapeSeen(read(SEEN)));

/** The settings of the computer or phone ask for less movement. */
const asksForLess = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

function paint() {
  tone = "";
  const d = document.documentElement.dataset;
  const l = now();
  for (const k of Object.keys(CHOICES) as Choice[]) {
    if (k === "theme" || k === "motion") continue;
    if (l[k] === PLAIN[k]) delete d[k];
    else d[k] = l[k];
  }
  if (l.theme === "light" || (l.theme === "auto" && matchMedia("(prefers-color-scheme: light)").matches)) d.theme = "light";
  else delete d.theme;
  d.motion = l.motion === "calm" || (l.motion === "auto" && asksForLess()) ? "calm" : "full";
}
const tell = () => {
  paint();
  listeners.forEach((f) => f());
};

/** Follows the computer's own settings for light or dark and for movement, and the site's other open tabs. */
function start() {
  if (ready) return;
  ready = true;
  matchMedia("(prefers-color-scheme: light)").addEventListener("change", tell);
  matchMedia("(prefers-reduced-motion: reduce)").addEventListener("change", tell);
  window.addEventListener("storage", (e) => {
    if (e.key !== null && e.key !== KEY && e.key !== SEEN) return;
    look = seen = null;
    tell();
  });
  paint();
}

export function setLook(change: Partial<Look>) {
  look = shapeLook({ ...now(), ...change });
  write(KEY, look);
  if (!look.remember) forget();
  tell();
}
/** The same, but the new look spreads over the page from where it was chosen. */
export function spreadLook(change: Partial<Look>, from: Element) {
  const page = document as Document & { startViewTransition?: (change: () => void) => { ready: Promise<void> } };
  if (calm() || !page.startViewTransition) return setLook(change);
  const box = from.getBoundingClientRect();
  const [x, y] = [box.left + box.width / 2, box.top + box.height / 2];
  const far = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
  document.documentElement.classList.add("is-spreading");
  const run = page.startViewTransition(() => setLook(change));
  const done = () => document.documentElement.classList.remove("is-spreading");
  run.ready.then(
    () =>
      document.documentElement
        .animate({ clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${far}px at ${x}px ${y}px)`] }, { duration: 750, easing: "cubic-bezier(0.22, 1, 0.36, 1)", pseudoElement: "::view-transition-new(root)" })
        .finished.then(done, done),
    done,
  );
}
/** A new combination every time. Sizes, movement and topics stay as they are: those are needs, not taste. */
export function surprise(): Partial<Look> {
  const was = now();
  const out: Record<string, string> = {};
  for (const k of STYLE) {
    const other = CHOICES[k].filter((v) => v !== "auto" && (k === "backdrop" || v !== was[k]));
    out[k] = other[Math.floor(Math.random() * other.length)];
  }
  return out as Partial<Look>;
}
export function resetLook() {
  look = PLAIN;
  write(KEY, null);
  tell();
}
export function remember(item: Seen) {
  if (!now().remember) return;
  seen = shapeSeen([item, ...seenNow().filter((x) => x.slug !== item.slug)]);
  write(SEEN, seen);
  listeners.forEach((f) => f());
}
export function forget() {
  seen = NONE;
  write(SEEN, null);
  listeners.forEach((f) => f());
}

const subscribe = (f: () => void) => {
  start();
  listeners.add(f);
  return () => void listeners.delete(f);
};
export const useLook = () => useSyncExternalStore(subscribe, now, () => PLAIN);
export const useSeen = () => useSyncExternalStore(subscribe, seenNow, () => NONE);
/** True while the page is white. */
export const useLight = () => useSyncExternalStore(subscribe, isLight, () => false);

export const isLight = () => typeof document !== "undefined" && document.documentElement.dataset.theme === "light";
/** The colour of lines and dots drawn on a canvas, as "r,g,b". site.css says which; asked once after every change. */
export const ink = () => {
  if (tone) return tone;
  const root = typeof document === "undefined" ? null : document.querySelector(".s-root");
  const parts = root ? getComputedStyle(root).getPropertyValue("--ink").trim().split(/\s+/) : [];
  return (tone = parts.length === 3 ? parts.join(",") : isLight() ? "0,0,0" : "255,255,255");
};
/** Changes whenever something drawn on a canvas has to be drawn again in another colour. */
export const useTone = () => useSyncExternalStore(subscribe, () => `${isLight()}${now().ink}`, () => "");
/** Less movement: chosen here, or asked for by the computer when nothing was chosen here. */
export const calm = () => typeof document !== "undefined" && document.documentElement.dataset.motion === "calm";
/** The same for a component, which is drawn again when it changes. */
export const useCalm = () => useSyncExternalStore(subscribe, calm, () => false);
/** True while the page is calm only because the computer asks for it, and nobody has chosen. */
export const useStilled = () => useSyncExternalStore(subscribe, () => now().motion === "auto" && asksForLess(), () => false);
