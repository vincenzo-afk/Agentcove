"use client";

import { useEffect, useRef, useState } from "react";
import { KindIcon } from "@/components/site/KindIcon";
import Link from "@/components/site/Link";
import { draw } from "@/lib/chance";
import { calm } from "@/lib/look";

export interface Find {
  slug: string;
  name: string;
  kind: string;
  what: string;
  by: string | null;
  text: string;
}

const PASSING = 14; // cards that roll by before the one that stays
const NAMES = ["First", "Second", "Third"];

function Face({ find }: { find: Find }) {
  return (
    <>
      <span className="s-reel-kind">
        <KindIcon kind={find.kind} />
        {find.what}
      </span>
      <b>{find.name}</b>
      <p>{find.text}</p>
      <small>{find.by ? `by ${find.by}` : ""}</small>
    </>
  );
}

/** Three reels. Each rolls a little longer than the one before and settles without a bounce. */
export function Reels({ finds }: { finds: Find[] }) {
  const [on, setOn] = useState([0, 1, 2]);
  const [held, setHeld] = useState([false, false, false]);
  const [rolling, setRolling] = useState(0);
  const [strips, setStrips] = useState<number[][]>([[], [], []]);
  const tracks = useRef<(HTMLDivElement | null)[]>([]);
  const shown = useRef(new Set([0, 1, 2]));
  const all = held.every(Boolean);

  const spin = () => {
    if (rolling || all) return;
    const next = [...on];
    const passing: number[][] = [[], [], []];
    on.forEach((was, i) => {
      if (held[i]) return;
      next[i] = draw(finds.length, shown.current, next);
      if (!calm()) passing[i] = [was, ...Array.from({ length: PASSING - 1 + i * 5 }, () => Math.floor(Math.random() * finds.length))];
    });
    setOn(next);
    setStrips(passing);
    setRolling(passing.filter((p) => p.length).length);
  };

  useEffect(() => {
    if (!rolling) return;
    const runs = strips.flatMap((strip, i) => {
      const track = tracks.current[i];
      if (!strip.length || !track) return [];
      // The card that stays is the last one, so the strip starts high and comes to rest at the bottom of itself.
      return track.animate([{ transform: "translateY(0)" }, { transform: `translateY(-${(strip.length / (strip.length + 1)) * 100}%)` }], {
        duration: 1700 + i * 550, easing: "cubic-bezier(0.13, 0.85, 0.16, 1)", fill: "both",
      });
    });
    let off = false;
    void Promise.allSettled(runs.map((r) => r.finished)).then(() => {
      if (off) return;
      runs.forEach((r) => r.cancel());
      setStrips([[], [], []]);
      setRolling(0);
    });
    return () => {
      off = true;
      runs.forEach((r) => r.cancel());
    };
  }, [rolling, strips]);

  return (
    <section className="s-reels" aria-label="Three finds">
      <div className="s-reels-row">
        {on.map((n, i) => (
          <div key={i} className={`s-reel ${held[i] ? "is-held" : ""}`}>
            <div className="s-reel-window">
              {strips[i].length ? (
                <div className="s-reel-track" aria-hidden ref={(el) => void (tracks.current[i] = el)}>
                  {[...strips[i], n].map((f, k) => (
                    <div key={k} className="s-reel-card">
                      <Face find={finds[f]} />
                    </div>
                  ))}
                </div>
              ) : (
                <Link href={`/r/${finds[n].slug}`} className="s-reel-card" prefetch={false}>
                  <Face find={finds[n]} />
                </Link>
              )}
            </div>
            <button type="button" className="s-btn s-btn-sm s-btn-ghost" aria-pressed={held[i]} aria-label={`Hold the ${NAMES[i].toLowerCase()} find`} disabled={!!rolling}
              onClick={() => setHeld(held.map((h, k) => (k === i ? !h : h)))}>
              {held[i] ? "Held" : "Hold"}
            </button>
          </div>
        ))}
      </div>
      <button type="button" className="s-btn s-reels-spin" onClick={spin} disabled={!!rolling || all}>
        Spin
      </button>
      <p className="sr-only" role="status">
        {rolling ? "" : on.map((n, i) => `${NAMES[i]}: ${finds[n].name}, ${finds[n].what}.`).join(" ")}
      </p>
    </section>
  );
}
