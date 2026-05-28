import enum
from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UnitStatus(str, enum.Enum):
    draft = "draft"
    manual_ready = "manual_ready"
    exam_ready = "exam_ready"
    in_progress = "in_progress"
    completed = "completed"
    abandoned = "abandoned"


class InputScenario(str, enum.Enum):
    scene1 = "scene1"
    scene2 = "scene2"


class ExamMode(str, enum.Enum):
    mode_1 = "mode_1"
    mode_2 = "mode_2"


class MasteryStatus(str, enum.Enum):
    unknown = "unknown"
    weak = "weak"
    mastered = "mastered"


class Dimension(str, enum.Enum):
    concept = "concept"
    principle = "principle"
    application = "application"


class QuestionType(str, enum.Enum):
    single_choice = "single_choice"
    multiple_choice = "multiple_choice"


class JobStatus(str, enum.Enum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(128))
    password_hash: Mapped[str | None] = mapped_column(String(256), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LearningUnit(Base):
    __tablename__ = "learning_units"

    unit_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.user_id"))
    topic: Mapped[str] = mapped_column(String(512))
    topic_slug: Mapped[str] = mapped_column(String(256), index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    input_scenario: Mapped[InputScenario] = mapped_column(Enum(InputScenario))
    exam_mode: Mapped[ExamMode] = mapped_column(Enum(ExamMode))
    difficulty: Mapped[str | None] = mapped_column(String(32), nullable=True)
    prerequisites: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    exam_points: Mapped[list | None] = mapped_column(JSON, nullable=True)
    reference_materials: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[UnitStatus] = mapped_column(Enum(UnitStatus), default=UnitStatus.draft)
    current_exam_round: Mapped[int] = mapped_column(Integer, default=0)
    remedial_rounds_used: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    manual: Mapped["StudyManual | None"] = relationship(back_populates="unit", uselist=False)
    knowledge_points: Mapped[list["KnowledgePoint"]] = relationship(back_populates="unit")
    exams: Mapped[list["Exam"]] = relationship(back_populates="unit")


class StudyManual(Base):
    __tablename__ = "study_manuals"

    manual_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    unit_id: Mapped[str] = mapped_column(String(64), ForeignKey("learning_units.unit_id"), unique=True)
    content_md: Mapped[str] = mapped_column(Text)
    char_count: Mapped[int] = mapped_column(Integer, default=0)
    estimated_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    unit: Mapped["LearningUnit"] = relationship(back_populates="manual")


class KnowledgePoint(Base):
    __tablename__ = "knowledge_points"

    kp_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    unit_id: Mapped[str] = mapped_column(String(64), ForeignKey("learning_units.unit_id"), index=True)
    name: Mapped[str] = mapped_column(String(256))
    dimension: Mapped[Dimension] = mapped_column(Enum(Dimension))
    summary: Mapped[str] = mapped_column(String(512))
    is_core: Mapped[bool] = mapped_column(Boolean, default=True)
    mastery_status: Mapped[MasteryStatus] = mapped_column(
        Enum(MasteryStatus), default=MasteryStatus.unknown
    )

    unit: Mapped["LearningUnit"] = relationship(back_populates="knowledge_points")


class Exam(Base):
    __tablename__ = "exams"

    exam_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    unit_id: Mapped[str] = mapped_column(String(64), ForeignKey("learning_units.unit_id"), index=True)
    exam_round: Mapped[int] = mapped_column(Integer)
    is_remedial: Mapped[bool] = mapped_column(Boolean, default=False)
    exam_mode: Mapped[ExamMode] = mapped_column(Enum(ExamMode))
    question_count: Mapped[int] = mapped_column(Integer)
    time_limit_sec: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    unit: Mapped["LearningUnit"] = relationship(back_populates="exams")
    questions: Mapped[list["Question"]] = relationship(back_populates="exam")
    attempts: Mapped[list["Attempt"]] = relationship(back_populates="exam")


class Question(Base):
    __tablename__ = "questions"

    question_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    exam_id: Mapped[str] = mapped_column(String(64), ForeignKey("exams.exam_id"), index=True)
    bank_question_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    type: Mapped[QuestionType] = mapped_column(Enum(QuestionType))
    stem: Mapped[str] = mapped_column(Text)
    options: Mapped[list] = mapped_column(JSON)
    correct_answer: Mapped[Any] = mapped_column(JSON)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    kp_ids: Mapped[list] = mapped_column(JSON)
    dimension: Mapped[Dimension] = mapped_column(Enum(Dimension))
    display_order: Mapped[int] = mapped_column(Integer, default=0)

    exam: Mapped["Exam"] = relationship(back_populates="questions")


class Attempt(Base):
    __tablename__ = "attempts"

    attempt_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    exam_id: Mapped[str] = mapped_column(String(64), ForeignKey("exams.exam_id"), index=True)
    user_id: Mapped[str] = mapped_column(String(64), ForeignKey("users.user_id"))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    score_correct: Mapped[int | None] = mapped_column(Integer, nullable=True)
    score_total: Mapped[int | None] = mapped_column(Integer, nullable=True)
    score_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    duration_sec: Mapped[int | None] = mapped_column(Integer, nullable=True)

    exam: Mapped["Exam"] = relationship(back_populates="attempts")
    report: Mapped["Report | None"] = relationship(back_populates="attempt", uselist=False)


class Report(Base):
    __tablename__ = "reports"

    report_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    attempt_id: Mapped[str] = mapped_column(String(64), ForeignKey("attempts.attempt_id"), unique=True)
    summary_json: Mapped[dict] = mapped_column(JSON)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    attempt: Mapped["Attempt"] = relationship(back_populates="report")


class QuestionBankItem(Base):
    __tablename__ = "question_bank"

    bank_question_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    topic_slug: Mapped[str] = mapped_column(String(256), index=True)
    kp_ids: Mapped[list] = mapped_column(JSON)
    dimension: Mapped[Dimension] = mapped_column(Enum(Dimension))
    type: Mapped[QuestionType] = mapped_column(Enum(QuestionType))
    exam_mode: Mapped[ExamMode | None] = mapped_column(Enum(ExamMode), nullable=True)
    stem: Mapped[str] = mapped_column(Text)
    options: Mapped[list] = mapped_column(JSON)
    correct_answer: Mapped[Any] = mapped_column(JSON)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_unit_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    usage_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Job(Base):
    __tablename__ = "jobs"

    job_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    unit_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    job_type: Mapped[str] = mapped_column(String(64))
    status: Mapped[JobStatus] = mapped_column(Enum(JobStatus), default=JobStatus.queued)
    progress_message: Mapped[str] = mapped_column(String(512), default="排队中")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
