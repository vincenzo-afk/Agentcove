import { API_BASE_URL } from "@/lib/hub";

const said = new Set<string>();

/** Tells the site's own server what broke: the message, the line and the page. Nothing about the visitor, and at most five from one page. */
export function reportCrash(error: unknown, at = ""): void {
  const e = error as Partial<Error> | undefined;
  const message = e?.message ? `${e.name || "Error"}: ${e.message}` : String(error ?? "");
  if (!message || e?.name === "AbortError" || e?.name === "ChunkLoadError" || /Loading (CSS )?chunk|dynamically imported module/i.test(message)) return; // an old page after a launch: it loads anew
  if (said.size >= 5 || said.has(message)) return;
  said.add(message);
  const place = (e?.stack || "").split("\n").find((l) => /\.js|\.tsx?/.test(l))?.trim() || at;
  void fetch(`${API_BASE_URL}/crashes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message: message.slice(0, 2000), place: place.slice(0, 2000), path: location.pathname }),
    keepalive: true,
    credentials: "omit",
  }).catch(() => undefined);
}

export function watchForCrashes(): void {
  window.addEventListener("error", (e) => e.message && reportCrash(e.error ?? e.message, `${e.filename}:${e.lineno}`));
  window.addEventListener("unhandledrejection", (e) => reportCrash(e.reason));
}
