"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";

export default function NewUnitPage() {
  const router = useRouter();
  const [topic, setTopic] = useState("");
  const [description, setDescription] = useState("");
  const [examMode, setExamMode] = useState<"mode_1" | "mode_2">("mode_1");
  const [examPoints, setExamPoints] = useState("");
  const [refs, setRefs] = useState("");
  const [loading, setLoading] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const points = examPoints
        .split("\n")
        .map((s) => s.trim())
        .filter(Boolean);
      const unit = await api.createUnit({
        topic,
        description: description || undefined,
        exam_mode: examMode,
        exam_points: points.length ? points : undefined,
        reference_materials: refs || undefined,
      });
      router.push(`/units/${unit.unit_id}`);
    } catch (err) {
      alert(String(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <h1>创建学习单元</h1>
      <form onSubmit={submit} className="card">
        <label>主题名称（必填）</label>
        <input value={topic} onChange={(e) => setTopic(e.target.value)} required />

        <label>补充描述（场景 1）</label>
        <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={3} />

        <label>考试模式</label>
        <select
          value={examMode}
          onChange={(e) => setExamMode(e.target.value as "mode_1" | "mode_2")}
        >
          <option value="mode_1">模式 1：20～30 题 / 1 小时</option>
          <option value="mode_2">模式 2：30～50 题 / 2 小时</option>
        </select>

        <label>考点列表（场景 2，每行一条）</label>
        <textarea value={examPoints} onChange={(e) => setExamPoints(e.target.value)} rows={4} />

        <label>参考资料（场景 2）</label>
        <textarea value={refs} onChange={(e) => setRefs(e.target.value)} rows={5} />

        <button type="submit" className="btn" disabled={loading}>
          {loading ? "创建中…" : "创建并生成手册"}
        </button>
      </form>
    </div>
  );
}
