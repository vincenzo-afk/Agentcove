"use client";

import { useEffect, useState } from "react";
import { type Style, styleFrom } from "@/lib/look-share";
import { spreadLook } from "@/lib/look";

/** Somebody opened a link with a style in it. Nothing changes before they say so. */
export default function Shared() {
  const [style, setStyle] = useState<Style | null>(null);
  useEffect(() => {
    const here = new URL(location.href);
    if (!here.searchParams.has("look")) return;
    setStyle(styleFrom(here.searchParams.get("look")));
    here.searchParams.delete("look");
    history.replaceState(history.state, "", here);
  }, []);
  if (!style) return null;
  return (
    <div className="s-still" role="region" aria-label="A shared look">
      <p>Somebody shared a look with you. It changes only how the site looks for you, and Look in the menu brings yours back.</p>
      <div>
        <button type="button" className="s-btn s-btn-sm" onClick={(e) => (spreadLook(style, e.currentTarget), setStyle(null))}>
          Try
        </button>
        <button type="button" className="s-btn s-btn-sm s-btn-ghost" onClick={() => setStyle(null)}>
          No
        </button>
      </div>
    </div>
  );
}
