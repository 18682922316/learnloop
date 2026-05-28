"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, Exam, Question } from "@/lib/api";

export default function ExamPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [exam, setExam] = useState<Exam | null>(null);
  const [attemptId, setAttemptId] = useState("");
  const [answers, setAnswers] = useState<Record<string, string | string[]>>({});
  const [idx, setIdx] = useState(0);
  const [remaining, setRemaining] = useState(0);
  const [submitOnTimeout, setSubmitOnTimeout] = useState("auto");
  const submittedRef = useRef(false);

  const doSubmit = useCallback(async () => {
    if (submittedRef.current || !attemptId) return;
    submittedRef.current = true;
    try {
      const report = await api.submitAttempt(attemptId, answers);
      router.push(`/attempts/${report.attempt_id}/report`);
    } catch (e) {
      alert(String(e));
      submittedRef.current = false;
    }
  }, [attemptId, answers, router]);

  useEffect(() => {
    api
      .getLatestExam(id)
      .then(async (ex) => {
        setExam(ex);
        const att = await api.startAttempt(ex.exam_id);
        setAttemptId(att.attempt_id);
        setRemaining(att.time_limit_sec);
        setSubmitOnTimeout(att.submit_on_timeout);
      })
      .catch((e) => alert(String(e)));
  }, [id]);

  useEffect(() => {
    if (!attemptId || remaining <= 0) return;
    const t = setInterval(() => {
      setRemaining((r) => {
        const next = r - 1;
        if (next <= 0) {
          if (submitOnTimeout === "auto") {
            doSubmit();
          }
          return 0;
        }
        if (next === 300) alert("剩余 5 分钟");
        return next;
      });
    }, 1000);
    return () => clearInterval(t);
  }, [attemptId, submitOnTimeout, doSubmit, remaining]);

  useEffect(() => {
    if (!attemptId) return;
    const save = setInterval(() => {
      api.saveAnswers(attemptId, answers).catch(() => {});
    }, 10000);
    return () => clearInterval(save);
  }, [attemptId, answers]);

  function toggleOption(q: Question, key: string) {
    setAnswers((prev) => {
      if (q.type === "multiple_choice") {
        const cur = (prev[q.question_id] as string[]) || [];
        const set = new Set(cur);
        if (set.has(key)) set.delete(key);
        else set.add(key);
        return { ...prev, [q.question_id]: Array.from(set).sort() };
      }
      return { ...prev, [q.question_id]: key };
    });
  }

  function isSelected(q: Question, key: string) {
    const a = answers[q.question_id];
    if (q.type === "multiple_choice") return Array.isArray(a) && a.includes(key);
    return a === key;
  }

  if (!exam) return <p>加载试卷…</p>;
  const q = exam.questions[idx];

  const mins = Math.floor(remaining / 60);
  const secs = remaining % 60;

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <Link href={`/units/${id}`}>← 退出</Link>
        <span className="timer">
          {mins}:{secs.toString().padStart(2, "0")}
        </span>
      </div>
      <p>
        第 {idx + 1} / {exam.questions.length} 题
      </p>
      <div className="card">
        <p>
          <strong>[{q.type === "multiple_choice" ? "多选" : "单选"}]</strong> {q.stem}
        </p>
        {q.options.map((o) => (
          <button
            key={o.key}
            type="button"
            className={`option-btn ${isSelected(q, o.key) ? "selected" : ""}`}
            onClick={() => toggleOption(q, o.key)}
          >
            {o.key}. {o.text}
          </button>
        ))}
      </div>
      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
        <button type="button" className="btn secondary" disabled={idx === 0} onClick={() => setIdx((i) => i - 1)}>
          上一题
        </button>
        <button
          type="button"
          className="btn secondary"
          disabled={idx >= exam.questions.length - 1}
          onClick={() => setIdx((i) => i + 1)}
        >
          下一题
        </button>
        <button
          type="button"
          className="btn"
          onClick={() => {
            if (confirm("确认交卷？")) doSubmit();
          }}
        >
          交卷
        </button>
      </div>
      <div style={{ marginTop: "1rem", display: "flex", flexWrap: "wrap", gap: "4px" }}>
        {exam.questions.map((_, i) => (
          <button
            key={i}
            type="button"
            className="btn secondary"
            style={{ minWidth: 36, minHeight: 36, padding: 4 }}
            onClick={() => setIdx(i)}
          >
            {i + 1}
          </button>
        ))}
      </div>
    </div>
  );
}
