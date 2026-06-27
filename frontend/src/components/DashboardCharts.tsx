"use client";

import { useEffect, useState } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  BarChart,
  Bar,
} from "recharts";
import { API_BASE, getAqiCategory, getAqiColor } from "../lib/api";

interface HistoryPoint {
  date: string;
  predicted_aqi: number | null;
  ground_truth_aqi: number | null;
  no2: number | null;
  hcho: number | null;
}

interface TodayPrediction {
  predicted_aqi: number;
  lat: number;
  lon: number;
}

const STATIONS = [
  { name: "Mandir Marg", lat: 28.6341, lon: 77.2005 },
  { name: "Anand Vihar", lat: 28.6476, lon: 77.3158 },
  { name: "RK Puram", lat: 28.5648, lon: 77.1887 },
];

export default function DashboardCharts() {
  const [history, setHistory] = useState<HistoryPoint[]>([]);
  const [todayAvg, setTodayAvg] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedStation, setSelectedStation] = useState(STATIONS[0]);

  useEffect(() => {
    async function load() {
      try {
        setLoading(true);
        const [histRes, todayRes] = await Promise.all([
          fetch(`${API_BASE}/history?lat=${selectedStation.lat}&lon=${selectedStation.lon}`),
          fetch(`${API_BASE}/today`),
        ]);
        if (histRes.ok) {
          const histData = await histRes.json();
          setHistory(histData.points ?? []);
        }
        if (todayRes.ok) {
          const todayData: TodayPrediction[] = await todayRes.json();
          if (todayData.length > 0) {
            const avg =
              todayData.reduce((s, p) => s + p.predicted_aqi, 0) / todayData.length;
            setTodayAvg(avg);
          }
        }
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [selectedStation]);

  const chartData = history.map((p) => ({
    date: p.date,
    predicted: p.predicted_aqi,
    observed: p.ground_truth_aqi,
    no2: p.no2 ? p.no2 * 1e6 : null,
  }));

  const latestPredicted = history.length > 0 ? history[history.length - 1].predicted_aqi : null;

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-zinc-50">AQI Dashboard</h1>
        <p className="text-sm text-zinc-400 mt-1">
          Time-series trends for Delhi-NCR monitoring stations
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {STATIONS.map((s) => (
          <button
            key={s.name}
            onClick={() => setSelectedStation(s)}
            className={`px-4 py-2 rounded-lg text-sm font-semibold transition-colors ${
              selectedStation.name === s.name
                ? "bg-indigo-600 text-white"
                : "bg-zinc-800 text-zinc-300 hover:bg-zinc-700"
            }`}
          >
            {s.name}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <StatCard
          label="Regional Mean AQI (Today)"
          value={todayAvg?.toFixed(1) ?? "—"}
          sub={todayAvg ? getAqiCategory(todayAvg) : ""}
          color={todayAvg ? getAqiColor(todayAvg) : undefined}
        />
        <StatCard
          label={`Latest at ${selectedStation.name}`}
          value={latestPredicted?.toFixed(1) ?? "—"}
          sub={latestPredicted ? getAqiCategory(latestPredicted) : ""}
          color={latestPredicted ? getAqiColor(latestPredicted) : undefined}
        />
        <StatCard label="History Points" value={String(history.length)} sub="available dates" />
      </div>

      {loading ? (
        <div className="text-zinc-400">Loading charts...</div>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <ChartCard title="Predicted vs Observed AQI">
            <ResponsiveContainer width="100%" height={300}>
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                <XAxis dataKey="date" tick={{ fill: "#aaa", fontSize: 11 }} />
                <YAxis tick={{ fill: "#aaa", fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#18181b", border: "1px solid #333" }} />
                <Legend />
                <Line type="monotone" dataKey="predicted" stroke="#818cf8" strokeWidth={2} dot={false} name="Predicted AQI" />
                <Line type="monotone" dataKey="observed" stroke="#34d399" strokeWidth={2} dot={false} name="Ground Truth" />
              </LineChart>
            </ResponsiveContainer>
          </ChartCard>

          <ChartCard title="NO₂ Column Density (×10⁶ mol/m²)">
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={chartData.slice(-30)}>
                <CartesianGrid strokeDasharray="3 3" stroke="#333" />
                <XAxis dataKey="date" tick={{ fill: "#aaa", fontSize: 10 }} />
                <YAxis tick={{ fill: "#aaa", fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#18181b", border: "1px solid #333" }} />
                <Bar dataKey="no2" fill="#f97316" name="NO₂" />
              </BarChart>
            </ResponsiveContainer>
          </ChartCard>
        </div>
      )}
    </div>
  );
}

function StatCard({
  label,
  value,
  sub,
  color,
}: {
  label: string;
  value: string;
  sub: string;
  color?: string;
}) {
  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-5">
      <p className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">{label}</p>
      <p className="text-3xl font-bold mt-2" style={{ color: color ?? "#f4f4f5" }}>
        {value}
      </p>
      {sub && <p className="text-sm text-zinc-400 mt-1">{sub}</p>}
    </div>
  );
}

function ChartCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-5">
      <h3 className="text-sm font-semibold text-zinc-300 mb-4">{title}</h3>
      {children}
    </div>
  );
}
