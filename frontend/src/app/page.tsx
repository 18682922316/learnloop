"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, UnitListItem } from "@/lib/api";

const statusLabel: Record<string, string> = {
  draft: "草稿",
  manual_ready: "手册就绪",
  exam_ready: "可考试",
  in_progress: "进行中",
  completed: "已完成",
  abandoned: "已结束",
};

export default function HomePage() {
  const [units, setUnits] = useState<UnitListItem[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .listUnits()
      .then(setUnits)
      .catch((e) => setError(String(e)));
  }, []);

  return (
    <div>
      <h1>学习单元</h1>
      <p style={{ color: "var(--muted)" }}>
        自学手册 → 限时自测 → 评分报告 → 薄弱点补考
      </p>
      {error && <p style={{ color: "var(--danger)" }}>{error}</p>}
      <Link href="/units/new" className="btn" style={{ marginBottom: "1rem" }}>
        新建学习单元
      </Link>
      {units.length === 0 && !error && <p>暂无学习单元，点击上方创建。</p>}
      {units.map((u) => (
        <div key={u.unit_id} className="card">
          <h2 style={{ margin: "0 0 0.5rem" }}>
            <Link href={`/units/${u.unit_id}`}>{u.topic}</Link>
          </h2>
          <p style={{ margin: 0, color: "var(--muted)" }}>
            {statusLabel[u.status] || u.status} · 模式 {u.exam_mode} · 第 {u.current_exam_round} 轮
          </p>
          <p style={{ fontSize: "0.9rem" }}>
            掌握度：已掌握 {u.mastery_summary.mastered || 0} · 薄弱{" "}
            {u.mastery_summary.weak || 0} · 未考 {u.mastery_summary.unknown || 0}
          </p>
        </div>
      ))}
    </div>
  );
}
