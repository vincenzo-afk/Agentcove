"use client";

import { useRouter } from "next/navigation";
import { type KeyboardEvent, useEffect, useMemo, useRef, useState } from "react";
import { type Offer, find } from "@/lib/command";
import { API_BASE_URL } from "@/lib/hub";
import { type Look, resetLook, setLook, surprise } from "@/lib/look";
import { ROWS } from "@/lib/look-rows";
import { PRESETS } from "@/lib/look-share";
import { places } from "@/lib/places";
import { oneOf, topicName } from "@/lib/plain";

type Act = Offer & { to?: string; look?: Partial<Look>; run?: "surprise" | "reset" | "look" };
type Suggestion = { type: "category" | "resource"; slug: string; name: string; resource_type?: string };

const PAGES: Act[] = places().map((p) => ({ id: p.href, name: p.name, body: p.body, to: p.href }));
const LOOKS: Act[] = [
  { id: "surprise", name: "Surprise", body: "A new style by chance", also: "random look theme", run: "surprise" },
  { id: "look", name: "Look", body: "All settings of how the site looks", also: "settings theme style", run: "look" },
  ...PRESETS.map((p): Act => ({ id: `style-${p.name}`, name: p.name, body: "Style", also: "look theme", look: p.style })),
  ...ROWS.flatMap((r) => r.options.map(([value, name]): Act => ({ id: `${r.key}-${value}`, name: `${r.name}: ${name}`, body: "Look", also: `${name} ${value} theme mode`, look: { [r.key]: value } as Partial<Look> }))),
  { id: "reset", name: "Reset", body: "The look the site came with", also: "default theme", run: "reset" },
];
const FIRST = ["/explore", "/map", "/lucky", "/hardware", "/arena", "/connect"];

/** One field for everything: pages, listings and the look of the site. Opened with Ctrl K or "/". */
export default function Command({ close, openLook }: { close: () => void; openLook: () => void }) {
  const box = useRef<HTMLDialogElement>(null);
  const router = useRouter();
  const [q, setQ] = useState("");
  const [at, setAt] = useState(0);
  const [found, setFound] = useState<{ q: string; items: Suggestion[] }>({ q: "", items: [] });

  useEffect(() => {
    if (!box.current!.open) box.current!.showModal();
  }, []);
  useEffect(() => {
    const typed = q.trim();
    if (typed.length < 2) return;
    const ctrl = new AbortController();
    const timer = window.setTimeout(async () => {
      try {
        const r = await fetch(`${API_BASE_URL}/catalogue/suggest?q=${encodeURIComponent(typed)}`, { signal: ctrl.signal });
        if (r.ok) setFound({ q: typed, items: ((await r.json()) as { suggestions: Suggestion[] }).suggestions.slice(0, 6) });
      } catch {
        /* the pages and the search are still offered */
      }
    }, 180);
    return () => {
      window.clearTimeout(timer);
      ctrl.abort();
    };
  }, [q]);

  const groups = useMemo(() => {
    const typed = q.trim();
    if (!typed) return [{ title: "Pages", items: FIRST.map((h) => PAGES.find((p) => p.id === h)!).filter(Boolean) }, { title: "Look", items: LOOKS.slice(0, 2) }];
    // Suggestions for the letters before the last one are still good company while the new ones are on their way.
    const items = typed.length > 1 && typed.startsWith(found.q.slice(0, 2)) ? found.items : [];
    return [
      { title: "Pages", items: find(PAGES, typed, 4) },
      { title: "Look", items: find(LOOKS, typed, 4) },
      { title: "Listings", items: items.map((s): Act => ({
        id: `${s.type}-${s.slug}`, name: s.type === "category" ? topicName(s.slug) : s.name, body: s.type === "category" ? "Browse all" : oneOf(s.resource_type ?? ""),
        to: s.type === "category" ? `/explore/${s.slug}` : `/r/${s.slug}`,
      })) },
      { title: "Search", items: [{ id: "search", name: `Search for “${typed}”`, body: "Every listing", to: `/explore?q=${encodeURIComponent(typed)}` } as Act] },
    ].filter((g) => g.items.length);
  }, [q, found]);
  const all = groups.flatMap((g) => g.items);
  const now = Math.min(at, all.length - 1);

  const go = (a: Act | undefined) => {
    if (!a) return;
    if (a.look) return setLook(a.look); // stays open, so that several can be tried
    if (a.run === "surprise") return setLook(surprise());
    if (a.run === "reset") return resetLook();
    box.current?.close();
    if (a.run === "look") openLook();
    else if (a.to?.startsWith("http")) window.open(a.to, "_blank", "noreferrer");
    else if (a.to?.endsWith(".xml")) location.assign(a.to);
    else if (a.to) router.push(a.to);
  };
  const onKey = (e: KeyboardEvent) => {
    const step = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (step) {
      e.preventDefault();
      const next = (now + step + all.length) % all.length;
      setAt(next);
      document.getElementById(`cmd-${next}`)?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter") {
      e.preventDefault();
      go(all[now]);
    }
  };

  let n = -1;
  return (
    <dialog ref={box} className="s-cmd" aria-label="Find anything" onClose={close} onClick={(e) => e.target === box.current && box.current.close()}>
      <div className="s-cmd-in">
        <input autoFocus value={q} placeholder="Find a page, a tool or a look" role="combobox" aria-label="Find a page, a tool or a look" aria-expanded aria-controls="cmd-list"
          aria-activedescendant={now >= 0 ? `cmd-${now}` : undefined} autoComplete="off" spellCheck={false} maxLength={200} onKeyDown={onKey}
          onChange={(e) => {
            setQ(e.target.value);
            setAt(0);
          }} />
        <div id="cmd-list" role="listbox" aria-label="What was found" className="s-cmd-list">
          {groups.map((g) => (
            <div key={g.title} role="group" aria-label={g.title}>
              <h2 aria-hidden>{g.title}</h2>
              {g.items.map((a) => {
                const i = ++n;
                return (
                  <button key={a.id} id={`cmd-${i}`} type="button" role="option" aria-selected={i === now} tabIndex={-1} onPointerMove={() => i !== now && setAt(i)} onClick={() => go(a)}>
                    <b>{a.name}</b>
                    <small>{a.body}</small>
                  </button>
                );
              })}
            </div>
          ))}
        </div>
        <p className="s-cmd-keys" aria-hidden>
          <kbd>↑</kbd> <kbd>↓</kbd> choose <kbd>Enter</kbd> open <kbd>Esc</kbd> close
        </p>
      </div>
    </dialog>
  );
}
