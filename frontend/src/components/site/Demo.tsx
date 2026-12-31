"use client";

import { createContext, ReactNode, useCallback, useContext, useEffect, useRef, useState } from "react";
import { calm } from "@/lib/look";

/** One real search result, as short as the stage needs it. */
export type Found = { slug: string; name: string; by: string; note: string; logo: string | null; host: string | null };

type Show = { step: number; typed: number; hand: "away" | "there" | "down"; again: number };
const Play = createContext<{ show: Show; ask: string; ready: (at: HTMLElement) => () => void } | null>(null);

/** Somebody typing: a little uneven, slower after a space. Always the same, so it can be checked. */
const pause = (text: string, i: number) => 38 + ((i * 37) % 5) * 9 + (text[i - 1] === " " ? 45 : 0);

/**
 * The three steps, shown with a search that was really made here. It plays once when it comes into view, then rests;
 * pressing a step shows that step. Without JavaScript, or with calm motion, it stands still on the results.
 */
export function Demo({ ask, steps, children }: { ask: string; steps: { title: string; body: string }[]; children: ReactNode }) {
  const [show, setShow] = useState<Show>({ step: 1, typed: ask.length, hand: "away", again: 0 });
  const timers = useRef<number[]>([]);
  const stop = useCallback(() => {
    timers.current.forEach(clearTimeout);
    timers.current = [];
  }, []);

  const play = useCallback(
    (from: number) => {
      stop();
      const all = ask.length;
      if (calm()) return setShow((s) => ({ ...s, step: from, typed: all, hand: "away" }));
      const later = (ms: number, change: Partial<Show>) => timers.current.push(window.setTimeout(() => setShow((s) => ({ ...s, ...change })), ms));
      let at = 0;
      if (from === 0) {
        setShow((s) => ({ step: 0, typed: 0, hand: "away", again: s.again + 1 }));
        at = 350;
        for (let i = 1; i <= all; i++) later((at += pause(ask, i)), { typed: i });
        later((at += 260), { step: 1 });
      } else setShow((s) => ({ ...s, step: 1, typed: all, hand: "away" }));
      if (from === 1) return;
      // The hand sets off while the last result is still settling, so nothing stops in between.
      later((at += from === 0 ? 750 : 60), { hand: "there" });
      later((at += 720), { hand: "down" });
      later((at += 130), { step: 2 });
      later(at + 420, { hand: "away" });
    },
    [ask, stop],
  );

  const ready = useCallback(
    (el: HTMLElement) => {
      if (calm() || typeof IntersectionObserver === "undefined") return () => {};
      let waiting = false;
      const io = new IntersectionObserver(
        ([e]) => {
          if (e.intersectionRatio >= 0.6) {
            io.disconnect();
            if (waiting) play(0); // somebody already looking at the results keeps them
          } else if (!waiting && !e.isIntersecting) {
            waiting = true;
            setShow({ step: 0, typed: 0, hand: "away", again: 0 });
          }
        },
        { threshold: [0, 0.6] },
      );
      io.observe(el);
      return () => {
        io.disconnect();
        stop();
      };
    },
    [play, stop],
  );

  return (
    <Play.Provider value={{ show, ask, ready }}>
      <div className="s-demo">
        <ol className="s-demo-steps">
          {steps.map((s, i) => (
            <li key={s.title} className={i === show.step ? "is-now" : ""}>
              <span aria-hidden>{i + 1}</span>
              <h3>
                <button type="button" onClick={() => play(i)}>
                  {s.title}
                </button>
              </h3>
              <p>{s.body}</p>
            </li>
          ))}
        </ol>
        <div className="s-demo-stage" aria-hidden>
          {children}
        </div>
      </div>
    </Play.Provider>
  );
}

/** What happens on the stage. The search line becomes the address line, the chosen result becomes the page. */
export function Stage({ items }: { items: Found[] }) {
  const play = useContext(Play);
  const box = useRef<HTMLDivElement>(null);
  const ready = play?.ready;
  useEffect(() => (box.current && ready ? ready(box.current) : undefined), [ready]);
  if (!play) return null;
  const { show, ask } = play;
  const pick = Math.max(0, items.findIndex((r) => r.host));
  return (
    <div ref={box} className="s-demo-window" data-step={show.step} data-hand={show.hand}>
      <div className="s-demo-line">
        <span className="s-demo-ask">
          {ask.slice(0, show.typed)}
          {show.step === 0 && <i />}
        </span>
        <span className="s-demo-host">{items[pick]?.host}</span>
      </div>
      <div className="s-demo-list" style={{ "--pick": pick } as React.CSSProperties}>
        {items.map((r, i) => (
          <div key={r.slug} className={`s-demo-row ${i === pick ? "is-pick" : ""}`} style={{ "--i": i, "--late": `${Math.round(90 * Math.pow(i, 0.82))}ms` } as React.CSSProperties}>
            <span className="s-demo-logo">
              {r.name.slice(0, 1).toUpperCase()}
              {/* eslint-disable-next-line @next/next/no-img-element -- the maker's own picture, never mirrored */}
              {r.logo && <img src={r.logo} alt="" width={40} height={40} loading="lazy" />}
            </span>
            <b>{r.name}</b>
            <small>{r.by}</small>
            {i === pick && (
              <span className="s-demo-more">
                <span>{r.note}</span>
                <em>The maker&apos;s own page</em>
              </span>
            )}
          </div>
        ))}
        <svg className="s-demo-hand" viewBox="0 0 24 24" width="26" height="26">
          <path d="M5 2.5 19.5 12l-6.6 1.3L9.6 20z" />
        </svg>
      </div>
    </div>
  );
}
