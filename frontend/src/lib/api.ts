export const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function apiFetch<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export function getAqiColor(aqi: number): string {
  if (aqi <= 50) return "#00E400";
  if (aqi <= 100) return "#91FF47";
  if (aqi <= 200) return "#FFFF00";
  if (aqi <= 300) return "#FF7E00";
  if (aqi <= 400) return "#FF0000";
  return "#7E0023";
}

export function getAqiCategory(aqi: number): string {
  if (aqi <= 50) return "Good";
  if (aqi <= 100) return "Satisfactory";
  if (aqi <= 200) return "Moderate";
  if (aqi <= 300) return "Poor";
  if (aqi <= 400) return "Very Poor";
  return "Severe";
}

export function getSeverityColor(severity: number): string {
  if (severity >= 1.5) return "#FF0000";
  if (severity >= 1.2) return "#FF7E00";
  if (severity >= 1.0) return "#FFFF00";
  return "#91FF47";
}
