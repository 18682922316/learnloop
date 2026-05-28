"use client";

import { useEffect, useState } from "react";
import { api, JobStatus } from "@/lib/api";

export function JobPoller({
  jobId,
  onComplete,
}: {
  jobId: string;
  onComplete: () => void;
}) {
  const [job, setJob] = useState<JobStatus | null>(null);

  useEffect(() => {
    let cancelled = false;
    const tick = async () => {
      try {
        const j = await api.getJob(jobId);
        if (cancelled) return;
        setJob(j);
        if (j.status === "completed") {
          onComplete();
          return;
        }
        if (j.status === "failed") return;
        setTimeout(tick, 1500);
      } catch {
        setTimeout(tick, 2000);
      }
    };
    tick();
    return () => {
      cancelled = true;
    };
  }, [jobId, onComplete]);

  if (!job) return <p>加载任务状态…</p>;
  return (
    <div className="card">
      <p>
        <strong>{job.progress_message}</strong>（{job.status}）
      </p>
      {job.error_message && <p style={{ color: "var(--danger)" }}>{job.error_message}</p>}
    </div>
  );
}
