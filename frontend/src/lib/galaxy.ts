import type { Picture } from "@/lib/dots";

export interface Star {
  x: number;
  y: number;
  r: number;
}

const GAP = 7;

/**
 * A place for every circle: the largest in the middle, the others around it, none on top of another.
 * More is always larger, but eased: true to scale, one huge topic would leave all others the same smallest size.
 * `height` is what the circles need, so nothing is cut off.
 */
export function pack(counts: number[], width: number): { stars: Star[]; height: number } {
  const narrow = width < 640;
  const top = Math.max(1, ...counts);
  const [least, most] = narrow ? [width * 0.12, width * 0.25] : [Math.max(40, width * 0.038), Math.min(190, width * 0.13)];
  const size = counts.map((c) => least + (c / top) ** 0.4 * (most - least));
  const order = counts.map((_, i) => i).sort((a, b) => size[b] - size[a] || a - b);
  const stars: Star[] = counts.map(() => ({ x: 0, y: 0, r: 0 }));
  const placed: Star[] = [];
  const flat = narrow ? 0.55 : 1.9; // how much wider than high the whole may be
  for (const i of order) {
    const r = size[i];
    let best: Star | null = null;
    // Along a spiral from the middle, the first free place.
    for (let k = 0; k < 6000 && !best; k++) {
      const a = k * 0.35;
      const far = k * 0.42;
      const at = { x: Math.cos(a) * far * flat, y: (Math.sin(a) * far) / (narrow ? 0.55 : 1), r };
      if (Math.abs(at.x) + r > width / 2 - 2) continue;
      if (placed.every((p) => Math.hypot(p.x - at.x, p.y - at.y) >= p.r + r + GAP)) best = at;
    }
    best ??= { x: 0, y: Math.max(0, ...placed.map((p) => p.y + p.r)) + r + GAP, r };
    placed.push(best);
    stars[i] = best;
  }
  const [up, down] = [Math.min(0, ...stars.map((s) => s.y - s.r)), Math.max(0, ...stars.map((s) => s.y + s.r))];
  for (const s of stars) {
    s.x += width / 2;
    s.y += 2 - up;
  }
  return { stars, height: down - up + 4 };
}

/** The picture the dots of a topic form when somebody looks at it. */
export const PICTURE: Record<string, Picture> = {
  agents: "agent", tools: "star", workflows: "joined", plugins: "piece", "mcp-servers": "joined", skills: "star", models: "blocks", prompts: "chat", voice: "microphone",
  browsers: "window", "coding-agents": "code", "low-code": "blocks", "local-inference": "laptop", frameworks: "blocks", sdks: "book", orchestration: "joined",
  integrations: "piece", ui: "window", rag: "book", memory: "book", "vector-databases": "search", datasets: "photo", research: "book", evaluation: "chart",
  observability: "chart", security: "search", providers: "chat", compute: "laptop", tooling: "code", "skill-packaging": "letter", harness: "window",
};
