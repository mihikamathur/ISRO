"use client";

import dynamic from "next/dynamic";

// Dynamically import MapComponent to prevent window object compilation error on Next.js server-side build
const MapComponent = dynamic(() => import("../components/MapComponent"), {
  ssr: false,
  loading: () => (
    <div className="flex h-[calc(100vh-64px)] w-full items-center justify-center bg-zinc-950 text-zinc-400">
      <div className="flex flex-col items-center space-y-4">
        <div className="h-12 w-12 animate-spin rounded-full border-4 border-indigo-500 border-t-transparent" />
        <p className="text-sm font-semibold">Initializing Interactive Map...</p>
      </div>
    </div>
  ),
});

export default function Home() {
  return (
    <div className="flex flex-1 flex-col">
      <MapComponent />
    </div>
  );
}

