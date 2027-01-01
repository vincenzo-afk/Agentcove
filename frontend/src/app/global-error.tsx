"use client";

import { useEffect } from "react";
import { reportCrash } from "@/lib/crash";

/** When even the frame of the site cannot be drawn. */
export default function GlobalError({ error, reset }: { error: Error; reset: () => void }) {
  useEffect(() => reportCrash(error), [error]);
  return (
    <html lang="en">
      <body style={{ margin: 0, minHeight: "100vh", display: "grid", placeContent: "center", gap: 16, background: "#000", color: "#fff", font: "18px system-ui", textAlign: "center" }}>
        <h1 style={{ margin: 0 }}>Something went wrong.</h1>
        <p style={{ margin: 0 }}>It is a problem on our side. Please try again.</p>
        <button type="button" onClick={reset} style={{ justifySelf: "center", padding: "10px 24px", borderRadius: 99, border: 0, cursor: "pointer" }}>Try again</button>
      </body>
    </html>
  );
}
