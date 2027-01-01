"use client";

import { useCallback, useEffect, useState } from "react";
import { call } from "@/lib/moderation";

interface Row { key: string; kind: string; message: string; place: string; path: string; count: number; first_at: string; last_at: string }
const FROM: Record<string, string> = { browser: "In a visitor's browser", page: "While drawing a page", server: "In the server", timer: "In the timed work" };

/** What broke on the site, the latest first. */
export function Crashes() {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [error, setError] = useState("");
  const load = useCallback(() => call<{ items: Row[] }>("/crashes", {}, "moderator").then((d) => setRows(d.items), (e: Error) => setError(e.message)), []);
  useEffect(() => void load(), [load]);
  const mended = (key: string) => void call(`/crashes/${key}`, { method: "DELETE" }, "moderator").then(load, (e: Error) => setError(e.message));
  return (
    <>
      {error && <p className="s-error">{error}</p>}
      {rows?.length === 0 && <p className="s-empty">Nothing broke in the last 30 days.</p>}
      <ul className="s-mod-list">
        {rows?.map((r) => (
          <li key={r.key} className="s-mod-item">
            <h3>{r.message}</h3>
            <p>{FROM[r.kind] || r.kind} · {r.count} {r.count === 1 ? "time" : "times"} · last {r.last_at.slice(0, 16).replace("T", " ")} UTC</p>
            <p className="s-muted">{r.path}{r.place && ` · ${r.place}`}</p>
            <div className="s-mod-actions">
              <button type="button" className="s-btn s-btn-sm" onClick={() => mended(r.key)}>Mended</button>
            </div>
          </li>
        ))}
      </ul>
    </>
  );
}
