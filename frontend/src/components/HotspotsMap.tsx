"use client";

import { useEffect, useState } from "react";
import { MapContainer, TileLayer, CircleMarker, Tooltip } from "react-leaflet";
import { API_BASE, getSeverityColor } from "../lib/api";

interface Hotspot {
  id: number;
  date: string;
  lat: number;
  lon: number;
  severity: number;
  source: string;
}

export default function HotspotsMap() {
  const [hotspots, setHotspots] = useState<Hotspot[]>([]);
  const [selectedDate, setSelectedDate] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      try {
        setLoading(true);
        const url = selectedDate
          ? `${API_BASE}/hotspots?date=${selectedDate}`
          : `${API_BASE}/hotspots`;
        const res = await fetch(url);
        if (!res.ok) throw new Error("Failed to fetch hotspots");
        const data: Hotspot[] = await res.json();
        setHotspots(data);
        if (data.length > 0 && !selectedDate) setSelectedDate(data[0].date);
        setError(null);
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : "An error occurred");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [selectedDate]);

  const biomassCount = hotspots.filter((h) => h.source === "biomass_burning").length;

  return (
    <div className="relative h-[calc(100vh-64px)] w-full">
      <div className="absolute top-4 left-4 z-[1000] bg-white dark:bg-zinc-900 p-4 rounded-xl shadow-xl border border-zinc-200 dark:border-zinc-800 w-80">
        <h2 className="text-lg font-bold text-zinc-900 dark:text-white mb-2">HCHO Hotspots</h2>
        <p className="text-xs text-zinc-500 dark:text-zinc-400 mb-4">
          Formaldehyde anomalies correlated with NASA FIRMS active fires.
        </p>

        {hotspots.length > 0 && (
          <div className="mb-4">
            <label className="block text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-1">
              Select Date
            </label>
            <input
              type="date"
              value={selectedDate}
              onChange={(e) => setSelectedDate(e.target.value)}
              className="w-full bg-zinc-100 dark:bg-zinc-800 text-zinc-950 dark:text-zinc-50 p-2 rounded-lg border border-zinc-300 dark:border-zinc-700 text-sm"
            />
          </div>
        )}

        {loading ? (
          <div className="text-sm text-zinc-500">Loading hotspots...</div>
        ) : error ? (
          <div className="text-sm text-red-500">Error: {error}</div>
        ) : (
          <div className="space-y-2 text-xs text-zinc-600 dark:text-zinc-300">
            <div>
              Active hotspots: <span className="font-bold text-orange-500">{hotspots.length}</span>
            </div>
            <div>
              Biomass burning linked: <span className="font-bold text-red-500">{biomassCount}</span>
            </div>
          </div>
        )}
      </div>

      <MapContainer center={[30.2, 75.5]} zoom={7} className="h-full w-full">
        <TileLayer
          attribution='&copy; OpenStreetMap &copy; CARTO'
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        />
        {!loading &&
          hotspots.map((h) => (
            <CircleMarker
              key={h.id}
              center={[h.lat, h.lon]}
              radius={Math.min(12, 4 + h.severity * 4)}
              pathOptions={{
                fillColor: getSeverityColor(h.severity),
                fillOpacity: 0.75,
                color: "#fff",
                weight: 1,
              }}
            >
              <Tooltip sticky>
                <div className="text-xs">
                  <div><strong>Lat:</strong> {h.lat.toFixed(3)}</div>
                  <div><strong>Lon:</strong> {h.lon.toFixed(3)}</div>
                  <div><strong>Severity:</strong> {h.severity.toFixed(2)}</div>
                  <div><strong>Source:</strong> {h.source}</div>
                </div>
              </Tooltip>
            </CircleMarker>
          ))}
      </MapContainer>
    </div>
  );
}
