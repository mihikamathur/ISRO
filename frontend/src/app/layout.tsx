import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import Link from "next/link";
import "./globals.css";


const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "ISRO Satellite AQI & HCHO Hotspot Platform",
  description: "Advanced platform for ground AQI estimation and formaldehyde hotspot analysis using CNN-LSTM models.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased dark`}
    >
      <body className="min-h-full flex flex-col bg-zinc-950 text-zinc-50 font-sans">
        {/* Navigation Header */}
        <header className="sticky top-0 z-50 flex h-16 w-full items-center justify-between border-b border-zinc-800 bg-zinc-900/80 px-6 backdrop-blur">
          <div className="flex items-center space-x-3">
            <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 font-bold text-white shadow-md shadow-indigo-600/30">
              AQ
            </span>
            <div>
              <span className="font-bold text-zinc-50 block text-sm leading-tight tracking-tight">ISRO AQI & HCHO</span>
              <span className="text-[10px] text-zinc-400 block leading-tight font-medium">SATELLITE MONITORING</span>
            </div>
          </div>
          
          <nav className="flex items-center space-x-6">
            <Link href="/" className="text-sm font-semibold text-zinc-200 hover:text-indigo-400 transition-colors">
              Live Map
            </Link>
            <span className="text-sm font-semibold text-zinc-500 cursor-not-allowed">Dashboard</span>
            <span className="text-sm font-semibold text-zinc-500 cursor-not-allowed">Hotspots</span>
            <span className="text-sm font-semibold text-zinc-500 cursor-not-allowed">Analytics</span>
            <span className="text-sm font-semibold text-zinc-500 cursor-not-allowed">District View</span>
            <span className="text-sm font-semibold text-zinc-500 cursor-not-allowed">Forecast</span>
            <span className="text-sm font-semibold text-zinc-500 cursor-not-allowed">Admin</span>
          </nav>
        </header>
        
        <main className="flex-1 flex flex-col">{children}</main>
      </body>
    </html>
  );
}
