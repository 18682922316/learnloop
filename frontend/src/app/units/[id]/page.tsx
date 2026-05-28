"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { JobPoller } from "@/components/JobPoller";
import { api, UnitDetail } from "@/lib/api";

export default function UnitDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [unit, setUnit] = useState<UnitDetail | null>(null);
  const [jobId, setJobId] = useState<string | null>(null);

  const reload = useCallback(() => {
    api.getUnit(id).then(setUnit).catch(console.error);
  }, [id]);

  useEffect(() => {
    reload();
  }, [reload]);

  useEffect(() => {
    if (unit?.active_job_id) setJobId(unit.active_job_id);
  }, [unit?.active_job_id]);

  async function startExam(remedial: boolean) {
    const { job_id } = await api.createExam(id, remedial);
    setJobId(job_id);
  }

  if (!unit) return <p>加载中…</p>;

  return (
    <div>
      <h1>{unit.topic}</h1>
      <p style={{ color: "var(--muted)" }}>
        状态：{unit.status} · {unit.input_scenario} · {unit.exam_mode}
      </p>

      {jobId && (
        <JobPoller
          jobId={jobId}
          onComplete={() => {
            setJobId(null);
            reload();
          }}
        />
      )}

      <div className="card" style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap" }}>
        {unit.status !== "draft" && (
          <Link href={`/units/${id}/manual`} className="btn secondary">
            阅读手册
          </Link>
        )}
        {(unit.status === "manual_ready" || unit.status === "exam_ready" || unit.status === "in_progress") && (
          <button
            type="button"
            className="btn"
            onClick={() => startExam(false)}
            disabled={!!jobId}
          >
            生成首轮试卷
          </button>
        )}
        {unit.status === "exam_ready" && (
          <Link href={`/units/${id}/exam`} className="btn">
            开始考试
          </Link>
        )}
        {unit.status === "in_progress" && (
          <>
            <button type="button" className="btn secondary" onClick={() => startExam(true)}>
              生成补考卷
            </button>
            <Link href={`/units/${id}/exam`} className="btn">
              继续考试
            </Link>
          </>
        )}
      </div>

      <h2>知识点</h2>
      <ul>
        {unit.knowledge_points?.map((kp) => (
          <li key={kp.kp_id}>
            {kp.name}（{kp.dimension}）— {kp.mastery_status}
            {kp.is_core && " · 核心"}
          </li>
        ))}
      </ul>
    </div>
  );
}
