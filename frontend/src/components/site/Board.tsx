"use client";

import { useEffect, useRef } from "react";
import { DOTS } from "@/lib/dots";
import { ink, useCalm, useLight } from "@/lib/look";

const SIDE = 11; // a picture is 11 by 11 dots
const CELL = 15; // with some room around it
const ROWS = 15;

const PICTURES = Object.values(DOTS);

type Dot = { x: number; y: number; r: number; to: number; from: number };

/** The board at the end of every page. It rests while it is out of sight and between two changes. */
export function Board() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const still = useCalm();
  const light = useLight();
  useEffect(() => {
    const c = canvas.current;
    const g = c?.getContext("2d");
    if (!c || !g) return;
    let [w, pitch, cells, frame, last, timer, turn] = [0, 0, 0, 0, 0, 0, 0];
    let [visible, begun] = [false, still];
    let dots: Dot[] = [];
    let shown: number[] = [];
    let order: number[] = [];
    const hand = { x: -999, y: -999, warm: 0, on: false };

    const put = (cell: number, picture: number, now: number, wave: boolean) => {
      const cols = cells * CELL;
      for (let y = 0; y < SIDE; y++)
        for (let x = 0; x < SIDE; x++) {
          const col = cell * CELL + 2 + x;
          const d = dots[(y + 2) * cols + col];
          d.to = PICTURES[picture][y][x] === "#" ? 1 : 0;
          d.from = now + (wave ? col * 14 + y * 9 : Math.hypot(x - 5, y - 5) * 48); // from the left at first, then from the middle
          if (still) d.r = d.to;
        }
      shown[cell] = picture;
    };
    const paint = () => {
      const tone = ink();
      g.clearRect(0, 0, w, pitch * ROWS);
      for (const lit of [false, true]) {
        g.fillStyle = `rgba(${tone},${lit ? 0.92 : 0.2})`;
        g.beginPath();
        for (const d of dots) {
          let [x, y, r] = [d.x, d.y, d.r];
          if (hand.warm > 0.01) {
            const [dx, dy] = [x - hand.x, y - hand.y];
            const far = Math.hypot(dx, dy) || 1;
            const near = Math.max(0, 1 - far / (pitch * 6)) ** 2 * hand.warm;
            (x += (dx / far) * near * pitch * 0.9), (y += (dy / far) * near * pitch * 0.9), (r = Math.min(1.15, r + near * 0.7));
          }
          if (r > 0.12 !== lit) continue;
          const size = pitch * (0.075 + r * 0.33);
          g.moveTo(x + size, y);
          g.arc(x, y, size, 0, 7);
        }
        g.fill();
      }
    };
    const run = (now: number) => {
      frame = 0;
      if (now - last > 24) {
        const step = Math.min(60, now - last);
        last = now;
        let busy = false;
        for (const d of dots) {
          if (d.r === d.to) continue;
          busy = true;
          if (now < d.from) continue;
          d.r += (d.to - d.r) * (1 - Math.exp(-step / 110));
          if (Math.abs(d.to - d.r) < 0.01) d.r = d.to;
        }
        const warm = hand.on ? 1 : 0;
        if (hand.warm !== warm) (busy = true), (hand.warm += (warm - hand.warm) * (1 - Math.exp(-step / 160)));
        if (Math.abs(warm - hand.warm) < 0.01) hand.warm = warm;
        paint();
        if (!busy) return;
      }
      wake();
    };
    const wake = () => {
      if (!frame && visible && !document.hidden) frame = requestAnimationFrame(run);
    };
    const change = () => {
      window.clearTimeout(timer);
      if (still) return;
      timer = window.setTimeout(change, 1500);
      if (!visible || document.hidden || !begun) return;
      if (!order.length) order = shown.map((_, i) => i).sort(() => Math.random() - 0.5);
      const free = PICTURES.map((_, i) => i).filter((i) => !shown.includes(i));
      put(order.pop()!, free[turn++ % free.length], performance.now(), false);
      wake();
    };
    const size = () => {
      const before = cells;
      w = c.clientWidth;
      if (!w) return;
      cells = Math.max(3, Math.min(9, Math.round(w / 190)));
      pitch = w / (cells * CELL);
      const sharp = Math.min(devicePixelRatio || 1, 2);
      c.style.height = `${pitch * ROWS}px`;
      c.width = Math.round(w * sharp);
      c.height = Math.round(pitch * ROWS * sharp);
      g.setTransform(sharp, 0, 0, sharp, 0, 0);
      const cols = cells * CELL;
      const place = (i: number) => ({ x: ((i % cols) + 0.5) * pitch, y: (Math.floor(i / cols) + 0.5) * pitch });
      if (cells !== before) {
        dots = Array.from({ length: cols * ROWS }, (_, i) => ({ ...place(i), r: 0, to: 0, from: 0 }));
        order = [];
        const first = Math.floor(Math.random() * PICTURES.length);
        shown = Array.from({ length: cells }, (_, i) => (first + i) % PICTURES.length);
        if (begun) shown.forEach((p, i) => put(i, p, performance.now(), true));
      } else dots.forEach((d, i) => Object.assign(d, place(i)));
      paint();
      wake();
    };
    const move = (e: PointerEvent) => {
      const box = c.getBoundingClientRect();
      [hand.x, hand.y, hand.on] = [e.clientX - box.left, e.clientY - box.top, true];
      if (hand.warm === 1) hand.warm = 0.99; // one more picture
      wake();
    };
    const leave = () => {
      hand.on = false;
      wake();
    };
    const grow = new ResizeObserver(size);
    const see = new IntersectionObserver(
      ([e]) => {
        visible = e.isIntersecting;
        if (e.intersectionRatio > 0.35 && !begun) {
          begun = true;
          shown.forEach((p, i) => put(i, p, performance.now(), true));
          timer = window.setTimeout(change, 3600);
        }
        wake();
      },
      { threshold: [0, 0.4] },
    );
    grow.observe(c);
    see.observe(c);
    if (!still) {
      c.addEventListener("pointermove", move, { passive: true });
      c.addEventListener("pointerleave", leave);
      document.addEventListener("visibilitychange", wake);
    }
    return () => {
      cancelAnimationFrame(frame);
      window.clearTimeout(timer);
      grow.disconnect();
      see.disconnect();
      c.removeEventListener("pointermove", move);
      c.removeEventListener("pointerleave", leave);
      document.removeEventListener("visibilitychange", wake);
    };
  }, [still, light]);
  return <canvas ref={canvas} className="s-board" aria-hidden />;
}
