"use client";

import { PrefetchKind } from "next/dist/client/components/router-reducer/router-reducer-types";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useLayoutEffect, useRef } from "react";
import Play from "@/components/site/Play";
import { ink, useCalm } from "@/lib/look";

/* The effects of the sign-in page for the whole site. Fetched once a page is up, so nothing waits for them,
   and left out for people who prefer less motion. */

const LIT = ".s-cat, .s-action, .s-res, .s-helpers a, .s-how li, .s-page .s-res-section .s-feed-item, .s-page .s-endless .s-feed-item";
const LINK = 120;
const AWAKE = 7000; // the network rests when nobody has moved for this long

type Dot = { x: number; y: number; vx: number; vy: number; r: number; glow: number };

/** A small network behind the top of a page. It leans towards the pointer, lights up at every key
 *  (what was typed never gets here) and gathers for a moment when another page opens. */
function Network({ path }: { path: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const gather = useRef<() => void>(() => {});
  useEffect(() => gather.current(), [path]);
  useEffect(() => {
    const c = canvas.current;
    const g = c?.getContext("2d");
    if (!c || !g) return;
    let [w, h, frame, last, until, meet] = [0, 0, 0, 0, 0, 0];
    let visible = true;
    let dots: Dot[] = [];
    const rings: { x: number; y: number; r: number }[] = [];
    const hand = { x: -999, y: -999 };

    const size = () => {
      const [ow, oh] = [w, h];
      [w, h] = [c.clientWidth, c.clientHeight];
      const sharp = Math.min(devicePixelRatio || 1, 1.5);
      c.width = Math.round(w * sharp);
      c.height = Math.round(h * sharp);
      g.setTransform(sharp, 0, 0, sharp, 0, 0);
      const many = w < 700 ? 16 : 38;
      if (dots.length !== many)
        dots = Array.from({ length: many }, (_, i) => ({
          x: Math.random() * w, y: Math.random() * h, vx: (Math.random() - 0.5) * 0.6, vy: (Math.random() - 0.5) * 0.6, r: i < 3 ? 3.6 : 1.2 + Math.random(), glow: 0,
        }));
      else if (ow && oh) for (const d of dots) (d.x *= w / ow), (d.y *= h / oh);
      paint();
    };
    const move = () => {
      const [mx, my, big] = [w * (w < 700 ? 0.5 : 0.78), h * 0.42, Math.min(w, h) * 0.24];
      dots.forEach((d, i) => {
        if (meet > 0) {
          const a = i < 3 ? -Math.PI / 2 + (i * 2 * Math.PI) / 3 : (i / dots.length) * 2 * Math.PI + performance.now() / 1500;
          const far = i < 3 ? big * 0.5 : big * (1 + (i % 3) * 0.16);
          d.x += (mx + Math.cos(a) * far - d.x) * 0.1;
          d.y += (my + Math.sin(a) * far - d.y) * 0.1;
        } else {
          const [dx, dy] = [hand.x - d.x, hand.y - d.y];
          const near = Math.hypot(dx, dy);
          if (near < 180 && near > 30) (d.vx += (dx / near) * 0.04), (d.vy += (dy / near) * 0.04);
          const speed = Math.hypot(d.vx, d.vy);
          if (speed > 0.9) (d.vx *= 0.94), (d.vy *= 0.94);
          d.x += d.vx;
          d.y += d.vy;
          if (d.x < 0 || d.x > w) (d.vx = -d.vx), (d.x = Math.max(0, Math.min(w, d.x)));
          if (d.y < 0 || d.y > h) (d.vy = -d.vy), (d.y = Math.max(0, Math.min(h, d.y)));
        }
        d.glow *= 0.93;
      });
      if (meet > 0 && --meet === 0) for (const d of dots) (d.vx = (d.x - mx) / 26), (d.vy = (d.y - my) / 26); // and off again
      for (const o of rings) o.r += 5;
      while (rings.length && rings[0].r > 110) rings.shift();
    };
    const paint = () => {
      const tone = ink();
      g.clearRect(0, 0, w, h);
      g.lineWidth = 1;
      for (let i = 0; i < dots.length; i++)
        for (let j = i + 1; j < dots.length; j++) {
          const [a, b] = [dots[i], dots[j]];
          const [dx, dy] = [a.x - b.x, a.y - b.y];
          if (Math.abs(dx) > LINK || Math.abs(dy) > LINK) continue;
          const far = Math.hypot(dx, dy);
          if (far > LINK) continue;
          const lit = Math.max(a.glow, b.glow, 1 - Math.hypot(hand.x - a.x, hand.y - a.y) / 200, 0);
          g.strokeStyle = `rgba(${tone},${(1 - far / LINK) * (0.14 + lit * 0.5)})`;
          g.beginPath();
          g.moveTo(a.x, a.y);
          g.lineTo(b.x, b.y);
          g.stroke();
        }
      for (const d of dots) {
        g.fillStyle = `rgba(${tone},${Math.min(1, 0.5 + d.glow)})`;
        g.beginPath();
        g.arc(d.x, d.y, d.r + d.glow * 3, 0, 7);
        g.fill();
      }
      for (const o of rings) {
        g.strokeStyle = `rgba(${tone},${Math.max(0, 0.45 - o.r / 245)})`;
        g.beginPath();
        g.arc(o.x, o.y, o.r, 0, 7);
        g.stroke();
      }
    };
    const run = (at: number) => {
      if (at - last > 30) {
        // 30 pictures a second are enough for a slow drift
        last = at;
        move();
        paint();
      }
      frame = visible && !document.hidden && at < until ? requestAnimationFrame(run) : 0;
    };
    const wake = () => {
      until = performance.now() + AWAKE;
      if (!frame && visible && !document.hidden) frame = requestAnimationFrame(run);
    };
    const at = (e: PointerEvent) => {
      const box = c.getBoundingClientRect();
      hand.x = e.clientX - box.left;
      hand.y = e.clientY - box.top;
    };
    const moved = (e: PointerEvent) => {
      if (!visible) return;
      at(e);
      wake();
    };
    const pressed = (e: PointerEvent) => {
      if (!visible) return;
      at(e);
      for (const d of dots) {
        const [dx, dy] = [d.x - hand.x, d.y - hand.y];
        const near = Math.hypot(dx, dy) || 1;
        if (near < 160) (d.glow = 1 - near / 160), (d.vx += (dx / near) * 2), (d.vy += (dy / near) * 2);
      }
      wake();
    };
    const typed = () => {
      const d = dots[Math.floor(Math.random() * dots.length)];
      if (!visible || !d) return;
      d.glow = 1;
      rings.push({ x: d.x, y: d.y, r: 2 });
      wake();
    };
    gather.current = () => {
      meet = 26;
      wake();
    };
    const grow = new ResizeObserver(size);
    const see = new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      if (visible) wake();
    });
    grow.observe(c);
    see.observe(c);
    window.addEventListener("pointermove", moved, { passive: true });
    window.addEventListener("pointerdown", pressed, { passive: true });
    document.addEventListener("input", typed);
    document.addEventListener("visibilitychange", wake);
    return () => {
      cancelAnimationFrame(frame);
      grow.disconnect();
      see.disconnect();
      window.removeEventListener("pointermove", moved);
      window.removeEventListener("pointerdown", pressed);
      document.removeEventListener("input", typed);
      document.removeEventListener("visibilitychange", wake);
      gather.current = () => {};
    };
  }, []);
  return <canvas ref={canvas} className="s-living" aria-hidden />;
}

/** Light that follows the pointer over a card, and a ring where something was pressed. */
function Touch() {
  useEffect(() => {
    let frame = 0;
    const light = (e: PointerEvent) => {
      if (e.pointerType !== "mouse" || frame) return;
      const card = (e.target as Element).closest?.<HTMLElement>(LIT);
      if (!card) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        const box = card.getBoundingClientRect();
        card.style.setProperty("--lx", `${e.clientX - box.left}px`);
        card.style.setProperty("--ly", `${e.clientY - box.top}px`);
      });
    };
    const ring = (e: PointerEvent) => {
      const root = document.querySelector(".s-root");
      if (!root || e.button || !(e.target as Element).closest?.("a, button, summary, [role=button]")) return;
      const o = document.createElement("i");
      o.className = "s-ring";
      o.style.left = `${e.clientX}px`;
      o.style.top = `${e.clientY}px`;
      o.onanimationend = () => o.remove();
      root.append(o);
    };
    window.addEventListener("pointermove", light, { passive: true });
    window.addEventListener("pointerdown", ring, { passive: true });
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("pointermove", light);
      window.removeEventListener("pointerdown", ring);
    };
  }, []);
  return null;
}

const SOON = 2500; // after this the name appears in its place, without a journey

/** The name of a listing travels from its card to the heading of its own page, so it is clear where one came from. */
function Carry({ path }: { path: string }) {
  const from = useRef<{ to: string; name: string; box: DOMRect; size: number; at: number } | null>(null);
  useEffect(() => {
    const pressed = (e: MouseEvent) => {
      const card = (e.target as Element).closest?.<HTMLAnchorElement>("a.s-res");
      const name = card?.querySelector("h3");
      from.current =
        card && name && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.button
          ? { to: card.pathname, name: name.textContent ?? "", box: name.getBoundingClientRect(), size: parseFloat(getComputedStyle(name).fontSize), at: performance.now() }
          : null;
    };
    document.addEventListener("click", pressed, true);
    return () => document.removeEventListener("click", pressed, true);
  }, []);
  // Before the new page is painted, or the name would show in its place for a moment first.
  useLayoutEffect(() => {
    const start = from.current;
    from.current = null;
    if (!start || start.to !== path || performance.now() - start.at > SOON) return;
    const h1 = document.querySelector<HTMLElement>(".s-res-head h1");
    if (!h1 || h1.textContent !== start.name) return;
    const box = h1.getBoundingClientRect();
    const size = start.size / parseFloat(getComputedStyle(h1).fontSize);
    h1.style.transformOrigin = "0 0";
    h1.animate([{ transform: `translate(${start.box.left - box.left}px, ${start.box.top - box.top}px) scale(${size})` }, { transform: "none" }], {
      duration: 750,
      easing: "cubic-bezier(0.22, 1, 0.36, 1)",
    });
  }, [path]);
  return null;
}

/** Fetches a page while the pointer rests on its link, so that it is there when the link is pressed. */
function Ahead() {
  const router = useRouter();
  useEffect(() => {
    const line = (navigator as { connection?: { saveData?: boolean; effectiveType?: string } }).connection;
    if (line?.saveData || /2g/.test(line?.effectiveType ?? "")) return;
    const asked = new Set<string>();
    let timer = 0;
    const over = (e: PointerEvent) => {
      const a = (e.target as Element).closest?.("a");
      clearTimeout(timer);
      if (!a || a.target || a.origin !== location.origin || a.hasAttribute("download") || /\.\w+$|^\/(v1|api)\//.test(a.pathname)) return;
      const to = a.pathname + a.search;
      if (asked.has(to) || to === location.pathname + location.search) return;
      timer = window.setTimeout(
        () => {
          asked.add(to);
          router.prefetch(to, { kind: PrefetchKind.FULL });
          setTimeout(() => asked.delete(to), 240_000); // it is kept for five minutes
        },
        e.pointerType === "mouse" ? 90 : 0,
      );
    };
    document.addEventListener("pointerover", over, { passive: true });
    return () => {
      clearTimeout(timer);
      document.removeEventListener("pointerover", over);
    };
  }, [router]);
  return null;
}

export default function Living() {
  const path = usePathname();
  const still = useCalm(); // drawn again as soon as it is changed
  return (
    <>
      <Ahead />
      {!still && <Touch />}
      {!still && <Play />}
      {!still && <Carry path={path} />}
      {/* The first page and the sign-in page have a network of their own. */}
      {!still && path !== "/" && path !== "/account" && <Network path={path} />}
    </>
  );
}
