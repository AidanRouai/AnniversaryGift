import type { Metadata, Viewport } from "next";
import "@fontsource/dela-gothic-one/latin-400.css";
import "@fontsource/caveat-brush/latin-400.css";
import "@fontsource-variable/bricolage-grotesque/wdth.css";
import "./globals.css";
import config from "../lib/config";

export const metadata: Metadata = {
  title: `For ${config.name}`,
  robots: { index: false, follow: false, nocache: true, googleBot: { index: false, follow: false, noimageindex: true } },
  referrer: "no-referrer",
};
export const viewport: Viewport = { width: "device-width", initialScale: 1, viewportFit: "cover", themeColor: "#ff5a36" };

export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
