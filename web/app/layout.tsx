import type { Metadata, Viewport } from "next";
import { Hepta_Slab, M_PLUS_1_Code, Radio_Canada } from "next/font/google";
import type { ReactNode } from "react";
import "./globals.css";

const display = Hepta_Slab({ subsets: ["latin"], weight: "800", variable: "--display" });
const text = Radio_Canada({ subsets: ["latin"], variable: "--text" });
const code = M_PLUS_1_Code({ subsets: ["latin"], variable: "--code" });

const HEADLINE = "Your coding agents shrug at failing tests. Now the next one already knows why.";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.SITE_URL ?? "https://shrug.edycu.dev"),
  title: "Shrug: the next agent already knows why",
  description: HEADLINE,
  alternates: { canonical: "/" },
  openGraph: { title: "Shrug", description: HEADLINE, url: "/", images: ["/og.png"], type: "website" },
  twitter: { card: "summary_large_image", title: "Shrug", description: HEADLINE, images: ["/og.png"] },
};

export const viewport: Viewport = { themeColor: "#e4eae3" };

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${text.variable} ${code.variable}`}>
      <body>{children}</body>
    </html>
  );
}
