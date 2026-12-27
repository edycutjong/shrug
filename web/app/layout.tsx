import type { Metadata, Viewport } from "next";
import { Hepta_Slab, Radio_Canada } from "next/font/google";
import localFont from "next/font/local";
import type { ReactNode } from "react";
import "./globals.css";

const display = Hepta_Slab({ subsets: ["latin"], weight: "800", variable: "--display" });
const text = Radio_Canada({ subsets: ["latin"], variable: "--text" });
/* M PLUS 1 Code, cut down to the letters used here: from Google Fonts it brings 119 @font-face rules for Japanese, 90 KB of CSS. */
const code = localFont({ src: "./fonts/mplus1code-latin.woff2", weight: "100 700", variable: "--code", adjustFontFallback: false, preload: false });
const tsu = localFont({ src: "./fonts/mplus1code-tsu.woff2", weight: "100 700", variable: "--code-tsu", adjustFontFallback: false, preload: false });

const HEADLINE = "Your coding agents shrug at failing tests. Prove the cause once. The next one knows.";

const SHARE = {
  url: "/og.png",
  width: 1200,
  height: 630,
  alt: "A street map with 464 small figures, one for each test failure of 12 coding agents. 417 of them point at one red street pump labelled tests/test_utils.py; the others shrug.",
};

export const metadata: Metadata = {
  metadataBase: new URL(process.env.SITE_URL ?? "https://shrug.edycu.dev"),
  title: "Shrug: prove the cause once, the next agent knows",
  description: HEADLINE,
  authors: [{ name: "Edy Cu", url: "https://github.com/edycutjong" }],
  alternates: { canonical: "/" },
  openGraph: { siteName: "Shrug", title: "Shrug", description: HEADLINE, url: "/", images: [SHARE], type: "website" },
  twitter: { card: "summary_large_image", title: "Shrug", description: HEADLINE, images: [SHARE] },
};

export const viewport: Viewport = { themeColor: "#e4eae3" };

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${text.variable} ${code.variable} ${tsu.variable}`}>
      <body>{children}</body>
    </html>
  );
}
