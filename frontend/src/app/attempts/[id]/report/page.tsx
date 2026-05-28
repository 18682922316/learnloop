"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ReportCharts } from "@/components/ReportCharts";
import { api, Report } from "@/lib/api";

export default function ReportPage() {
  const { id } = useParams<{ id: string }>();
  const [report, setReport] = useState<Report | null>(null);

  useEffect(() => {
    api.getReport(id).then(setReport).catch(console.error);
  }, [id]);

  if (!report) return <p>加载报告…</p>;

  const pct = Math.round((report.score.ratio || 0) * 100);

  return (
    <div>
      <h1>测试报告</h1>
      <p className="disclaimer">错因分析为辅导性质，不替代教师判卷。内容由 AI 生成，仅供参考。</p>
      <div className="card">
        <p style={{ fontSize: "1.25rem" }}>
          得分 {report.score.correct}/{report.score.total}（{pct}%）
          {report.passed ? " · 通过 (≥90%)" : " · 未通过"}
        </p>
        <p>用时 {Math.floor(report.duration_sec / 60)} 分 {report.duration_sec % 60} 秒</p>
      </div>

      <ReportCharts report={report} />

      <h2>逐题详情</h2>
      {report.questions.map((q, i) => (
        <details key={q.question_id} className="card" open={!q.is_correct}>
          <summary>
            第 {i + 1} 题 {q.is_correct ? "✓" : "✗"}
          </summary>
          <p>{q.stem}</p>
          <p>你的答案：{JSON.stringify(q.user_answer)}</p>
          <p>正确答案：{JSON.stringify(q.correct_answer)}</p>
          <p>
            考察知识点：
            {q.knowledge_points.map((k) => `${k.name} (${k.kp_id})`).join("、")}
          </p>
          {!q.is_correct && q.error_analysis && (
            <p style={{ color: "var(--warn)" }}>错因分析：{q.error_analysis}</p>
          )}
        </details>
      ))}

      <div style={{ marginTop: "1.5rem", display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
        {report.can_remedial && (
          <Link href={`/units/${report.unit_id}`} className="btn">
            生成补考卷
          </Link>
        )}
        <Link href={`/units/${report.unit_id}/manual`} className="btn secondary">
          返回手册
        </Link>
        <Link href="/" className="btn secondary">
          学习单元列表
        </Link>
      </div>
    </div>
  );
}
