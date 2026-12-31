import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Connect your AI app — Fyndagent",
  description: "Use Fyndagent from Claude, Cursor, VS Code and other AI apps with one message, or join a computer with one command.",
  alternates: { canonical: "/connect" },
};

export default function Layout({ children }: { children: ReactNode }) {
  return children;
}
