"use client";

import { useEffect, useState } from "react";
import { ProfileTrend } from "@/components/ReportCharts";
import { api, Profile } from "@/lib/api";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

export default function ProfilePage() {
  const [period, setPeriod] = useState("all");
  const [userProf, setUserProf] = useState<Profile | null>(null);

  useEffect(() => {
    api.userProfile(period).then(setUserProf);
  }, [period]);

  const agg = (userProf?.aggregates || {}) as Record<string, unknown>;
  const trend = (agg.score_trend as { date: string; score_ratio: number }[]) || [];
  const dimData = [
    { name: "概念", value: 0 },
    { name: "原理", value: 0 },
    { name: "应用", value: 0 },
  ];

  return (
    <div>
      <h1>用户画像</h1>
      <select value={period} onChange={(e) => setPeriod(e.target.value)}>
        <option value="7d">近 7 天</option>
        <option value="30d">近 30 天</option>
        <option value="all">全部</option>
      </select>

      <div className="card" style={{ marginTop: "1rem" }}>
        <p>学习单元数：{String(agg.unit_count ?? 0)}</p>
        <p>测验次数：{String(agg.attempt_count ?? 0)}</p>
        <p>平均得分率：{((Number(agg.avg_score_ratio) || 0) * 100).toFixed(1)}%</p>
        <p>已完成单元：{String(agg.completed_units ?? 0)}</p>
      </div>

      <ProfileTrend trend={trend} />

      <div className="card" style={{ height: 240, marginTop: "1rem" }}>
        <h3>薄弱维度分布（占位）</h3>
        <ResponsiveContainer width="100%" height="80%">
          <BarChart data={dimData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2d3a4f" />
            <XAxis dataKey="name" tick={{ fill: "#e8eef7" }} />
            <YAxis tick={{ fill: "#e8eef7" }} />
            <Tooltip />
            <Bar dataKey="value" fill="#f07178" />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <p className="disclaimer">单用户模式下展示默认用户聚合数据。</p>
    </div>
  );
}
