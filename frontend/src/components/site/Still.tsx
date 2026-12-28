"use client";

import { setLook, useStilled } from "@/lib/look";

/** Some computers have their effects switched off, often without their owner knowing. Said once, until something is chosen. */
export default function Still() {
  if (!useStilled()) return null;
  return (
    <aside className="s-still" aria-label="Movement">
      <p>Your computer asks websites for less movement, so our animations are off. Would you like to see them here?</p>
      <div>
        <button type="button" className="s-btn" onClick={() => setLook({ motion: "on" })}>
          Show animations
        </button>
        <button type="button" className="s-btn s-btn-ghost" onClick={() => setLook({ motion: "calm" })}>
          Keep it calm
        </button>
      </div>
    </aside>
  );
}
