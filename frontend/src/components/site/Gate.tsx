"use client";

import Link from "@/components/site/Link";
import { type CSSProperties, type FormEvent, type ReactNode, useEffect, useRef, useState } from "react";
import { type Mood, shapeOf } from "@/lib/door";
import { calm, ink, useCalm, useTone } from "@/lib/look";

import { createPortal } from "react-dom";

const SAYS: Record<Mood, string> = {
  idle: "Touch the dots. They notice.",
  name: "Hello. Who is it?",
  secret: "We are not looking.",
  code: "Check your mail for the code.",
  ai: "Your AI gets a key of its own.",
  wrong: "Not quite. Try again.",
  in: "Connected.",
  out: "Until next time.",
};
const DOTS = 46;
const REACH = 118;

type Dot = { x: number; y: number; vx: number; vy: number; r: number; glow: number };

/** A small network that follows the pointer, answers every key and joins up when somebody is in. Its dots draw what the form asks for.
 *  `beat` counts key presses and `filled` the boxes of the code that are full; what was typed never gets here. */
function Scene({ mood, beat, filled = 0 }: { mood: Mood; beat: number; filled?: number }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const now = useRef({ mood, beat, filled, seen: beat });
  now.current.mood = mood;
  now.current.beat = beat;
  now.current.filled = filled;
  const motion = useCalm();
  const light = useTone();

  useEffect(() => {
    const c = canvas.current!;
    const g = c.getContext("2d");
    if (!g) return;
    const still = calm();
    let w = 0, h = 0, frame = 0, visible = true;
    let dots: Dot[] = [];
    let gone = 0; // how far everybody has left, from 0 to 1
    let was: Mood = "idle";
    let drawn = 0; // how much of a shape the dots have taken on, from 0 to 1
    let jolt = 0;
    const waves: { x: number; y: number; r: number; far?: number }[] = [];
    const hand = { x: -999, y: -999 };

    const size = () => {
      const box = c.getBoundingClientRect();
      const sharp = Math.min(devicePixelRatio || 1, 2);
      const [ow, oh] = [w || box.width, h || box.height];
      [w, h] = [box.width, box.height];
      c.width = w * sharp;
      c.height = h * sharp;
      g.setTransform(sharp, 0, 0, sharp, 0, 0);
      if (!dots.length)
        dots = Array.from({ length: DOTS }, (_, i) => ({
          x: Math.random() * w, y: Math.random() * h, vx: (Math.random() - 0.5) * 0.35, vy: (Math.random() - 0.5) * 0.35, r: i < 3 ? 5 : 1.6 + Math.random() * 1.4, glow: 0,
        }));
      else for (const d of dots) (d.x *= w / ow), (d.y *= h / oh);
      if (still) draw();
    };

    const draw = () => {
      const { mood: m } = now.current;
      if (now.current.seen !== now.current.beat) {
        now.current.seen = now.current.beat;
        const d = dots[Math.floor(Math.random() * dots.length)];
        d.glow = 1;
        waves.push({ x: d.x, y: d.y, r: 2 });
      }
      g.clearRect(0, 0, w, h);
      const [mx, my, big] = [w / 2, h / 2, Math.min(w, h) * 0.32];
      const shape = shapeOf(m);
      if (m !== was) {
        was = m;
        drawn = 0;
        if (m === "in" && !still) for (let i = 0; i < 3; i++) waves.push({ x: mx, y: my, r: -i * 46, far: Math.hypot(w, h) * 0.55 });
        if (m === "wrong") jolt = 1;
      }
      drawn = shape ? Math.min(1, drawn + 0.02) : 0;
      jolt *= 0.93;
      const shake = Math.sin(performance.now() / 26) * 9 * jolt;
      gone = m === "out" ? Math.min(1, gone + 0.014) : 0;
      dots.forEach((d, i) => {
        if (m === "out") {
          // one after another they let go and drift off, the three large ones last
          const due = i < 3 ? 0.45 : (i % 9) / 22;
          const go = Math.max(0, gone - due) * 9;
          const [dx, dy] = [d.x - mx, d.y - my];
          const far = Math.hypot(dx, dy) || 1;
          d.x += (dx / far) * go - (dy / far) * 0.9;
          d.y += (dy / far) * go + (dx / far) * 0.9;
        } else if (m === "in") {
          // the three large ones stand like the logo, the rest circle around them
          const a = i < 3 ? -Math.PI / 2 + (i * 2 * Math.PI) / 3 : (i / dots.length) * 2 * Math.PI + performance.now() / 2600;
          const far = i < 3 ? big * 0.55 : big * (1 + (i % 3) * 0.14);
          d.x += (mx + Math.cos(a) * far - d.x) * 0.07;
          d.y += (my + Math.sin(a) * far - d.y) * 0.07;
        } else if (shape) {
          const [px, py, slot] = shape[i % shape.length];
          const [tx, ty] = [mx + px * big * 1.15 + shake, my - h * 0.05 + py * big * 1.15 + Math.sin(performance.now() / 900 + i) * 1.6];
          const pull = 0.03 + drawn * 0.07;
          d.x += (tx - d.x) * pull;
          d.y += (ty - d.y) * pull;
          const [dx, dy] = [d.x - hand.x, d.y - hand.y];
          const near = Math.hypot(dx, dy) || 1;
          if (near < 60) (d.x += (dx / near) * (60 - near) * 0.12), (d.y += (dy / near) * (60 - near) * 0.12);
          if (m === "code" && slot < now.current.filled) d.glow = Math.max(d.glow, 0.85);
        } else {
          const [dx, dy] = [hand.x - d.x, hand.y - d.y];
          const near = Math.hypot(dx, dy);
          if (near < 170 && near > 26) (d.vx += (dx / near) * 0.022), (d.vy += (dy / near) * 0.022);
          const speed = Math.hypot(d.vx, d.vy);
          const most = m === "idle" ? 0.55 : 1.1;
          if (speed > most) (d.vx *= most / speed), (d.vy *= most / speed);
          d.x += d.vx;
          d.y += d.vy;
          if (d.x < 6 || d.x > w - 6) (d.vx = -d.vx), (d.x = Math.max(6, Math.min(w - 6, d.x)));
          if (d.y < 6 || d.y > h - 6) (d.vy = -d.vy), (d.y = Math.max(6, Math.min(h - 6, d.y)));
        }
        d.glow *= 0.965;
      });
      const tone = ink();
      const dim = 1 - gone;
      const reach = shape ? REACH + (big * 0.42 - REACH) * drawn : REACH; // in a shape only neighbours hold hands
      g.lineWidth = 1;
      for (let i = 0; i < dots.length; i++) {
        const a = dots[i];
        for (let j = i + 1; j < dots.length; j++) {
          const b = dots[j];
          const far = Math.hypot(a.x - b.x, a.y - b.y);
          if (far > reach || (m === "code" && shape![i % shape!.length][2] !== shape![j % shape!.length][2])) continue;
          const lit = Math.max(a.glow, b.glow, 1 - Math.hypot(hand.x - a.x, hand.y - a.y) / 190, 0);
          g.strokeStyle = `rgba(${tone},${(1 - far / reach) * (0.13 + drawn * 0.22 + lit * 0.6) * dim})`;
          g.beginPath();
          g.moveTo(a.x, a.y);
          g.lineTo(b.x, b.y);
          g.stroke();
        }
      }
      const fine = shape ? Math.min(1, 0.35 + big / 180) : 1; // smaller dots where the picture is small, as on a phone
      for (const d of dots) {
        g.fillStyle = `rgba(${tone},${Math.min(1, 0.55 + d.glow) * (dim + (1 - dim) * d.glow)})`;
        g.beginPath();
        g.arc(d.x, d.y, (d.r + d.glow * 3) * fine, 0, 7);
        g.fill();
      }
      for (const o of waves) {
        o.r += o.far ? 9 : 2.6;
        if (o.r < 0) continue;
        g.strokeStyle = `rgba(${tone},${Math.max(0, 0.5 * (1 - o.r / (o.far ?? 90)))})`;
        g.beginPath();
        g.arc(o.x, o.y, o.r, 0, 7);
        g.stroke();
      }
      while (waves.length && waves[0].r > (waves[0].far ?? 90)) waves.shift();
    };
    const run = () => {
      draw();
      frame = visible && !document.hidden ? requestAnimationFrame(run) : 0;
    };
    const wake = () => {
      if (!still && !frame && visible && !document.hidden) frame = requestAnimationFrame(run);
    };
    const move = (e: PointerEvent) => {
      const box = c.getBoundingClientRect();
      hand.x = e.clientX - box.left;
      hand.y = e.clientY - box.top;
    };
    const press = (e: PointerEvent) => {
      move(e);
      waves.push({ x: hand.x, y: hand.y, r: 2 });
      for (const d of dots) {
        const [dx, dy] = [d.x - hand.x, d.y - hand.y];
        const near = Math.hypot(dx, dy) || 1;
        if (near < 150) (d.glow = 1 - near / 150), (d.vx += (dx / near) * 1.4), (d.vy += (dy / near) * 1.4);
      }
    };
    const grow = new ResizeObserver(size);
    const see = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      wake();
    });
    size();
    grow.observe(c);
    see.observe(c);
    if (!still) {
      window.addEventListener("pointermove", move, { passive: true });
      c.addEventListener("pointerdown", press);
      document.addEventListener("visibilitychange", wake);
    }
    wake();
    return () => {
      cancelAnimationFrame(frame);
      grow.disconnect();
      see.disconnect();
      window.removeEventListener("pointermove", move);
      c.removeEventListener("pointerdown", press);
      document.removeEventListener("visibilitychange", wake);
    };
  }, [motion, light]);
  return <canvas ref={canvas} />;
}

function moodOf(field: EventTarget | null): Mood {
  if (!(field instanceof HTMLInputElement)) return "idle";
  if (field.autocomplete === "one-time-code") return "code";
  return /password/i.test(field.name) ? "secret" : "name";
}

/** The sign-in form with the network beside it. */
export function Gate({ why, children }: { why?: string; children: ReactNode }) {
  const [mood, setMood] = useState<Mood>("idle");
  const [beat, setBeat] = useState(0);
  const [filled, setFilled] = useState(0);
  const [wrong, setWrong] = useState(false);
  const [who, setWho] = useState<"you" | "ai">("you");
  const form = useRef<HTMLDivElement>(null);
  // The form is Clerk's, so a mistake is noticed by the words it puts there.
  useEffect(() => {
    let had = false;
    const look = new MutationObserver(() => {
      const has = !!form.current?.querySelector(".cl-formFieldErrorText, .cl-alert");
      if (has !== had) setWrong((had = has));
    });
    look.observe(form.current!, { childList: true, subtree: true });
    return () => look.disconnect();
  }, []);
  useEffect(() => {
    if (!wrong) return;
    const t = setTimeout(() => setWrong(false), 2200);
    return () => clearTimeout(t);
  }, [wrong]);
  const shown: Mood = who === "ai" ? "ai" : wrong ? "wrong" : mood;
  const typed = (e: FormEvent) => {
    setBeat((n) => n + 1);
    setWrong(false);
    if (e.target instanceof HTMLInputElement && moodOf(e.target) === "code") setFilled(e.target.value.trim().length);
  };
  return (
    <section className="s-door" onFocus={(e) => setMood(moodOf(e.target))} onBlur={() => setMood("idle")} onInput={typed}>
      <div className="s-door-form" ref={form}>
        <div className="s-door-who" role="group" aria-label="Who is signing in">
          <button type="button" aria-pressed={who === "you"} onClick={() => setWho("you")}>
            You
          </button>
          <button type="button" aria-pressed={who === "ai"} onClick={() => setWho("ai")}>
            Your AI
          </button>
        </div>
        {/* Only hidden, so that a half-finished sign-in is still there afterwards. */}
        <div hidden={who !== "you"}>
          {why && <p className="s-prose">{why}</p>}
          {children}
        </div>
        {who === "ai" && (
          <ol className="s-door-steps">
            <li>
              <b>Sign in yourself.</b> Your AI acts for you, so you come first.
            </li>
            <li>
              <b>Make a key.</b> Under Account, one for each AI or computer. You can take it back at any time.
            </li>
            <li>
              <b>Hand it over.</b> Give your AI the key and the prompt from the <Link href="/connect">Connect</Link> page.
            </li>
          </ol>
        )}
      </div>
      <div className="s-door-scene" data-mood={shown} aria-hidden="true">
        <Scene mood={shown} beat={beat} filled={filled} />
        <p key={shown}>{SAYS[shown]}</p>
      </div>
    </section>
  );
}

const MARK = "fyndagent.at-the-door";
/** Remembers that the form was shown, because signing in with Google comes back on a new page. */
export function atTheDoor() {
  try {
    sessionStorage.setItem(MARK, "1");
  } catch {}
}
export function justCameIn(): boolean {
  try {
    const was = sessionStorage.getItem(MARK) === "1";
    sessionStorage.removeItem(MARK);
    return was;
  } catch {
    return false;
  }
}

const OPENING = 700; // as long as s-curtain-open in site.css

/** The whole screen for a moment. It opens like an eye onto the page that is waiting underneath, or lifts when it was a goodbye (`from`: where
 *  the button was that it spreads from). */
function Curtain({ mood, line, ready = true, from, done }: { mood: Mood; line: string; ready?: boolean; from?: [number, number]; done: () => void }) {
  const [opening, setOpening] = useState(false);
  const [seen, setSeen] = useState(false);
  const end = useRef(done);
  end.current = done;
  useEffect(() => {
    const t = setTimeout(() => setSeen(true), calm() ? 700 : 1900);
    const skip = (e: KeyboardEvent) => e.key === "Escape" && setSeen(true);
    window.addEventListener("keydown", skip);
    return () => {
      clearTimeout(t);
      window.removeEventListener("keydown", skip);
    };
  }, []);
  useEffect(() => {
    if (!seen || !ready) return;
    setOpening(true);
    const page = document.documentElement;
    if (!calm()) page.dataset.arrive = ""; // the page underneath comes up piece by piece, see site.css
    const t = setTimeout(() => end.current(), calm() ? 0 : OPENING);
    const rest = setTimeout(() => delete page.dataset.arrive, 1400);
    return () => {
      clearTimeout(t);
      if (calm()) clearTimeout(rest);
    };
  }, [seen, ready]);
  let at = 0; // letters come one after another, over the words
  return createPortal(
    <div
      className={`s-curtain${from ? " is-bye" : ""}${opening ? " is-opening" : ""}`}
      style={from && ({ "--x": `${from[0]}px`, "--y": `${from[1]}px` } as CSSProperties)}
      onClick={() => setSeen(true)}
    >
      <Scene mood={mood} beat={0} />
      <p role="status" aria-label={line}>
        {line.split(" ").map((w, i) => (
          <b key={i} aria-hidden>
            {[...w, " "].map((c, j) => (
              <span key={j} style={{ "--i": at++ } as CSSProperties}>
                {c}
              </span>
            ))}
          </b>
        ))}
      </p>
    </div>,
    document.querySelector(".s-root") ?? document.body,
  );
}

/** A moment of welcome. The page loads underneath meanwhile. */
export function Welcome({ name, done }: { name: string | null; done: () => void }) {
  return <Curtain mood="in" line={name ? `Welcome, ${name}.` : "Welcome."} done={done} />;
}

/** The network lets go while somebody is signed out. It opens once that is done (`ready`). */
export function Goodbye({ name, ready, from, done }: { name: string | null; ready: boolean; from: [number, number]; done: () => void }) {
  const [mood, setMood] = useState<Mood>("in");
  useEffect(() => {
    const t = setTimeout(() => setMood("out"), 650);
    return () => clearTimeout(t);
  }, []);
  return <Curtain mood={mood} line={name ? `See you soon, ${name}.` : "See you soon."} ready={ready} from={from} done={done} />;
}
