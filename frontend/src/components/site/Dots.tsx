import { DOTS, type Picture } from "@/lib/dots";

/** What stands for a kind of listing on its card. */
const OF: Record<string, Picture> = {
  agents: "agent", tools: "star", workflows: "letter", plugins: "piece", "mcp-servers": "joined", skills: "book",
  models: "chart", prompts: "chat", voice: "microphone", browsers: "window", "coding-agents": "code", "low-code": "blocks", "local-inference": "laptop",
};
const WAVES = 6;

/** A picture made of dots. They swell from one corner to the other when the card is pointed at (.s-dots in site.css). */
export function Dots({ kind }: { kind: string }) {
  if (!OF[kind]) return null;
  const waves = Array.from({ length: WAVES }, () => "");
  DOTS[OF[kind]].forEach((row, y) => [...row].forEach((c, x) => c === "#" && (waves[Math.floor(((x + 10 - y) / 21) * WAVES)] += `M${x} ${y}h0`)));
  return (
    <svg className="s-dots" viewBox="-0.5 -0.5 11 11" width="44" height="44" aria-hidden>
      {waves.map((d, i) => d && <path key={i} d={d} style={{ transitionDelay: `${i * 45}ms` }} />)}
    </svg>
  );
}
