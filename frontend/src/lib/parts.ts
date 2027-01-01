/**
 * Going to another page fetches what changes on it. The browser says which page it comes from, so every answer would be one of its
 * own, made by the small server. This asks for the whole page instead: that is the same for everybody, and for the main pages it is a
 * file, which Cloudflare gives to any number of people without counting (see scripts/snapshots.mjs). Where there is no file the
 * Worker asks the server.
 */
const OWN = /^\/(api|md|u|p|published|lucky|account|pair|moderate)(\/|$)|\./; // what somebody has just changed, what differs every time, files

/** A search as a part of an address, when it is made of plain words: however it was typed, it is the same search. */
export function slugOf(q: string): string | null {
  const words = q.trim().toLowerCase().split(/\s+/);
  return q.length <= 80 && words.every((w) => /^[a-z0-9]+$/.test(w)) ? words.join("-") : null;
}

/** The address of the file for a page, or nothing when it has to be asked for as it is. */
export function partOf(url: URL, headers: Record<string, string>): string | null {
  if (headers.rsc !== "1" || headers["next-router-prefetch"] || headers["next-router-segment-prefetch"] || headers["next-hmr-refresh"]) return null;
  if (/refetch/.test(headers["next-router-state-tree"] ?? "")) return null; // somebody asked for it anew
  if (OWN.test(url.pathname)) return null;
  const asked = [...url.searchParams.keys()].filter((k) => k !== "_rsc");
  if (asked.length) {
    const words = asked.join() === "q" && /^\/explore(\/[a-z0-9-]+)?$/.test(url.pathname) && slugOf(url.searchParams.get("q")!);
    return words ? `/_part${url.pathname}/q/${words}.rsc` : null;
  }
  return `/_part/${url.pathname.slice(1) || "home"}.rsc`;
}

export function askForWholePages(): void {
  const real = window.fetch;
  window.fetch = async (input, init) => {
    const part = input instanceof URL && input.origin === location.origin && init?.headers && !(init.headers instanceof Headers) ? partOf(input, init.headers as Record<string, string>) : null;
    if (!part) return real(input, init);
    try {
      const r = await real(part, { signal: init!.signal, priority: init!.priority, headers: { rsc: "1" } });
      // Next.js takes the address of the page from the answer, so it has to be the one it asked for.
      if (r.ok && !r.redirected && r.headers.get("content-type")?.startsWith("text/x-component"))
        return { ok: true, status: 200, redirected: false, url: String(input), headers: r.headers, body: r.body } as Response;
    } catch (e) {
      if (init!.signal?.aborted) throw e;
    }
    return real(input, init);
  };
}
