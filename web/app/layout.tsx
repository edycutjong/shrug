import type { Metadata } from "next";
import { Hepta_Slab, M_PLUS_1_Code, Radio_Canada } from "next/font/google";
import type { ReactNode } from "react";
import "./globals.css";

const display = Hepta_Slab({ subsets: ["latin"], weight: "800", variable: "--display" });
const text = Radio_Canada({ subsets: ["latin"], variable: "--text" });
const code = M_PLUS_1_Code({ subsets: ["latin"], variable: "--code" });

export const metadata: Metadata = {
  title: "Shrug",
  description: "Your coding agents wave failing tests away. Shrug is being built to keep those shrugs in one shared memory until the cause has a name.",
};

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className={`${display.variable} ${text.variable} ${code.variable}`}>
      <body>{children}</body>
    </html>
  );
}
