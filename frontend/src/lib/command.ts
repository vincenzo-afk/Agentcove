/** What the command bar offers for the words somebody typed. */
export interface Offer {
  id: string;
  name: string;
  body: string;
  /** Other words people may use for it. */
  also?: string;
}

const plain = (v: string) => v.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").trim();

/** The offers that have every word, those whose name begins with it first. The order stays as it was between equals. */
export function find<T extends Offer>(all: T[], typed: string, most: number): T[] {
  const words = plain(typed).split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  const ranked: [number, number, T][] = [];
  all.forEach((o, i) => {
    const [name, rest] = [plain(o.name), plain(`${o.body} ${o.also ?? ""}`)];
    let rank = 0;
    for (const w of words) {
      if (name === w) rank += 0;
      else if (name.startsWith(w)) rank += 1;
      else if (name.split(/[\s:-]+/).some((p) => p.startsWith(w))) rank += 2;
      else if (w.length > 2 && rest.split(/[\s,.:;-]+/).some((p) => p.startsWith(w))) rank += 4;
      else return;
    }
    ranked.push([rank, i, o]);
  });
  return ranked.sort((a, b) => a[0] - b[0] || a[1] - b[1]).slice(0, most).map(([, , o]) => o);
}
