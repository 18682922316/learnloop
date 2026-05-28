const API_BASE = process.env.NEXT_PUBLIC_API_URL || "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || res.statusText);
  }
  return res.json();
}

export const api = {
  health: () => request<{ version: string }>("/health"),
  listUnits: () => request<UnitListItem[]>("/api/units"),
  createUnit: (body: CreateUnitBody) =>
    request<UnitDetail>("/api/units", { method: "POST", body: JSON.stringify(body) }),
  getUnit: (id: string) => request<UnitDetail>(`/api/units/${id}`),
  getManual: (id: string) =>
    request<{ manual: Manual; html: string; disclaimer: string }>(`/api/units/${id}/manual`),
  createExam: (id: string, remedial = false) =>
    request<{ job_id: string }>(`/api/units/${id}/exams?remedial=${remedial}`, { method: "POST" }),
  getLatestExam: (id: string) => request<Exam>(`/api/units/${id}/exams/latest`),
  getJob: (jobId: string) => request<JobStatus>(`/api/units/jobs/${jobId}`),
  startAttempt: (examId: string) =>
    request<AttemptStart>(`/api/exams/${examId}/attempts`, { method: "POST" }),
  saveAnswers: (attemptId: string, answers: Record<string, unknown>) =>
    request(`/api/attempts/${attemptId}/answers`, {
      method: "PATCH",
      body: JSON.stringify({ answers }),
    }),
  submitAttempt: (attemptId: string, answers: Record<string, unknown>) =>
    request<Report>(`/api/attempts/${attemptId}/submit`, {
      method: "POST",
      body: JSON.stringify({ answers }),
    }),
  getReport: (attemptId: string) => request<Report>(`/api/attempts/${attemptId}/report`),
  userProfile: (period = "all") => request<Profile>(`/api/profile/user?period=${period}`),
  topicProfile: (slug: string, period = "all") =>
    request<Profile>(`/api/profile/topic/${slug}?period=${period}`),
  abandonUnit: (id: string) =>
    request(`/api/units/${id}/abandon`, { method: "POST" }),
};

export type CreateUnitBody = {
  topic: string;
  description?: string;
  exam_mode: "mode_1" | "mode_2";
  difficulty?: string;
  exam_points?: string[];
  reference_materials?: string;
};

export type UnitListItem = {
  unit_id: string;
  topic: string;
  status: string;
  current_exam_round: number;
  exam_mode: string;
  created_at: string;
  mastery_summary: Record<string, number>;
};

export type UnitDetail = UnitListItem & {
  input_scenario: string;
  remedial_rounds_used: number;
  knowledge_points: KnowledgePoint[];
  manual?: Manual;
  active_job_id?: string;
};

export type KnowledgePoint = {
  kp_id: string;
  name: string;
  dimension: string;
  summary: string;
  is_core: boolean;
  mastery_status: string;
};

export type Manual = {
  manual_id: string;
  content_md: string;
  estimated_minutes?: number;
};

export type Exam = {
  exam_id: string;
  unit_id: string;
  time_limit_sec: number;
  questions: Question[];
};

export type Question = {
  question_id: string;
  type: string;
  stem: string;
  options: { key: string; text: string }[];
};

export type AttemptStart = {
  attempt_id: string;
  time_limit_sec: number;
  submit_on_timeout: string;
};

export type JobStatus = {
  job_id: string;
  status: string;
  progress_message: string;
  error_message?: string;
  result_ref?: string;
};

export type Report = {
  report_id: string;
  attempt_id: string;
  unit_id: string;
  exam_round: number;
  score: { correct: number; total: number; ratio: number; passed: boolean };
  duration_sec: number;
  dimension_stats: Record<string, { correct: number; total: number }>;
  knowledge_point_mastery: { kp_id: string; name: string; status: string }[];
  questions: ReportQuestion[];
  passed: boolean;
  can_remedial: boolean;
};

export type ReportQuestion = {
  question_id: string;
  stem: string;
  is_correct: boolean;
  user_answer: unknown;
  correct_answer: unknown;
  knowledge_points: { kp_id: string; name: string }[];
  error_analysis?: string;
  explanation?: string;
};

export type Profile = {
  user_id?: string;
  topic_slug?: string;
  period: string;
  aggregates: Record<string, unknown>;
};
