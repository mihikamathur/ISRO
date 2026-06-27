"use client";

import dynamic from "next/dynamic";

const HotspotsMap = dynamic(() => import("../../components/HotspotsMap"), {
  ssr: false,
  loading: () => (
    <div className="flex h-[calc(100vh-64px)] w-full items-center justify-center bg-zinc-950 text-zinc-400">
      Loading hotspots map...
    </div>
  ),
});

export default function HotspotsPage() {
  return <HotspotsMap />;
}
