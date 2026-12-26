"use client";

import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { signedIn } from "@/lib/session";

const Goodbye = dynamic(() => import("@/components/site/Gate").then((m) => m.Goodbye), { ssr: false });

/** Says goodbye on whichever page somebody signs out. Its code is only fetched then. */
export function Farewell() {
  const [who, setWho] = useState<{ name: string | null; ready: boolean } | null>(null);
  useEffect(() => {
    const leaving = (e: Event) => setWho({ name: (e as CustomEvent<string | null>).detail ?? null, ready: false });
    const left = () => setWho((w) => w && { ...w, ready: true });
    const stayed = () => setWho(null);
    window.addEventListener("iap-leaving", leaving);
    window.addEventListener("iap-left", left);
    window.addEventListener("iap-stayed", stayed);
    return () => {
      window.removeEventListener("iap-leaving", leaving);
      window.removeEventListener("iap-left", left);
      window.removeEventListener("iap-stayed", stayed);
    };
  }, []);
  return who && <Goodbye name={who.name} ready={who.ready} done={() => setWho(null)} />;
}

/** A small light on the icon of whoever is signed in. */
export function InLight() {
  const [on, setOn] = useState(false);
  useEffect(() => {
    const look = () => setOn(!!signedIn("profile"));
    look();
    window.addEventListener("iap-session", look);
    window.addEventListener("iap-left", look);
    return () => {
      window.removeEventListener("iap-session", look);
      window.removeEventListener("iap-left", look);
    };
  }, []);
  return on && <i className="s-in-light" aria-hidden />;
}
