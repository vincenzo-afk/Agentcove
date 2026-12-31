"use client";

import { useRouter } from "next/navigation";
import { type MouseEvent, useEffect, useMemo, useRef, useState } from "react";
import Link from "@/components/site/Link";
import { DOTS } from "@/lib/dots";
import { formatCount } from "@/lib/catalogue";
import { PICTURE, pack } from "@/lib/galaxy";
import { calm, ink, useCalm, useTone } from "@/lib/look";

type Topic = { slug: string; name: string; count: number };
type Mote = { a: number; far: number; speed: number; x: number; y: number; px: number; py: number };

const AWAKE = 9000; // the dots rest when nobody has moved for this long
const FIRST = 1100; // the width the server draws for

/** Every topic as a circle full of drifting dots. Look at one and its dots form a picture of what is in it. */
export function Galaxy({ topics }: { topics: Topic[] }) {
  const box = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [width, setWidth] = useState(0);
  const looked = useRef(-1);
  const wake = useRef<() => void>(() => {});
  const router = useRouter();
  const still = useCalm();
  const tone = useTone();
  const { stars, height } = useMemo(() => pack(topics.map((t) => t.count), width || FIRST), [topics, width]);

  useEffect(() => {
    const grow = new ResizeObserver(([e]) => setWidth(Math.round(e.contentRect.width)));
    grow.observe(box.current!);
    return () => grow.disconnect();
  }, []);

  useEffect(() => {
    const c = canvas.current;
    const g = c?.getContext("2d");
    if (!c || !g || !width) return;
    const sharp = Math.min(devicePixelRatio || 1, 1.5);
    c.width = Math.round(width * sharp);
    c.height = Math.round(height * sharp);
    g.setTransform(sharp, 0, 0, sharp, 0, 0);
    const most = Math.max(...topics.map((t) => t.count));
    const skies = stars.map((s, i) => {
      const rows = DOTS[PICTURE[topics[i].slug] ?? "star"];
      const spots = rows.flatMap((row, y) => [...row].flatMap((p, x) => (p === "#" ? [[x - 5, y - 5]] : [])));
      const pitch = (s.r * 1.12) / 11;
      const many = Math.max(spots.length, Math.round(26 + 90 * Math.sqrt(topics[i].count / most)));
      const motes: Mote[] = Array.from({ length: many }, (_, k) => {
        const [a, far] = [k * 2.39996, Math.sqrt((k + 0.5) / many) * (s.r - 5)]; // evenly over the circle, like the seeds of a sunflower
        const spot = spots[k % spots.length];
        return { a, far, speed: 0.05 + 0.05 * ((k * 7) % 5) / 5, x: Math.cos(a) * far, y: Math.sin(a) * far, px: spot[0] * pitch, py: spot[1] * pitch };
      });
      return { ...s, motes, warm: 0 };
    });
    let [frame, last, until] = [0, 0, 0];
    let visible = true;
    const paint = () => {
      const rgb = ink();
      g.clearRect(0, 0, width, height);
      for (const s of skies) {
        g.fillStyle = `rgba(${rgb},${0.2 + s.warm * 0.45})`;
        g.beginPath();
        const size = 1.1 + s.warm * Math.max(0.6, (s.r * 1.12) / 11 / 3 - 1.1);
        for (const m of s.motes) {
          const [x, y] = [s.x + m.x + (m.px - m.x) * s.warm, s.y + m.y + (m.py - m.y) * s.warm];
          g.moveTo(x + size, y);
          g.arc(x, y, size, 0, 7);
        }
        g.fill();
      }
    };
    const run = (now: number) => {
      frame = 0;
      let busy = now < until;
      if (now - last > 30) {
        const step = Math.min(60, now - last);
        last = now;
        skies.forEach((s, i) => {
          const to = looked.current === i ? 1 : 0;
          s.warm += (to - s.warm) * (1 - Math.exp(-step / 170));
          if (Math.abs(to - s.warm) < 0.004) s.warm = to;
          else busy = true;
          for (const m of s.motes) {
            m.a += (m.speed * step) / 1000;
            m.x = Math.cos(m.a) * m.far;
            m.y = Math.sin(m.a) * m.far;
          }
        });
        paint();
      } else busy = true;
      if (busy && visible && !document.hidden) frame = requestAnimationFrame(run);
    };
    wake.current = () => {
      if (still) {
        skies.forEach((s, i) => (s.warm = looked.current === i ? 1 : 0));
        return paint();
      }
      until = performance.now() + AWAKE;
      if (!frame && visible && !document.hidden) frame = requestAnimationFrame(run);
    };
    const moved = () => wake.current();
    const see = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      if (visible) moved();
    });
    see.observe(c);
    paint();
    if (!still) {
      window.addEventListener("pointermove", moved, { passive: true });
      document.addEventListener("visibilitychange", moved);
    }
    return () => {
      cancelAnimationFrame(frame);
      see.disconnect();
      window.removeEventListener("pointermove", moved);
      document.removeEventListener("visibilitychange", moved);
      wake.current = () => {};
    };
  }, [stars, height, width, topics, still, tone]);

  const look = (i: number) => {
    looked.current = i;
    wake.current();
  };
  /** The circle grows until it fills the screen, and the topic is behind it. */
  const dive = (e: MouseEvent<HTMLAnchorElement>, href: string) => {
    if (calm() || e.button || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    const at = e.currentTarget.getBoundingClientRect();
    const [x, y] = [at.left + at.width / 2, at.top + at.height / 2];
    const far = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
    const disc = document.createElement("i");
    disc.className = "s-dive";
    Object.assign(disc.style, { left: `${x - far}px`, top: `${y - far}px`, width: `${far * 2}px`, height: `${far * 2}px` });
    document.querySelector(".s-root")?.append(disc);
    const small = at.width / (far * 2);
    // Equal steps of size look even; equal steps of width would rush at first and crawl at the end.
    const frames = Array.from({ length: 13 }, (_, k) => ({ transform: `scale(${small ** (1 - k / 12)})` }));
    router.prefetch(href);
    void disc.animate(frames, { duration: 620, easing: "cubic-bezier(0.5, 0, 0.1, 1)", fill: "both" }).finished.then(() => {
      router.push(href);
      const start = location.pathname;
      const since = performance.now();
      const gone = () => {
        if (location.pathname === start && performance.now() - since < 6000) return void setTimeout(gone, 60);
        void disc.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 420, easing: "cubic-bezier(0.16, 1, 0.3, 1)", fill: "both" }).finished.then(() => disc.remove());
      };
      gone();
    });
  };

  return (
    <div ref={box} className={`s-galaxy ${width ? "is-ready" : ""}`} style={{ height }}>
      <canvas ref={canvas} aria-hidden style={{ height }} />
      <ul>
        {topics.map((t, i) => {
          const s = stars[i];
          const href = `/explore/${t.slug}`;
          return (
            <li key={t.slug} style={{ left: s.x - s.r, top: s.y - s.r, width: s.r * 2, height: s.r * 2, fontSize: Math.max(10, Math.min(24, s.r / 3.4, (s.r * 2 - 10) / (t.name.length * 0.6))) }}>
              <Link href={href} prefetch={false} onClick={(e: MouseEvent<HTMLAnchorElement>) => dive(e, href)} onPointerEnter={() => look(i)} onPointerLeave={() => look(-1)} onFocus={() => look(i)} onBlur={() => look(-1)}
                aria-label={`${t.name}, ${t.count.toLocaleString("en-GB")} listings`}>
                <b>{t.name}</b>
                <small>{formatCount(t.count)}</small>
              </Link>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
