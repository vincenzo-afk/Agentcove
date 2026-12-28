import "./globals.css";
import { SITE_URL } from "@/lib/catalogue";

export const metadata = {
  metadataBase: new URL(SITE_URL),
  title: "Agentcove Dashboard",
  description: "Agent registry and network dashboard for Agentcove",
  // The operator pages directly below. The website itself, in (site), says otherwise.
  robots: { index: false },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body>{children}</body>
    </html>
  );
}
