"use client";

import { useRouter } from "next/navigation";
import { FormEvent, KeyboardEvent, useEffect, useRef, useState } from "react";
import { announceMove } from "@/components/site/Loader";
import { calm } from "@/lib/look";
import { API_BASE_URL } from "@/lib/hub";
import { oneOf, topicName } from "@/lib/plain";
import EXAMPLES from "@/lib/examples.json"; // their results are stored at every launch (scripts/snapshots.mjs)

interface Suggestion {
  type: "category" | "resource";
  slug: string;
  name: string;
  resource_type?: string;
}

/** Universal search: autocomplete while typing, natural-language requests on submit. */
export function SearchBox({
  initial = "",
  action = "/explore",
  large = false,
  examples = false,
  keep = "",
  placeholder = "What do you want to do?",
}: {
  initial?: string;
  action?: string;
  large?: boolean;
  examples?: boolean;
  /** Filters already chosen, as a query string: a new search stays inside them. */
  keep?: string;
  placeholder?: string;
}) {
  const router = useRouter();
  const [q, setQ] = useState(initial);
  const [items, setItems] = useState<Suggestion[]>([]);
  const [active, setActive] = useState(-1);
  const [open, setOpen] = useState(false);
  const timer = useRef<number>();
  const field = useRef<HTMLInputElement>(null);

  // The large box shows what one could ask, typed like somebody would. Three times, then it rests; at once when it is used.
  useEffect(() => {
    const el = field.current;
    if (!large || !el || calm()) return;
    let wait = 0;
    const mixed = [...EXAMPLES].sort(() => Math.random() - 0.5); // others on every visit
    const stop = () => {
      window.clearTimeout(wait);
      el.placeholder = placeholder;
    };
    const type = (n: number, i: number) => {
      const text = mixed[n];
      if (document.activeElement === el || el.value) return stop();
      el.placeholder = text.slice(0, i);
      if (i < text.length) wait = window.setTimeout(type, 40 + ((i * 37) % 5) * 9 + (text[i] === " " ? 45 : 0), n, i + 1);
      else wait = window.setTimeout(n < 2 ? type : stop, 1700, n + 1, 1);
    };
    wait = window.setTimeout(type, 2600, 0, 1);
    el.addEventListener("focus", stop);
    return () => {
      stop();
      el.removeEventListener("focus", stop);
    };
  }, [large, placeholder]);

  // The answer may be the one of somebody who typed the same in small letters: what is in the box stays as it was typed.
  useEffect(() => setQ((now) => (now.trim().replace(/\s+/g, " ").toLowerCase() === initial.toLowerCase() ? now : initial)), [initial]);

  useEffect(() => {
    window.clearTimeout(timer.current);
    if (q.trim().length < 2) {
      setItems([]);
      return;
    }
    const ctrl = new AbortController();
    timer.current = window.setTimeout(async () => {
      try {
        const resp = await fetch(`${API_BASE_URL}/catalogue/suggest?q=${encodeURIComponent(q)}`, {
          signal: ctrl.signal,
        });
        if (resp.ok) setItems(((await resp.json()) as { suggestions: Suggestion[] }).suggestions);
      } catch {
        /* suggestions are optional */
      }
    }, 160);
    return () => {
      ctrl.abort();
      window.clearTimeout(timer.current);
    };
  }, [q]);

  const go = (s?: Suggestion) => {
    setOpen(false);
    announceMove();
    if (s) router.push(s.type === "category" ? `/explore/${s.slug}` : `/r/${s.slug}`);
    else {
      const qs = new URLSearchParams(keep);
      if (q.trim()) qs.set("q", q.trim());
      router.push(qs.size ? `${action}?${qs}` : action);
    }
  };

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    go(active >= 0 ? items[active] : undefined);
  };

  const onKey = (e: KeyboardEvent<HTMLInputElement>) => {
    if (!items.length) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setOpen(true);
      setActive((a) => (a + 1) % items.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((a) => (a <= 0 ? items.length - 1 : a - 1));
    } else if (e.key === "Escape") {
      setOpen(false);
      setActive(-1);
    }
  };

  return (
    <div className={`s-usearch ${large ? "is-large" : ""}`}>
      <form role="search" onSubmit={onSubmit} action={action}>
        {[...new URLSearchParams(keep)].map(([k, v], i) => (
          <input key={i} type="hidden" name={k} value={v} />
        ))}
        <span aria-hidden>⌕</span>
        <input
          ref={field}
          name="q"
          value={q}
          placeholder={placeholder}
          role="combobox"
          aria-label="Describe what you need"
          aria-autocomplete="list"
          aria-expanded={open && items.length > 0}
          aria-controls="s-usearch-list"
          aria-activedescendant={active >= 0 ? `s-opt-${active}` : undefined}
          autoComplete="off"
          onChange={(e) => {
            setQ(e.target.value);
            setOpen(true);
            setActive(-1);
          }}
          onFocus={() => setOpen(true)}
          onBlur={() => window.setTimeout(() => setOpen(false), 120)}
          onKeyDown={onKey}
        />
        <button type="submit" className="s-btn">
          Search
        </button>
      </form>
      {open && items.length > 0 && (
        <ul id="s-usearch-list" role="listbox" className="s-usearch-list">
          {items.map((s, i) => (
            <li key={`${s.type}-${s.slug}`} role="option" aria-selected={i === active} id={`s-opt-${i}`}>
              <button type="button" className={i === active ? "is-on" : ""} onMouseDown={() => go(s)}>
                <span>{s.type === "category" ? topicName(s.slug) : s.name}</span>
                <small>{s.type === "category" ? "Browse all" : oneOf(s.resource_type || "")}</small>
              </button>
            </li>
          ))}
        </ul>
      )}
      {examples && (
        <div className="s-usearch-eg">
          <span>For example:</span>
          {EXAMPLES.map((e) => (
            <button key={e} type="button" onClick={() => {
                announceMove();
                router.push(`${action}?q=${encodeURIComponent(e)}`);
              }}>
              {e}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
