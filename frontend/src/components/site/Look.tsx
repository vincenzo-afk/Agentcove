"use client";

import { useEffect, useRef, useState } from "react";
import { ROWS } from "@/lib/look-rows";
import { PRESETS, styleCode } from "@/lib/look-share";
import { TOPICS, topicName } from "@/lib/plain";
import { type Choice, type Look, MOST_TOPICS, forget, resetLook, setLook, spreadLook, surprise, useLook, useSeen } from "@/lib/look";

const SPREADS: Choice[] = ["theme", "pictures", "ink", "letters", "corners", "backdrop"];

/** The settings, beside the page, so that every change can be seen at once. */
export default function LookPanel({ close }: { close: () => void }) {
  const box = useRef<HTMLDialogElement>(null);
  const look = useLook();
  const seen = useSeen();
  useEffect(() => {
    const d = box.current!;
    if (!d.open) d.showModal();
  }, []);
  const [copied, setCopied] = useState<"" | "Copied" | "Blocked">("");
  const style = styleCode(look);
  const share = async () => {
    try {
      await navigator.clipboard.writeText(`${location.origin}/?look=${style}`);
      setCopied("Copied");
    } catch {
      setCopied("Blocked"); // the browser does not let the page use the clipboard
    }
    window.setTimeout(() => setCopied(""), 2200);
  };
  const topic = (slug: string) =>
    setLook({ topics: look.topics.includes(slug) ? look.topics.filter((t) => t !== slug) : [...look.topics, slug] });
  const full = look.topics.length >= MOST_TOPICS;

  return (
    <dialog ref={box} className="s-look" aria-labelledby="look-title" onClose={close} onClick={(e) => e.target === box.current && box.current.close()}>
      <div className="s-look-in">
        <header>
          <h2 id="look-title">Look</h2>
          <button type="button" className="s-look-x" aria-label="Close" onClick={() => box.current!.close()}>
            <svg viewBox="0 0 14 14" width="14" height="14" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" aria-hidden>
              <path d="m1 1 12 12M13 1 1 13" />
            </svg>
          </button>
        </header>
        <p className="s-look-note">Make the site yours. Changes show at once and are kept in this browser only.</p>

        <fieldset>
          <legend>Styles</legend>
          <p>Six to start from. Surprise mixes a new one every time, and Share copies a link that offers yours to somebody else.</p>
          <div className="s-look-styles">
            {PRESETS.map((p) => (
              <button key={p.name} type="button" aria-pressed={styleCode(p.style) === style} onClick={(e) => spreadLook(p.style, e.currentTarget)}
                data-tone={p.style.theme} data-ink={p.style.ink} data-letters={p.style.letters} data-corners={p.style.corners} data-backdrop={p.style.backdrop}>
                <b aria-hidden>Aa</b>
                <span>{p.name}</span>
              </button>
            ))}
          </div>
          <div className="s-look-row">
            <button type="button" className="s-btn s-btn-sm" onClick={(e) => spreadLook(surprise(), e.currentTarget)}>
              Surprise
            </button>
            <button type="button" className="s-btn s-btn-sm s-btn-ghost" onClick={share}>
              <span aria-live="polite">{copied || "Share"}</span>
            </button>
          </div>
        </fieldset>

        {ROWS.map((r) => (
          <fieldset key={r.key}>
            <legend>{r.name}</legend>
            <p>{r.body}</p>
            <div className="s-look-pick">
              {r.options.map(([value, name]) => (
                <label key={value}>
                  <input type="radio" name={`look-${r.key}`} checked={look[r.key] === value} onChange={(e) => {
                      const change = { [r.key]: value } as Partial<Look>;
                      if (SPREADS.includes(r.key)) spreadLook(change, e.currentTarget.parentElement!);
                      else setLook(change);
                    }} />
                  <span>{name}</span>
                </label>
              ))}
            </div>
          </fieldset>
        ))}

        <fieldset>
          <legend>Topics</legend>
          <p>
            Choose up to {MOST_TOPICS}. They come first on the home page. <span role="status">{look.topics.length} chosen.</span>
          </p>
          <div className="s-look-topics">
            {Object.keys(TOPICS).map((slug) => {
              const on = look.topics.includes(slug);
              return (
                <label key={slug}>
                  <input type="checkbox" checked={on} disabled={full && !on} onChange={() => topic(slug)} />
                  <span>{topicName(slug)}</span>
                </label>
              );
            })}
          </div>
        </fieldset>

        <fieldset>
          <legend>History</legend>
          <p>Shows the last things you opened on the home page. Nobody else can see them.</p>
          <div className="s-look-pick">
            {([[true, "On"], [false, "Off"]] as const).map(([value, name]) => (
              <label key={name}>
                <input type="radio" name="look-remember" checked={look.remember === value} onChange={() => setLook({ remember: value })} />
                <span>{name}</span>
              </label>
            ))}
          </div>
          {seen.length > 0 && (
            <button type="button" className="s-look-link" onClick={forget}>
              Clear history
            </button>
          )}
        </fieldset>

        <footer>
          <button type="button" className="s-btn s-btn-sm s-btn-ghost" onClick={resetLook}>
            Reset
          </button>
          <button type="button" className="s-btn s-btn-sm" onClick={() => box.current!.close()}>
            Done
          </button>
        </footer>
      </div>
    </dialog>
  );
}
