"use client";

import { useEffect, useState } from "react";
import { MapContainer, TileLayer, Rectangle, Tooltip } from "react-leaflet";
import L from "leaflet";

// Leaflet marker icons fix for Next.js
useEffectEventFix();

function useEffectEventFix() {
  if (typeof window !== "undefined") {
    // @ts-ignore
    delete L.Icon.Default.prototype._getIconUrl;
    L.Icon.Default.mergeOptions({
      iconRetinaUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png",
      iconUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png",
      shadowUrl: "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png",
    });
  }
}

interface Prediction {
  id: number;
  date: string;
  lat: number;
  lon: number;
  predicted_aqi: number;
  confidence: number;
}

function getAqiColor(aqi: number): string {
  if (aqi <= 50) return "#00E400";
  if (aqi <= 100) return "#91FF47";
  if (aqi <= 200) return "#FFFF00";
  if (aqi <= 300) return "#FF7E00";
  if (aqi <= 400) return "#FF0000";
  return "#7E0023";
}

function getAqiCategory(aqi: number): string {
  if (aqi <= 50) return "Good";
  if (aqi <= 100) return "Satisfactory";
  if (aqi <= 200) return "Moderate";
  if (aqi <= 300) return "Poor";
  if (aqi <= 400) return "Very Poor";
  return "Severe";
}

export default function MapComponent() {
  const [predictions, setPredictions] = useState<Prediction[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedDate, setSelectedDate] = useState<string>("");

  useEffect(() => {
    async function fetchMapData() {
      try {
        setLoading(true);
        const url = selectedDate
          ? `http://localhost:8000/map?date=${selectedDate}`
          : "http://localhost:8000/map";
        const res = await fetch(url);
        if (!res.ok) throw new Error("Failed to fetch map data");
        const data = await res.json();
        setPredictions(data);
        if (data.length > 0 && !selectedDate) {
          setSelectedDate(data[0].date);
        }
        setError(null);
      } catch (err: any) {
        setError(err.message || "An error occurred");
      } finally {
        setLoading(false);
      }
    }
    fetchMapData();
  }, [selectedDate]);

  const GRID_RES = 0.05;
  const HALF_RES = GRID_RES / 2;

  return (
    <div className="relative h-[calc(100vh-64px)] w-full">
      {/* Date selector & info card */}
      <div className="absolute top-4 left-4 z-[1000] bg-white dark:bg-zinc-900 p-4 rounded-xl shadow-xl border border-zinc-200 dark:border-zinc-800 w-80">
        <h2 className="text-lg font-bold text-zinc-900 dark:text-white mb-2">Live AQI Predictions Map</h2>
        <p className="text-xs text-zinc-500 dark:text-zinc-400 mb-4">
          Visualizing predicted ground-level AQI compiled from CNN-LSTM modeling.
        </p>

        {predictions.length > 0 && (
          <div className="mb-4">
            <label className="block text-xs font-semibold text-zinc-500 dark:text-zinc-400 uppercase tracking-wider mb-1">
              Select Map Date
            </label>
            <input
              type="date"
              value={selectedDate}
              onChange={(e) => setSelectedDate(e.target.value)}
              className="w-full bg-zinc-100 dark:bg-zinc-800 text-zinc-950 dark:text-zinc-50 p-2 rounded-lg border border-zinc-300 dark:border-zinc-700 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
        )}

        {loading ? (
          <div className="text-sm text-zinc-500">Loading spatial grid...</div>
        ) : error ? (
          <div className="text-sm text-red-500">Error: {error}</div>
        ) : (
          <div>
            <div className="text-xs text-zinc-500 mb-4">
              Showing <span className="font-bold text-indigo-500">{predictions.length}</span> grid points.
            </div>

            {/* Map Legend */}
            <div className="space-y-1">
              <span className="block text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-2">AQI Scale</span>
              {[
                { label: "Good (0-50)", color: "#00E400" },
                { label: "Satisfactory (51-100)", color: "#91FF47" },
                { label: "Moderate (101-200)", color: "#FFFF00" },
                { label: "Poor (201-300)", color: "#FF7E00" },
                { label: "Very Poor (301-400)", color: "#FF0000" },
                { label: "Severe (401+)", color: "#7E0023" },
              ].map((item) => (
                <div key={item.label} className="flex items-center space-x-2 text-xs text-zinc-700 dark:text-zinc-300">
                  <span className="w-4 h-4 rounded" style={{ backgroundColor: item.color }} />
                  <span>{item.label}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Map rendering */}
      <MapContainer
        center={[30.2, 75.5]}
        zoom={7}
        className="h-full w-full"
        style={{ background: "#f0f2f5" }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
          url="https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png"
        />

        {!loading &&
          predictions.map((p) => {
            const bounds: [number, number][] = [
              [p.lat - HALF_RES, p.lon - HALF_RES],
              [p.lat + HALF_RES, p.lon + HALF_RES],
            ];
            const color = getAqiColor(p.predicted_aqi);

            return (
              <Rectangle
                key={p.id}
                bounds={bounds}
                pathOptions={{
                  fillColor: color,
                  fillOpacity: 0.45,
                  color: color,
                  weight: 0,
                  stroke: false,
                }}
              >
                <Tooltip sticky>
                  <div className="text-xs">
                    <div><strong>Lat:</strong> {p.lat.toFixed(3)}</div>
                    <div><strong>Lon:</strong> {p.lon.toFixed(3)}</div>
                    <div><strong>AQI:</strong> {p.predicted_aqi.toFixed(1)} ({getAqiCategory(p.predicted_aqi)})</div>
                    <div><strong>Confidence:</strong> {(p.confidence * 100).toFixed(0)}%</div>
                  </div>
                </Tooltip>
              </Rectangle>
            );
          })}
      </MapContainer>
    </div>
  );
}
