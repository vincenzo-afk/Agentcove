import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Suggest a listing — Agentcove",
  description: "Tell us about an AI tool, model, agent or MCP server that is missing, or correct a listing.",
  alternates: { canonical: "/explore/submit" },
};

export default function Layout({ children }: { children: ReactNode }) {
  return children;
}
