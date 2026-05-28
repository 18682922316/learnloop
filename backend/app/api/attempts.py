from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUserId, DbSession
from app.config import get_settings
from app.models.entities import Attempt, Exam, LearningUnit, Report
from app.schemas.units import (
    AttemptAnswerUpdate,
    AttemptPublic,
    AttemptStart,
    ReportResponse,
    SubmitAttemptRequest,
)
from app.services import report_service
from app.utils.ids import new_id

router = APIRouter(prefix="/api", tags=["attempts"])
settings = get_settings()


@router.post("/exams/{exam_id}/attempts", response_model=AttemptStart)
async def start_attempt(exam_id: str, db: DbSession, user_id: CurrentUserId):
    exam = await db.get(Exam, exam_id)
    if not exam:
        raise HTTPException(404, "试卷不存在")

    existing = await db.execute(
        select(Attempt).where(
            Attempt.exam_id == exam_id,
            Attempt.user_id == user_id,
            Attempt.submitted_at.is_(None),
        )
    )
    att = existing.scalar_one_or_none()
    if att:
        return AttemptStart(
            attempt_id=att.attempt_id,
            exam_id=exam.exam_id,
            started_at=att.started_at,
            time_limit_sec=exam.time_limit_sec,
            submit_on_timeout=settings.submit_on_timeout,
        )

    att = Attempt(
        attempt_id=new_id("att"),
        exam_id=exam_id,
        user_id=user_id,
        answers={},
    )
    db.add(att)
    unit = await db.get(LearningUnit, exam.unit_id)
    if unit:
        from app.models.entities import UnitStatus

        unit.status = UnitStatus.in_progress
    await db.commit()
    return AttemptStart(
        attempt_id=att.attempt_id,
        exam_id=exam.exam_id,
        started_at=att.started_at,
        time_limit_sec=exam.time_limit_sec,
        submit_on_timeout=settings.submit_on_timeout,
    )


@router.get("/attempts/{attempt_id}", response_model=AttemptPublic)
async def get_attempt(attempt_id: str, db: DbSession, user_id: CurrentUserId):
    att = await _get_attempt(db, attempt_id, user_id)
    exam = await db.get(Exam, att.exam_id)
    remaining = None
    if exam and not att.submitted_at:
        elapsed = (datetime.now(timezone.utc) - att.started_at.replace(tzinfo=timezone.utc)).total_seconds()
        remaining = max(0, int(exam.time_limit_sec - elapsed))
    return AttemptPublic(
        attempt_id=att.attempt_id,
        exam_id=att.exam_id,
        started_at=att.started_at,
        submitted_at=att.submitted_at,
        answers=att.answers or {},
        time_limit_sec=exam.time_limit_sec if exam else 3600,
        remaining_sec=remaining,
        is_submitted=att.submitted_at is not None,
    )


@router.patch("/attempts/{attempt_id}/answers")
async def save_answers(
    attempt_id: str,
    body: AttemptAnswerUpdate,
    db: DbSession,
    user_id: CurrentUserId,
):
    att = await _get_attempt(db, attempt_id, user_id)
    if att.submitted_at:
        raise HTTPException(400, "已交卷，无法修改")
    exam = await db.get(Exam, att.exam_id)
    if exam:
        elapsed = (datetime.now(timezone.utc) - att.started_at.replace(tzinfo=timezone.utc)).total_seconds()
        if elapsed > exam.time_limit_sec:
            raise HTTPException(400, "考试时间已结束")
    att.answers = body.answers
    await db.commit()
    return {"saved": True}


@router.post("/attempts/{attempt_id}/submit", response_model=ReportResponse)
async def submit_attempt(
    attempt_id: str,
    body: SubmitAttemptRequest,
    db: DbSession,
    user_id: CurrentUserId,
):
    att = await _get_attempt(db, attempt_id, user_id)
    if att.submitted_at:
        existing = await db.execute(select(Report).where(Report.attempt_id == attempt_id))
        rpt = existing.scalar_one_or_none()
        if rpt:
            return _report_response(rpt, att)
        raise HTTPException(400, "已交卷")

    exam = await db.get(Exam, att.exam_id)
    if body.answers:
        att.answers = body.answers

    now = datetime.now(timezone.utc)
    started = att.started_at
    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)
    att.duration_sec = int((now - started).total_seconds())
    att.submitted_at = now

    report = await report_service.build_report(db, att)
    await db.commit()
    await db.refresh(report)
    return _report_response(report, att)


@router.get("/attempts/{attempt_id}/report", response_model=ReportResponse)
async def get_report(attempt_id: str, db: DbSession, user_id: CurrentUserId):
    att = await _get_attempt(db, attempt_id, user_id)
    result = await db.execute(select(Report).where(Report.attempt_id == attempt_id))
    rpt = result.scalar_one_or_none()
    if not rpt:
        raise HTTPException(404, "报告尚未生成")
    return _report_response(rpt, att)


async def _get_attempt(db, attempt_id: str, user_id: str) -> Attempt:
    att = await db.get(Attempt, attempt_id)
    if not att or att.user_id != user_id:
        raise HTTPException(404, "场次不存在")
    return att


def _report_response(report: Report, att: Attempt) -> ReportResponse:
    s = report.summary_json
    from app.config import get_settings

    cfg = get_settings()
    unit_id = s.get("unit_id", "")
    remedial_remaining = cfg.max_remedial_rounds
    passed = s.get("score", {}).get("passed", False)
    can_remedial = not passed
    return ReportResponse(
        report_id=report.report_id,
        attempt_id=report.attempt_id,
        unit_id=unit_id,
        exam_round=s.get("exam_round", 1),
        exam_mode=s.get("exam_mode", "mode_1"),
        score=s.get("score", {}),
        duration_sec=s.get("duration_sec", att.duration_sec or 0),
        dimension_stats=s.get("dimension_stats", {}),
        knowledge_point_mastery=s.get("knowledge_point_mastery", []),
        questions=s.get("questions", []),
        passed=passed,
        can_remedial=can_remedial,
        remedial_rounds_remaining=remedial_remaining,
    )
