/**
 * What the window under "How it works" shows. Every search in it is really made here, and every visit gets another one:
 * they come in five styles, in a new order each time, and none comes back before all the others were shown.
 */
import { heading, type ResourceCard } from "@/lib/catalogue";
import { oneOf } from "@/lib/plain";

/** One real search result, as short as the stage needs it. */
export type Found = { slug: string; name: string; by: string; note: string; logo: string | null; host: string | null };

export type Scene = {
  ask: string;
  /** typed: letter by letter. slip: with a mistake that is put right. finish: the rest is suggested. goal: one of a few is
   *  pressed. narrow: the results are made fewer with a filter. */
  style: "typed" | "slip" | "finish" | "goal" | "narrow";
  category?: string;
  /** What is typed first: the wrong words, or the beginning. */
  first?: string;
  filter?: { label: string; key: string; value: string };
};

export const SCENES: Scene[] = [
  { ask: "transcribe a meeting", style: "typed" },
  { ask: "control my browser", style: "typed" },
  { ask: "automate my email", style: "typed" },
  { ask: "extract tables from pdf", style: "typed" },
  { ask: "tool for logo design", style: "typed" },
  { ask: "ai agent for research", style: "typed" },
  { ask: "speech recognition", first: "speach recog", style: "slip" },
  { ask: "voice assistant for home", first: "voise asist", style: "slip" },
  { ask: "security scanner for ai agents", first: "securty scaner", style: "slip" },
  { ask: "open source vector database", first: "open source vec", style: "finish" },
  { ask: "browser agent", first: "browser ag", style: "finish" },
  { ask: "memory for agents", first: "memory fo", style: "finish" },
  { ask: "customer support chatbot", first: "customer sup", style: "finish" },
  { ask: "email automation", style: "goal" },
  { ask: "chatbot", category: "low-code", style: "goal" },
  { ask: "image generator", category: "tools", style: "goal" },
  { ask: "meeting transcription", style: "goal" },
  { ask: "coding agent", style: "narrow", filter: { label: "Open source", key: "f.license_class", value: "open-source" } },
  { ask: "text to speech", style: "narrow", filter: { label: "Models", key: "category", value: "models" } },
  { ask: "build an app without code", style: "narrow", filter: { label: "Open source", key: "f.license_class", value: "open-source" } },
];

/** What a goal is called on its button. */
export const GOAL_NAMES: Record<string, string> = {
  "email automation": "Automate",
  chatbot: "Chatbots",
  "image generator": "Images",
  "meeting transcription": "Transcribe",
};

/** The next search: one not seen yet, if possible in another style than the last. `seen` holds the places in SCENES, the latest last. */
export function choose(seen: number[], chance = Math.random): number {
  const last = seen.at(-1);
  let left = SCENES.map((_, i) => i).filter((i) => !seen.includes(i));
  if (!left.length) left = SCENES.map((_, i) => i).filter((i) => i !== last);
  const other = left.filter((i) => last === undefined || SCENES[i]?.style !== SCENES[last]?.style);
  const from = other.length ? other : left;
  return from[Math.floor(chance() * from.length)];
}

export const remember = (seen: number[], i: number) => (seen.length >= SCENES.length ? [i] : [...seen.filter((x) => x !== i), i]);

/** Which result is opened: one with a page of its own, and not the place that was pressed last time. */
export function pickOne(items: Found[], last: number, chance = Math.random): number {
  const own = items.map((r, i) => (r.host ? i : -1)).filter((i) => i >= 0);
  const other = own.filter((i) => i !== last);
  const from = other.length ? other : own;
  return from.length ? from[Math.floor(chance() * from.length)] : 0;
}

export type Show = {
  step: 0 | 1 | 2;
  text: string;
  /** The rest of the words, as they are suggested. */
  rest: string;
  rows: "none" | "in" | "out";
  /** Which of the two lists: all results, or those left by the filter. */
  list: 0 | 1;
  hand: "away" | "there" | "down";
  aim: "row" | "chip";
  chosen: boolean;
};
export const START: Show = { step: 0, text: "", rest: "", rows: "none", list: 0, hand: "away", aim: "chip", chosen: false };

/** Somebody typing: a little uneven, slower after a space. */
const pause = (text: string, i: number) => 38 + ((i * 37) % 5) * 9 + (text[i - 1] === " " ? 45 : 0);

/** Everything that happens in one search, each with its time in milliseconds after the start. */
export function script(scene: Scene): { at: number; change: Partial<Show> }[] {
  const out: { at: number; change: Partial<Show> }[] = [];
  let at = 450;
  const later = (ms: number, change: Partial<Show>) => out.push({ at: (at += ms), change });
  const type = (text: string, from = 0) => {
    for (let i = from + 1; i <= text.length; i++) later(pause(text, i), { text: text.slice(0, i) });
  };
  const press = (aim: Show["aim"], then: Partial<Show>) => {
    later(0, { hand: "there", aim });
    later(720, { hand: "down" });
    later(130, then);
  };
  const { ask, first = "", style } = scene;
  if (style === "goal") {
    press("chip", { chosen: true, text: ask });
    later(420, { hand: "away" });
  } else if (style === "slip") {
    type(first);
    later(520, {});
    let same = 0;
    while (first[same] === ask[same]) same++;
    for (let i = first.length - 1; i >= same; i--) later(46, { text: first.slice(0, i) });
    type(ask, same);
  } else if (style === "finish") {
    type(first);
    later(260, { rest: ask.slice(first.length) });
    later(780, { text: ask, rest: "" });
  } else type(ask);
  later(260, { step: 1, rows: "in" });
  if (style === "narrow") {
    later(900, {});
    press("chip", { chosen: true, rows: "out" });
    later(260, { rows: "none", list: 1 });
    later(60, { rows: "in", hand: "there" });
  }
  // The hand sets off while the last result is still settling, so nothing stops in between.
  later(750, {});
  press("row", { step: 2 });
  later(420, { hand: "away" });
  return out;
}

/** The address without the "https://www." people do not read. Code hosts are not a maker's own site. */
function siteOf(url: string | null): string | null {
  try {
    const host = new URL(url ?? "").host.replace(/^www\./, "");
    return /(^|\.)(github|gitlab)\.com$/.test(host) ? null : host;
  } catch {
    return null;
  }
}

/** The first four results that do not share a name. */
export function shorten(items: ResourceCard[]): Found[] {
  const names = new Set<string>();
  return items
    .filter((r) => !names.has(r.name.toLowerCase()) && names.add(r.name.toLowerCase()))
    .slice(0, 4)
    .map((r) => ({
      slug: r.slug,
      name: r.name,
      by: [oneOf(r.resource_type), r.license_class === "open-source" ? heading(r.license_class) : null].filter(Boolean).join(" · "),
      note: r.summary,
      logo: r.logo_url,
      host: siteOf(r.website_url),
    }));
}

const query = (s: Scene, filtered: boolean) => {
  const q = new URLSearchParams({ q: s.ask });
  if (s.category) q.set("category", s.category);
  if (filtered && s.filter) q.set(s.filter.key, s.filter.value);
  return q;
};
/** What the API is asked for a search: once, or twice when a filter is pressed. */
export const asked = (s: Scene) => (s.filter ? [false, true] : [false]).map((f) => `/catalogue/resources?${query(s, f)}&per_page=8`);
/** Where the visitor sees the same search. */
export function hrefOf(s: Scene): string {
  const q = query(s, true);
  const category = q.get("category");
  q.delete("category");
  return `/explore${category ? `/${category}` : ""}?${q}`;
}
