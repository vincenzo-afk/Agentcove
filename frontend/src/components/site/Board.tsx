"use client";

import { useEffect, useRef, useState } from "react";
import { DOTS } from "@/lib/dots";
import { ink, useCalm, useTone } from "@/lib/look";

const SIDE = 11; // a picture is 11 by 11 dots
const CELL = 15; // with some room around it
const ROWS = 15;

const PICTURES = Object.values(DOTS);

const KEPT = "oan.board.v1";

/** What somebody drew: how wide their board was, and its lit dots, row by row. */
type Drawing = { cols: number; lit: string };
const kept = (): Drawing | null => {
  try {
    const d = JSON.parse(localStorage.getItem(KEPT) || "null");
    return d && Number.isInteger(d.cols) && d.cols > 0 && typeof d.lit === "string" && d.lit.length === d.cols * ROWS && /^[01]*1[01]*$/.test(d.lit) ? d : null;
  } catch {
    return null;
  }
};

type Dot = { x: number; y: number; r: number; to: number; from: number };

/** The board at the end of every page. It rests while it is out of sight and between two changes.
 *  Anybody can draw on it; the drawing stays in their own browser. */
export function Board() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const still = useCalm();
  const light = useTone();
  const [drawing, setDrawing] = useState(false);
  const draws = useRef(false);
  const board = useRef<{ begin: () => void; clear: () => void; end: () => void } | null>(null);
  useEffect(() => {
    const c = canvas.current;
    const g = c?.getContext("2d");
    if (!c || !g) return;
    let [w, pitch, cells, frame, last, timer, turn] = [0, 0, 0, 0, 0, 0, 0];
    let [visible, begun] = [false, still];
    let dots: Dot[] = [];
    let shown: number[] = [];
    let order: number[] = [];
    let mine = kept();
    let pen: { value: number; x: number; y: number } | null = null;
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
    /** Puts a drawing on the board, in the middle when it was made on a wider or narrower one. */
    const show = (d: Drawing, wave: boolean) => {
      const cols = cells * CELL;
      const shift = Math.round((cols - d.cols) / 2);
      const now = performance.now();
      dots.forEach((dot, i) => {
        const [x, y] = [(i % cols) - shift, Math.floor(i / cols)];
        dot.to = x >= 0 && x < d.cols && d.lit[y * d.cols + x] === "1" ? 1 : 0;
        dot.from = now + (wave ? (i % cols) * 14 + y * 9 : 0);
        if (still) dot.r = dot.to;
      });
    };
    const pictures = (wave: boolean) => shown.forEach((p, i) => put(i, p, performance.now(), wave));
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
      if (!visible || document.hidden || !begun || mine || draws.current) return;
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
        if (begun) mine ? show(mine, true) : pictures(true);
      } else dots.forEach((d, i) => Object.assign(d, place(i)));
      paint();
      wake();
    };
    /** Lights or puts out every dot between the last place and this one, so that a quick line has no gaps. */
    const stroke = (x: number, y: number) => {
      if (!pen) return;
      const steps = Math.max(1, Math.ceil(Math.hypot(x - pen.x, y - pen.y) / (pitch / 2)));
      for (let i = 1; i <= steps; i++) {
        const [col, row] = [Math.floor((pen.x + ((x - pen.x) * i) / steps) / pitch), Math.floor((pen.y + ((y - pen.y) * i) / steps) / pitch)];
        if (col < 0 || row < 0 || col >= cells * CELL || row >= ROWS) continue;
        const d = dots[row * cells * CELL + col];
        d.to = pen.value;
        d.from = 0;
        if (still) d.r = d.to;
      }
      [pen.x, pen.y] = [x, y];
      if (still) paint();
      wake();
    };
    const down = (e: PointerEvent) => {
      if (!draws.current || e.button) return;
      const box = c.getBoundingClientRect();
      const [x, y] = [e.clientX - box.left, e.clientY - box.top];
      const d = dots[Math.floor(y / pitch) * cells * CELL + Math.floor(x / pitch)];
      pen = { value: d?.to ? 0 : 1, x, y }; // starting on a lit dot rubs out
      c.setPointerCapture(e.pointerId);
      stroke(x, y);
    };
    const up = () => void (pen = null);
    board.current = {
      begin: () => {
        begun = true;
        hand.on = false;
        if (!mine) dots.forEach((d) => ((d.to = 0), (d.from = 0), still && (d.r = 0)));
        paint();
        wake();
      },
      clear: () => {
        dots.forEach((d, i) => ((d.to = 0), (d.from = performance.now() + (i % (cells * CELL)) * 5), still && (d.r = 0)));
        paint();
        wake();
      },
      end: () => {
        const lit = dots.map((d) => d.to).join("");
        try {
          lit.includes("1") ? localStorage.setItem(KEPT, JSON.stringify({ cols: cells * CELL, lit })) : localStorage.removeItem(KEPT);
        } catch {
          /* not allowed: it stays until the page closes */
        }
        mine = lit.includes("1") ? { cols: cells * CELL, lit } : null;
        if (!mine) pictures(true);
        paint();
        wake();
      },
    };
    const move = (e: PointerEvent) => {
      const box = c.getBoundingClientRect();
      if (draws.current) return stroke(e.clientX - box.left, e.clientY - box.top);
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
          mine ? show(mine, true) : pictures(true);
          timer = window.setTimeout(change, 3600);
        }
        wake();
      },
      { threshold: [0, 0.4] },
    );
    grow.observe(c);
    see.observe(c);
    c.addEventListener("pointerdown", down);
    c.addEventListener("pointerup", up);
    c.addEventListener("pointercancel", up);
    c.addEventListener("pointermove", move, { passive: true });
    if (!still) {
      c.addEventListener("pointerleave", leave);
      document.addEventListener("visibilitychange", wake);
    }
    return () => {
      board.current = null;
      c.removeEventListener("pointerdown", down);
      c.removeEventListener("pointerup", up);
      c.removeEventListener("pointercancel", up);
      cancelAnimationFrame(frame);
      window.clearTimeout(timer);
      grow.disconnect();
      see.disconnect();
      c.removeEventListener("pointermove", move);
      c.removeEventListener("pointerleave", leave);
      document.removeEventListener("visibilitychange", wake);
    };
  }, [still, light]);
  const turn = (on: boolean) => {
    draws.current = on;
    setDrawing(on);
    if (on) board.current?.begin();
    else board.current?.end();
  };
  return (
    <div className={`s-board-box ${drawing ? "is-drawing" : ""}`}>
      <canvas ref={canvas} className="s-board" aria-hidden />
      <div className="s-board-tools">
        {drawing ? (
          <>
            <span>Drag to draw. Start on a lit dot to rub out.</span>
            <button type="button" className="s-btn s-btn-sm s-btn-ghost" onClick={() => board.current?.clear()}>
              Clear
            </button>
            <button type="button" className="s-btn s-btn-sm" onClick={() => turn(false)}>
              Done
            </button>
          </>
        ) : (
          <button type="button" className="s-btn s-btn-sm s-btn-ghost" onClick={() => turn(true)}>
            Draw
          </button>
        )}
      </div>
    </div>
  );
}
