"use client";

import { useEffect, useState } from "react";
import { ago } from "@/lib/intel";

/** "3 h ago". Pages are kept for some minutes, so the browser counts again, and once a minute after that. */
export function Ago({ at }: { at: string | null | undefined }) {
  const [text, setText] = useState(() => ago(at));
  useEffect(() => {
    const count = () => setText(ago(at));
    count();
    const every = setInterval(count, 60_000);
    return () => clearInterval(every);
  }, [at]);
  return <span suppressHydrationWarning>{text}</span>;
}
