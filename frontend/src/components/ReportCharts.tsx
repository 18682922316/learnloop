"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  PolarAngleAxis,
  PolarGrid,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Report } from "@/lib/api";

export function ReportCharts({ report }: { report: Report }) {
  const radarData = report.knowledge_point_mastery.map((kp) => ({
    subject: kp.name.slice(0, 12),
    score: kp.status === "mastered" ? 100 : kp.status === "weak" ? 40 : 10,
  }));

  const barData = Object.entries(report.dimension_stats).map(([dim, s]) => ({
    dimension: dim === "concept" ? "概念" : dim === "principle" ? "原理" : "应用",
    rate: s.total ? Math.round((s.correct / s.total) * 100) : 0,
  }));

  return (
    <div style={{ display: "grid", gap: "1rem", gridTemplateColumns: "repeat(auto-fit,minmax(280px,1fr))" }}>
      <div className="card" style={{ height: 280 }}>
        <h3 style={{ marginTop: 0 }}>知识点掌握（雷达）</h3>
        <ResponsiveContainer width="100%" height="90%">
          <RadarChart data={radarData}>
            <PolarGrid />
            <PolarAngleAxis dataKey="subject" tick={{ fill: "#8b9cb3", fontSize: 10 }} />
            <Radar dataKey="score" stroke="#3d8bfd" fill="#3d8bfd" fillOpacity={0.4} />
          </RadarChart>
        </ResponsiveContainer>
      </div>
      <div className="card" style={{ height: 280 }}>
        <h3 style={{ marginTop: 0 }}>分维度得分率</h3>
        <ResponsiveContainer width="100%" height="90%">
          <BarChart data={barData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2d3a4f" />
            <XAxis dataKey="dimension" tick={{ fill: "#e8eef7" }} />
            <YAxis domain={[0, 100]} tick={{ fill: "#e8eef7" }} />
            <Tooltip />
            <Bar dataKey="rate" fill="#3ecf8e" name="得分率%" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export function ProfileTrend({ trend }: { trend: { date: string; score_ratio: number }[] }) {
  if (!trend?.length) return null;
  return (
    <div className="card" style={{ height: 260 }}>
      <h3 style={{ marginTop: 0 }}>得分趋势</h3>
      <ResponsiveContainer width="100%" height="85%">
        <LineChart data={trend}>
          <CartesianGrid strokeDasharray="3 3" stroke="#2d3a4f" />
          <XAxis dataKey="date" tick={{ fill: "#8b9cb3", fontSize: 10 }} />
          <YAxis domain={[0, 1]} tick={{ fill: "#8b9cb3" }} />
          <Tooltip />
          <Line type="monotone" dataKey="score_ratio" stroke="#3d8bfd" name="得分率" />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
