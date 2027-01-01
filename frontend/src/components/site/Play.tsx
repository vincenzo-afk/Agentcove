"use client";

import { useEffect } from "react";

/* Small answers to what somebody does: nothing here moves by itself, so a page at rest costs nothing. Living.tsx leaves it out for
   people who prefer less motion. */

const EASE = "cubic-bezier(0.22, 1, 0.36, 1)";
const middle = (e: Element) => {
  const b = e.getBoundingClientRect();
  return [b.left + b.width / 2, b.top + b.height / 2] as const;
};

/** One dot that lives as long as its journey. */
function dot(path: Keyframe[], duration: number, easing = EASE): Animation | undefined {
  const o = document.createElement("i");
  o.className = "s-spark";
  o.setAttribute("aria-hidden", "true");
  document.querySelector(".s-root")?.append(o);
  const a = o.isConnected ? o.animate(path, { duration, easing }) : undefined;
  if (a) a.onfinish = a.oncancel = () => o.remove();
  return a;
}
const at = (x: number, y: number, scale = 1) => `translate(${x}px, ${y}px) scale(${scale})`;

/** What was saved flies to the icon of one's own pages, in an arc, with a short tail. */
function fly(from: Element) {
  const home = document.querySelector(".s-nav .s-you");
  const [x, y] = middle(from);
  if (!home || !home.getClientRects().length) return burst(from); // a phone keeps the icon in its menu
  const [hx, hy] = middle(home);
  const top = Math.min(y, hy) - 60;
  const steps = Array.from({ length: 13 }, (_, i) => i / 12);
  for (const late of [0, 45, 90])
    setTimeout(() => {
      const size = 1 - late / 140;
      const a = dot(
        steps.map((t) => ({ transform: at((1 - t) ** 2 * x + 2 * t * (1 - t) * ((x + hx) / 2) + t * t * hx, (1 - t) ** 2 * y + 2 * t * (1 - t) * top + t * t * hy, size * (1.2 - t * 0.6)), opacity: 1 - late / 130 })),
        720,
        "cubic-bezier(0.5, 0, 0.3, 1)",
      );
      if (!late) a?.finished.then(() => home.animate([{ transform: "none" }, { transform: "scale(1.35)" }, { transform: "scale(0.94)" }, { transform: "none" }], { duration: 480, easing: EASE }), () => {});
    }, late);
}

/** Something worked: a few dots jump off it. */
function burst(from: Element) {
  const [x, y] = middle(from);
  for (let i = 0; i < 9; i++) {
    const turn = (i / 9) * 2 * Math.PI;
    const far = 26 + (i % 3) * 9;
    dot([{ transform: at(x, y, 1), opacity: 1 }, { transform: at(x + Math.cos(turn) * far, y + Math.sin(turn) * far, 0.2), opacity: 0 }], 560);
  }
}

/** The pressed card is the stone in the water: the ones around it rise one after another. */
function wave(card: Element, x: number, y: number) {
  const all = card.parentElement?.children;
  if (!all) return;
  for (const other of [...all].slice(0, 120)) {
    if (other === card) continue;
    const [ox, oy] = middle(other);
    const far = Math.hypot(ox - x, oy - y);
    if (oy < -200 || oy > innerHeight + 200 || far > 900) continue;
    other.animate([{ translate: "0 0" }, { translate: `0 ${-7 * (1 - far / 900)}px` }, { translate: "0 0" }], { duration: 420, delay: far * 0.45, easing: "ease-in-out" });
  }
}

export default function Play() {
  useEffect(() => {
    const click = (e: MouseEvent) => {
      const b = (e.target as Element).closest?.("button");
      if (!b) return;
      if (b.getAttribute("aria-pressed") === "false" && (b.classList.contains("s-save") || b.textContent === "Save")) fly(b);
      else if (b.classList.contains("s-copy")) burst(b);
    };
    const press = (e: PointerEvent) => {
      const t = e.target as Element;
      if (e.button || t.closest?.("button")) return;
      const card = t.closest?.(".s-res, .s-cat, .s-action");
      if (card) wave(card, e.clientX, e.clientY);
    };
    document.addEventListener("click", click, true);
    document.addEventListener("pointerdown", press, { passive: true });
    return () => {
      document.removeEventListener("click", click, true);
      document.removeEventListener("pointerdown", press);
    };
  }, []);

  // Only for a mouse: a finger covers what it points at.
  useEffect(() => {
    if (!matchMedia("(hover: hover) and (pointer: fine)").matches) return;
    let frame = 0;
    let held: HTMLElement | null = null;
    let lit: HTMLElement | null = null;
    const let_go = () => {
      if (!held) return;
      held.style.removeProperty("translate");
      held = null;
    };
    const dark = () => {
      lit?.classList.remove("is-lit");
      lit = null;
    };
    const over = (e: PointerEvent) => {
      if (frame) return;
      const { target, clientX, clientY } = e;
      frame = requestAnimationFrame(() => {
        frame = 0;
        const t = target as Element;
        const b = t.closest?.<HTMLElement>(".s-btn:not(:disabled)") ?? null;
        if (b !== held) let_go();
        const head = t.closest?.<HTMLElement>(".s-page-head, .s-cat-head, .s-res-head")?.querySelector<HTMLElement>("h1") ?? null;
        if (head !== lit) dark();
        const [bb, hb] = [b?.getBoundingClientRect(), head?.getBoundingClientRect()]; // all reading before any writing
        if (b && bb) {
          held = b;
          b.style.translate = `${((clientX - bb.left) / bb.width - 0.5) * 7}px ${((clientY - bb.top) / bb.height - 0.5) * 5}px`;
        }
        if (head && hb) {
          lit = head;
          head.style.setProperty("--hx", `${clientX - hb.left}px`);
          head.style.setProperty("--hy", `${clientY - hb.top}px`);
          head.classList.add("is-lit");
        }
      });
    };
    const away = () => (let_go(), dark());
    document.addEventListener("pointermove", over, { passive: true });
    document.addEventListener("pointerleave", away);
    return () => {
      cancelAnimationFrame(frame);
      away();
      document.removeEventListener("pointermove", over);
      document.removeEventListener("pointerleave", away);
    };
  }, []);

  // A soft light behind the menu that glides from one word to the next.
  useEffect(() => {
    const nav = document.querySelector<HTMLElement>(".s-nav nav");
    if (!nav || !matchMedia("(hover: hover) and (min-width: 64rem)").matches) return;
    const light = document.createElement("i");
    light.className = "s-glide";
    light.setAttribute("aria-hidden", "true");
    nav.append(light);
    const over = (e: PointerEvent) => {
      const a = (e.target as Element).closest?.<HTMLElement>("nav > a:not(.s-btn), nav > button, .s-more-menu > button");
      if (!a || !nav.contains(a)) return;
      const [n, b] = [nav.getBoundingClientRect(), a.getBoundingClientRect()];
      const first = !light.classList.contains("is-on");
      if (first) light.style.transition = "opacity 0.25s";
      light.style.width = `${b.width + 18}px`;
      light.style.transform = `translate(${b.left - n.left - 9}px, ${b.top - n.top + b.height / 2 - 16}px)`;
      if (first) {
        void light.offsetWidth; // it appears where it is needed and only then glides
        light.style.transition = "";
      }
      light.classList.add("is-on");
    };
    const out = () => light.classList.remove("is-on");
    nav.addEventListener("pointerover", over, { passive: true });
    nav.addEventListener("pointerleave", out);
    return () => {
      nav.removeEventListener("pointerover", over);
      nav.removeEventListener("pointerleave", out);
      light.remove();
    };
  }, []);
  return null;
}
