"use client";

import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { API_BASE } from "../lib/api";

interface ModelMetrics {
  rmse: number;
  mae: number;
  r2: number;
}

interface Analytics {
  region: string;
  model_comparison: Record<string, ModelMetrics>;
  hcho_fire_correlation: number;
  hcho_fire_p_value: number;
  total_predictions: number;
  total_hotspots: number;
  latest_prediction_date: string | null;
  latest_hotspot_date: string | null;
  dbscan_clusters: number;
}

export default function AnalyticsView() {
  const [data, setData] = useState<Analytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/analytics`)
      .then((r) => {
        if (!r.ok) throw new Error("Failed to load analytics");
        return r.json();
      })
      .then(setData)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const comparisonData = data
    ? Object.entries(data.model_comparison).map(([model, m]) => ({
        model: model === "cnn_lstm" ? "CNN-LSTM" : "Baseline",
        RMSE: m.rmse,
        MAE: m.mae,
        "R²": m.r2,
      }))
    : [];

  if (loading) return <div className="p-6 text-zinc-400">Loading analytics...</div>;
  if (error) return <div className="p-6 text-red-400">Error: {error}</div>;
  if (!data) return null;

  return (
    <div className="p-6 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-zinc-50">Analytics</h1>
        <p className="text-sm text-zinc-400 mt-1">
          Model performance and HCHO-fire correlation for {data.region}
        </p>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <MetricCard label="Predictions in DB" value={data.total_predictions.toLocaleString()} />
        <MetricCard label="Hotspot Records" value={data.total_hotspots.toLocaleString()} />
        <MetricCard label="DBSCAN Clusters" value={String(data.dbscan_clusters)} />
        <MetricCard
          label="HCHO–Fire Correlation"
          value={`r = ${data.hcho_fire_correlation.toFixed(2)}`}
          sub={`p = ${data.hcho_fire_p_value.toExponential(1)}`}
        />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-5">
          <h3 className="text-sm font-semibold text-zinc-300 mb-4">Model Comparison (Test Set)</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={comparisonData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#333" />
              <XAxis dataKey="model" tick={{ fill: "#aaa" }} />
              <YAxis tick={{ fill: "#aaa" }} />
              <Tooltip contentStyle={{ background: "#18181b", border: "1px solid #333" }} />
              <Legend />
              <Bar dataKey="RMSE" fill="#818cf8" />
              <Bar dataKey="MAE" fill="#34d399" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-5">
          <h3 className="text-sm font-semibold text-zinc-300 mb-4">R² Score Comparison</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={comparisonData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#333" />
              <XAxis dataKey="model" tick={{ fill: "#aaa" }} />
              <YAxis domain={[0, 1]} tick={{ fill: "#aaa" }} />
              <Tooltip contentStyle={{ background: "#18181b", border: "1px solid #333" }} />
              <Bar dataKey="R²" fill="#f97316" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-5">
        <h3 className="text-sm font-semibold text-zinc-300 mb-3">Data Freshness</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm text-zinc-400">
          <div>
            Latest prediction date:{" "}
            <span className="text-zinc-200 font-semibold">
              {data.latest_prediction_date ?? "No data"}
            </span>
          </div>
          <div>
            Latest hotspot date:{" "}
            <span className="text-zinc-200 font-semibold">
              {data.latest_hotspot_date ?? "No data"}
            </span>
          </div>
        </div>
      </div>

      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-5 text-sm text-zinc-400 leading-relaxed">
        <h3 className="text-sm font-semibold text-zinc-300 mb-2">Key Finding</h3>
        HCHO hotspots during the Oct–Nov stubble burning season are consistently shifted
        50–150 km downwind (south-east) from primary fire locations in Punjab/Haryana,
        aligned with prevailing north-westerly wind vectors (3.5–5.0 m/s).
      </div>
    </div>
  );
}

function MetricCard({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4">
      <p className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">{label}</p>
      <p className="text-xl font-bold text-zinc-50 mt-1">{value}</p>
      {sub && <p className="text-xs text-zinc-500 mt-1">{sub}</p>}
    </div>
  );
}
