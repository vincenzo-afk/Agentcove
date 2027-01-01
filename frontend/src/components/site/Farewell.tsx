"use client";

import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";
import { signedIn } from "@/lib/session";

const Goodbye = dynamic(() => import("@/components/site/Gate").then((m) => m.Goodbye), { ssr: false });

/** Says goodbye on whichever page somebody signs out. Its code is only fetched then. */
export function Farewell() {
  const [who, setWho] = useState<{ name: string | null; ready: boolean } | null>(null);
  const pressed = useRef<[number, number] | null>(null);
  useEffect(() => {
    const press = (e: PointerEvent) => (pressed.current = [e.clientX, e.clientY]);
    window.addEventListener("pointerdown", press, { passive: true });
    const leaving = (e: Event) => setWho({ name: (e as CustomEvent<string | null>).detail ?? null, ready: false });
    const left = () => setWho((w) => w && { ...w, ready: true });
    const stayed = () => setWho(null);
    window.addEventListener("fyndagent-leaving", leaving);
    window.addEventListener("fyndagent-left", left);
    window.addEventListener("fyndagent-stayed", stayed);
    return () => {
      window.removeEventListener("pointerdown", press);
      window.removeEventListener("fyndagent-leaving", leaving);
      window.removeEventListener("fyndagent-left", left);
      window.removeEventListener("fyndagent-stayed", stayed);
    };
  }, []);
  return who && <Goodbye name={who.name} ready={who.ready} from={pressed.current ?? [innerWidth / 2, innerHeight / 2]} done={() => setWho(null)} />;
}

/** A small light on the icon of whoever is signed in. It goes out with a last flicker. */
export function InLight() {
  const [on, setOn] = useState<boolean | "out">(false);
  useEffect(() => {
    const look = () => setOn((was) => !!signedIn("profile") || (was && "out"));
    look();
    window.addEventListener("fyndagent-session", look);
    window.addEventListener("fyndagent-left", look);
    return () => {
      window.removeEventListener("fyndagent-session", look);
      window.removeEventListener("fyndagent-left", look);
    };
  }, []);
  return on && <i className={`s-in-light${on === "out" ? " is-out" : ""}`} aria-hidden onAnimationEnd={(e) => e.animationName === "s-flicker" && setOn(false)} />;
}
