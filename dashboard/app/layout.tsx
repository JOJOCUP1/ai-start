import type { Metadata } from "next";
import "./globals.css";
import { Header } from "@/components/Header";

export const metadata: Metadata = {
  title: "Agent Trust Runtime — Control Plane",
  description:
    "Mission control for autonomous agents: watch every action, stop the dangerous ones, prove what happened.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700&family=Space+Mono:wght@400;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="bg-grain min-h-screen">
        <div className="bg-grid min-h-screen">
          <Header />
          <main className="relative z-10 mx-auto max-w-[1320px] px-5 py-5">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}
