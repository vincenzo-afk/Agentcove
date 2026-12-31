/** Numbers that look like chance but come out the same for the same start, so that a page can be kept for a while. */
export function chance(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function mix<T>(list: readonly T[], random: () => number): T[] {
  const out = [...list];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

/** The next find for a reel: none that is on another reel, and none twice before everything was shown. */
export function draw(size: number, shown: Set<number>, taken: number[], random: () => number = Math.random): number {
  let free = Array.from({ length: size }, (_, i) => i).filter((i) => !shown.has(i) && !taken.includes(i));
  if (!free.length) {
    shown.clear();
    free = Array.from({ length: size }, (_, i) => i).filter((i) => !taken.includes(i));
  }
  const pick = free[Math.floor(random() * free.length)] ?? 0;
  shown.add(pick);
  return pick;
}
