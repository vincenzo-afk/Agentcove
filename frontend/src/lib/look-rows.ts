import type { Choice } from "@/lib/look";

/** The settings by the names people see. The panel and the command bar show them. */
export const ROWS: { key: Choice; name: string; body: string; options: [string, string][] }[] = [
  { key: "theme", name: "Colours", body: "Auto follows your computer or phone.", options: [["dark", "Dark"], ["light", "Light"], ["auto", "Auto"]] },
  { key: "pictures", name: "Pictures", body: "Logos and photos from other sites, in grey like the rest or in their own colours.", options: [["grey", "Grey"], ["colour", "Colour"]] },
  { key: "ink", name: "Ink", body: "The colour of words and lines, like the old screens had.", options: [["white", "Plain"], ["amber", "Amber"], ["green", "Green"], ["blue", "Blue"], ["rose", "Rose"]] },
  { key: "letters", name: "Letters", body: "The shape of the words.", options: [["sans", "Clean"], ["serif", "Book"], ["mono", "Typed"]] },
  { key: "corners", name: "Corners", body: "Of buttons, cards and pictures.", options: [["round", "Round"], ["soft", "Soft"], ["square", "Square"]] },
  { key: "backdrop", name: "Backdrop", body: "What is behind the page.", options: [["plain", "Plain"], ["dots", "Dots"], ["lines", "Lines"], ["stars", "Stars"]] },
  { key: "size", name: "Text", body: "Makes everything on the page larger.", options: [["normal", "Normal"], ["large", "Large"], ["huge", "Huge"]] },
  { key: "space", name: "Spacing", body: "Tight fits more on one screen.", options: [["normal", "Roomy"], ["tight", "Tight"]] },
  { key: "list", name: "Results", body: "Rows are quicker to skim, cards say more.", options: [["cards", "Cards"], ["rows", "Rows"]] },
  { key: "motion", name: "Movement", body: "Auto follows your computer or phone. Some have effects switched off: choose On to see them here anyway.", options: [["auto", "Auto"], ["on", "On"], ["calm", "Calm"]] },
  { key: "cursor", name: "Pointer", body: "Ours, or the one your computer always uses.", options: [["ours", "Ours"], ["plain", "Plain"]] },
];
