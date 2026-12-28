import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Agents you can try — Agentcove",
  description: "Find an agent on the network, send it a task and see what comes back.",
  alternates: { canonical: "/hub" },
};

export default function Layout({ children }: { children: ReactNode }) {
  return children;
}
