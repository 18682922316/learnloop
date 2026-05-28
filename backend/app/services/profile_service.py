"""User and topic profile aggregates for FR-7."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.entities import (
    Attempt,
    Exam,
    LearningUnit,
    MasteryStatus,
    QuestionBankItem,
)


def _period_start(period: str) -> datetime | None:
    now = datetime.now(timezone.utc)
    if period == "7d":
        return now - timedelta(days=7)
    if period == "30d":
        return now - timedelta(days=30)
    return None


async def user_profile(
    db: AsyncSession,
    user_id: str,
    period: str = "all",
) -> dict:
    since = _period_start(period)
    units_q = select(LearningUnit).where(LearningUnit.user_id == user_id)
    if since:
        units_q = units_q.where(LearningUnit.created_at >= since)
    units = list((await db.execute(units_q)).scalars().all())

    attempts_q = (
        select(Attempt)
        .join(Exam, Exam.exam_id == Attempt.exam_id)
        .join(LearningUnit, LearningUnit.unit_id == Exam.unit_id)
        .where(LearningUnit.user_id == user_id, Attempt.submitted_at.isnot(None))
    )
    if since:
        attempts_q = attempts_q.where(Attempt.submitted_at >= since)
    attempts = list((await db.execute(attempts_q)).scalars().all())

    ratios = [a.score_ratio for a in attempts if a.score_ratio is not None]
    avg_ratio = sum(ratios) / len(ratios) if ratios else 0.0

    dim_weak = {"concept": 0, "principle": 0, "application": 0}
    trend = []
    for a in sorted(attempts, key=lambda x: x.submitted_at or datetime.min.replace(tzinfo=timezone.utc)):
        if a.submitted_at and a.score_ratio is not None:
            trend.append(
                {
                    "date": a.submitted_at.date().isoformat(),
                    "score_ratio": round(a.score_ratio, 3),
                }
            )

    return {
        "unit_count": len(units),
        "attempt_count": len(attempts),
        "avg_score_ratio": round(avg_ratio, 3),
        "score_trend": trend[-20:],
        "weak_dimensions": dim_weak,
        "completed_units": sum(1 for u in units if u.status.value == "completed"),
    }


async def topic_profile(
    db: AsyncSession,
    topic_slug: str,
    period: str = "all",
) -> dict:
    since = _period_start(period)
    units_q = select(LearningUnit).where(LearningUnit.topic_slug == topic_slug)
    if since:
        units_q = units_q.where(LearningUnit.created_at >= since)
    units = list((await db.execute(units_q)).scalars().all())

    completed = sum(1 for u in units if u.status.value == "completed")
    remedial_avg = (
        sum(u.remedial_rounds_used for u in units) / len(units) if units else 0.0
    )

    bank_count = await db.scalar(
        select(func.count()).select_from(QuestionBankItem).where(
            QuestionBankItem.topic_slug == topic_slug
        )
    )

    return {
        "topic_slug": topic_slug,
        "unit_count": len(units),
        "completion_rate": round(completed / len(units), 3) if units else 0.0,
        "avg_remedial_rounds": round(remedial_avg, 2),
        "question_bank_size": bank_count or 0,
        "kp_mastery_distribution": {
            "mastered": 0,
            "weak": 0,
            "unknown": 0,
        },
    }
