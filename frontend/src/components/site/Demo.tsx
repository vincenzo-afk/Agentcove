"use client";

import Link from "@/components/site/Link";
import { createContext, CSSProperties, ReactNode, useCallback, useContext, useEffect, useRef, useState } from "react";
import { API_BASE_URL } from "@/lib/hub";
import { calm } from "@/lib/look";
import { asked, choose, type Found, GOAL_NAMES, hrefOf, pickOne, remember, SCENES, script, shorten, type Show, START } from "@/lib/demo";

const KEPT = "oan.demo.v1"; // the searches this visitor has seen already, by their place in SCENES
const READ = 3400; // so long an opened result stays before the next search
const PATIENCE = 12_000;

type Now = { scene: number; lists: Found[][]; pick: number; run: number };
const Play = createContext<{ show: Show; now: Now; ready: (window: HTMLElement, items: Found[]) => () => void } | null>(null);

const known = (): number[] => {
  try {
    const was = JSON.parse(localStorage.getItem(KEPT) || "[]");
    return Array.isArray(was) ? was.filter((x) => Number.isInteger(x) && x in SCENES) : [];
  } catch {
    return [];
  }
};

/** The real results of a search, or nothing when they are too few to show or too slow to come. */
async function results(scene: number): Promise<Found[][] | null> {
  try {
    const lists = await Promise.all(
      asked(SCENES[scene]).map(async (path) => {
        const r = await fetch(API_BASE_URL + path, { signal: AbortSignal.timeout(PATIENCE) });
        return r.ok ? shorten((await r.json()).items) : [];
      }),
    );
    if (lists.some((l) => l.length < 3) || !lists.at(-1)!.some((r) => r.host)) return null;
    for (const r of lists.flat()) if (r.logo) new Image().src = r.logo; // there before its row is
    return lists;
  } catch {
    return null;
  }
}

/**
 * The three steps, shown with searches that are really made here: another one each time, in another style, with another
 * result opened. It goes on while it is in view and nobody points at it. Pressing a step shows that step.
 * Without JavaScript, or with calm motion, it stands still on the results of one search.
 */
export function Demo({ steps, children }: { steps: { title: string; body: string }[]; children: ReactNode }) {
  const [now, setNow] = useState<Now>({ scene: 0, lists: [], pick: 0, run: 0 });
  const [show, setShow] = useState<Show>({ ...START, step: 1, rows: "in", text: SCENES[0].ask });
  const [held, setHeld] = useState(false);
  const live = useRef({ now, held: false, seen: false, busy: false, gone: false, last: -1 });
  live.current.now = now;
  const box = useRef<HTMLElement | null>(null);
  const timers = useRef<number[]>([]);
  const coming = useRef<Promise<{ scene: number; lists: Found[][] } | null> | null>(null);

  const stop = useCallback(() => {
    timers.current.forEach(clearTimeout);
    timers.current = [];
  }, []);
  const later = useCallback((ms: number, work: () => void) => void timers.current.push(window.setTimeout(work, ms)), []);

  /** Asks for the next search while the present one is still shown, so nobody waits for it. */
  const prepare = useCallback(() => {
    coming.current ??= (async () => {
      let tried = known();
      for (let i = 0; i < 3 && !live.current.gone; i++) {
        const scene = choose(tried);
        const lists = await results(scene);
        if (lists) return { scene, lists };
        tried = remember(tried, scene);
      }
      return null;
    })();
    return coming.current;
  }, []);

  /** Puts the hand over what it is going to press. Offsets, because the window may be leaning back. */
  const aim = useCallback((at: Show["aim"], pick: number) => {
    const el = box.current;
    const target = el?.querySelector<HTMLElement>(at === "chip" ? ".is-aim" : ".s-demo-list");
    if (!el || !target) return;
    let [x, y] = [target.offsetWidth * 0.6, at === "chip" ? target.offsetHeight * 0.5 : (target.offsetHeight / 4) * (pick + 0.45)];
    for (let e: HTMLElement | null = target; e && e !== el; e = e.offsetParent as HTMLElement | null) (x += e.offsetLeft), (y += e.offsetTop);
    el.style.setProperty("--hx", `${Math.round(x)}px`);
    el.style.setProperty("--hy", `${Math.round(y)}px`);
  }, []);

  const next = useRef<() => void>(() => {});
  const rest = useCallback(
    (ms: number) =>
      later(ms, function on() {
        const l = live.current;
        if (l.held || !l.seen || document.hidden || box.current?.matches(":hover")) return later(700, on);
        next.current();
      }),
    [later],
  );

  const open = useCallback(
    (pick: number) => {
      live.current.last = pick;
      setNow((n) => ({ ...n, pick }));
      later(40, () => (aim("row", pick), setShow((s) => ({ ...s, hand: "there", aim: "row" }))));
      later(760, () => setShow((s) => ({ ...s, hand: "down" })));
      later(890, () => setShow((s) => ({ ...s, step: 2 })));
      later(1310, () => setShow((s) => ({ ...s, hand: "away" })));
      rest(1310 + READ);
    },
    [aim, later, rest],
  );

  next.current = async () => {
    const l = live.current;
    if (l.busy) return;
    l.busy = true;
    const found = await prepare();
    coming.current = null;
    l.busy = false;
    if (l.gone) return;
    stop();
    if (!found) return rest(20_000); // the server is asleep or away: what is shown stays
    const { scene, lists } = found;
    try {
      localStorage.setItem(KEPT, JSON.stringify(remember(known(), scene)));
    } catch {
      /* it may then come again on the next visit */
    }
    const pick = pickOne(lists.at(-1)!, l.last);
    l.last = pick;
    const begin = () => {
      setNow((n) => ({ scene, lists, pick, run: n.run + 1 }));
      if (calm()) return setShow({ ...START, step: 1, rows: "in", text: SCENES[scene].ask, list: lists.length > 1 ? 1 : 0, chosen: lists.length > 1 });
      setShow(START);
      void prepare();
      const parts = script(SCENES[scene]);
      for (const { at, change } of parts) later(at, () => (change.hand === "there" && change.aim && aim(change.aim, pick), setShow((s) => ({ ...s, ...change }))));
      rest(parts.at(-1)!.at + READ);
    };
    if (calm()) return begin();
    setShow((s) => ({ ...s, rows: "out", hand: "away" }));
    later(280, begin);
  };

  const go = (step: number) => {
    const { lists, pick } = live.current.now;
    if (step === 0 || !lists.length) return next.current();
    stop();
    const list = lists.length > 1 ? 1 : 0;
    const all: Partial<Show> = { text: SCENES[live.current.now.scene].ask, rest: "", rows: "in", list, chosen: list === 1, hand: "away" };
    if (step === 1 || calm()) {
      setShow((s) => ({ ...s, ...all, step: step as Show["step"] }));
      if (!calm()) rest(6000);
      return;
    }
    setShow((s) => ({ ...s, ...all, step: 1 }));
    later(show.step === 2 ? 620 : 0, () => open(pickOne(lists[list], pick)));
  };

  const ready = useCallback(
    (el: HTMLElement, items: Found[]) => {
      box.current = el;
      live.current.gone = false;
      if (!live.current.now.lists.length) setNow((n) => ({ ...n, lists: [items], pick: pickOne(items, -1, () => 0) }));
      if (typeof IntersectionObserver === "undefined") return () => {};
      let begun = false;
      const io = new IntersectionObserver(
        ([e]) => {
          live.current.seen = e.intersectionRatio >= 0.5;
          if (calm()) return;
          if (e.isIntersecting) void prepare(); // asked for on the way there
          if (live.current.seen && !begun) {
            begun = true;
            rest(900); // the first one is there already and can be read for a moment
          }
        },
        { threshold: [0, 0.5], rootMargin: "120px 0px" },
      );
      io.observe(el);
      return () => {
        live.current.gone = true;
        io.disconnect();
        stop();
      };
    },
    [prepare, rest, stop],
  );

  const hold = () => {
    live.current.held = !held;
    setHeld(!held);
  };

  return (
    <Play.Provider value={{ show, now, ready }}>
      <div className="s-demo">
        <ol className="s-demo-steps">
          {steps.map((s, i) => (
            <li key={s.title} className={i === show.step ? "is-now" : ""}>
              <span aria-hidden>{i + 1}</span>
              <h3>
                <button type="button" onClick={() => go(i)}>
                  {s.title}
                </button>
              </h3>
              <p>{s.body}</p>
            </li>
          ))}
        </ol>
        <div>
          <div className="s-demo-stage" aria-hidden>
            {children}
          </div>
          <p className="s-demo-foot">
            <Link href={hrefOf(SCENES[now.scene])} className="s-link">
              Try this search →
            </Link>
            <button type="button" className="s-link" onClick={() => next.current()}>
              Another
            </button>
            <button type="button" className="s-link s-demo-hold" aria-pressed={held} onClick={hold}>
              {held ? "Play" : "Pause"}
            </button>
          </p>
        </div>
      </div>
    </Play.Provider>
  );
}

/** What happens on the stage. The search line becomes the address line, the chosen result becomes the page. */
export function Stage({ items }: { items: Found[] }) {
  const play = useContext(Play);
  const box = useRef<HTMLDivElement>(null);
  const first = useRef(items);
  const ready = play?.ready;
  useEffect(() => (box.current && ready ? ready(box.current, first.current) : undefined), [ready]);
  if (!play) return null;
  const { show, now } = play;
  const scene = SCENES[now.scene];
  const rows = now.lists[show.list] ?? now.lists[0] ?? items;
  const pick = Math.min(now.lists.length ? now.pick : pickOne(items, -1, () => 0), rows.length - 1);
  return (
    <div ref={box} className="s-demo-window" data-step={show.step} data-rows={show.rows} data-hand={show.hand} data-aim={show.aim}>
      <div className="s-demo-line">
        <span className="s-demo-ask">
          {show.text}
          {show.rest && <em>{show.rest}</em>}
          {show.step === 0 && <i />}
        </span>
        <span className="s-demo-host">{rows[pick]?.host}</span>
        {scene.filter && <b className={`s-demo-chip is-aim ${show.chosen ? "is-on" : ""} ${show.step === 1 ? "is-there" : ""}`}>{scene.filter.label}</b>}
      </div>
      <div className="s-demo-list" style={{ "--pick": pick } as CSSProperties}>
        {scene.style === "goal" && (
          <div className={`s-demo-goals ${show.step === 0 && !show.chosen ? "is-there" : ""}`}>
            {Object.entries(GOAL_NAMES).map(([ask, name], i) => (
              <b key={`${now.run}${ask}`} className={`s-demo-chip ${ask === scene.ask ? `is-aim ${show.chosen || (show.hand === "down" && show.step === 0) ? "is-on" : ""}` : ""}`} style={{ "--i": i } as CSSProperties}>
                {name}
              </b>
            ))}
          </div>
        )}
        {rows.map((r, i) => (
          <div key={`${now.run}-${show.list}-${r.slug}`} className={`s-demo-row ${i === pick && (show.step === 2 || show.aim === "row") ? "is-pick" : ""}`} style={{ "--i": i, "--late": `${Math.round(90 * Math.pow(i, 0.82))}ms` } as CSSProperties}>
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
      </div>
      <svg className="s-demo-hand" viewBox="0 0 24 24" width="26" height="26">
        <path d="M5 2.5 19.5 12l-6.6 1.3L9.6 20z" />
      </svg>
    </div>
  );
}
