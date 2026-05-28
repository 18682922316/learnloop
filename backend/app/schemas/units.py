from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class CreateUnitRequest(BaseModel):
    topic: str = Field(..., min_length=2, max_length=512)
    description: str | None = None
    exam_mode: Literal["mode_1", "mode_2"] = "mode_1"
    difficulty: Literal["beginner", "intermediate", "expert"] | None = None
    prerequisites: str | None = None
    expected_minutes: int | None = None
    exam_points: list[str] | None = None
    reference_materials: str | None = None
    locale: str = "zh-CN"


class KnowledgePointOut(BaseModel):
    kp_id: str
    name: str
    dimension: str
    summary: str
    is_core: bool
    mastery_status: str


class StudyManualOut(BaseModel):
    manual_id: str
    content_md: str
    char_count: int
    estimated_minutes: int | None
    generated_at: datetime


class LearningUnitResponse(BaseModel):
    unit_id: str
    topic: str
    topic_slug: str
    input_scenario: str
    exam_mode: str
    status: str
    current_exam_round: int
    remedial_rounds_used: int
    difficulty: str | None
    description: str | None
    created_at: datetime
    manual: StudyManualOut | None = None
    knowledge_points: list[KnowledgePointOut] = []
    active_job_id: str | None = None


class LearningUnitListItem(BaseModel):
    unit_id: str
    topic: str
    status: str
    current_exam_round: int
    exam_mode: str
    created_at: datetime
    mastery_summary: dict[str, int] = {}


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    progress_message: str
    error_message: str | None = None
    result_ref: str | None = None


class QuestionPublic(BaseModel):
    question_id: str
    type: str
    stem: str
    options: list[dict[str, str]]
    kp_ids: list[str]
    dimension: str
    display_order: int


class ExamPublic(BaseModel):
    exam_id: str
    unit_id: str
    exam_round: int
    is_remedial: bool
    exam_mode: str
    time_limit_sec: int
    question_count: int
    questions: list[QuestionPublic]


class AttemptStart(BaseModel):
    attempt_id: str
    exam_id: str
    started_at: datetime
    time_limit_sec: int
    submit_on_timeout: str


class AttemptPublic(BaseModel):
    attempt_id: str
    exam_id: str
    started_at: datetime
    submitted_at: datetime | None
    answers: dict[str, Any]
    time_limit_sec: int
    remaining_sec: int | None = None
    is_submitted: bool


class AttemptAnswerUpdate(BaseModel):
    answers: dict[str, Any]


class SubmitAttemptRequest(BaseModel):
    answers: dict[str, Any] | None = None
    force: bool = False


class ReportResponse(BaseModel):
    report_id: str
    attempt_id: str
    unit_id: str
    exam_round: int
    exam_mode: str
    score: dict[str, Any]
    duration_sec: int
    dimension_stats: dict[str, Any]
    knowledge_point_mastery: list[dict[str, Any]]
    questions: list[dict[str, Any]]
    passed: bool
    can_remedial: bool
    remedial_rounds_remaining: int


class ProfileUserResponse(BaseModel):
    user_id: str
    period: str
    aggregates: dict[str, Any]


class ProfileTopicResponse(BaseModel):
    topic_slug: str
    topic: str | None
    period: str
    aggregates: dict[str, Any]
