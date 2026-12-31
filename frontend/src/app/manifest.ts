import type { MetadataRoute } from "next";
import { ABOUT } from "@/lib/discovery";

/** For people who put the site on their home screen. */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Fyndagent",
    short_name: "Fyndagent",
    description: ABOUT,
    id: "/",
    start_url: "/",
    display: "standalone",
    background_color: "#050505",
    theme_color: "#050505",
    icons: [
      { src: "/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icon-maskable.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
