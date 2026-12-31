import { CHOICES } from "@/lib/look-early";

/** What makes up a style, as opposed to what somebody needs to read well. Only these are shared. */
export const STYLE = ["theme", "ink", "letters", "corners", "backdrop"] as const;
export type Style = { [K in (typeof STYLE)[number]]: (typeof CHOICES)[K][number] };

/** Ready-made styles, by name. */
export const PRESETS: { name: string; style: Style }[] = [
  { name: "Classic", style: { theme: "dark", ink: "white", letters: "sans", corners: "round", backdrop: "plain" } },
  { name: "Paper", style: { theme: "light", ink: "white", letters: "serif", corners: "soft", backdrop: "plain" } },
  { name: "Terminal", style: { theme: "dark", ink: "green", letters: "mono", corners: "square", backdrop: "plain" } },
  { name: "Blueprint", style: { theme: "dark", ink: "blue", letters: "mono", corners: "soft", backdrop: "lines" } },
  { name: "Candle", style: { theme: "dark", ink: "amber", letters: "serif", corners: "round", backdrop: "stars" } },
  { name: "Zine", style: { theme: "light", ink: "rose", letters: "sans", corners: "square", backdrop: "dots" } },
];

/** "light.white.serif.soft.plain", short enough for a link. */
export const styleCode = (look: Style) => STYLE.map((k) => look[k]).join(".");

/** The style a link asks for, or null when it says anything we do not know. */
export function styleFrom(code: string | null | undefined): Style | null {
  const parts = String(code ?? "").split(".");
  if (parts.length !== STYLE.length || !STYLE.every((k, i) => (CHOICES[k] as readonly string[]).includes(parts[i]))) return null;
  return Object.fromEntries(STYLE.map((k, i) => [k, parts[i]])) as Style;
}
