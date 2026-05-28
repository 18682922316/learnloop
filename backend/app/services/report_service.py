"""Report generation with error analysis."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.models.entities import (
    Attempt,
    Exam,
    KnowledgePoint,
    MasteryStatus,
    Question,
    Report,
    UnitStatus,
)
from app.services import llm, scoring
from app.utils.ids import new_id

settings = get_settings()


async def build_report(db: AsyncSession, attempt: Attempt) -> Report:
    result = await db.execute(
        select(Exam)
        .where(Exam.exam_id == attempt.exam_id)
        .options(selectinload(Exam.questions))
    )
    exam = result.scalar_one()
    questions = sorted(exam.questions, key=lambda q: q.display_order)

    correct, total, details = scoring.grade_attempt(questions, attempt.answers)
    ratio = correct / total if total else 0.0

    kp_result = await db.execute(
        select(KnowledgePoint).where(KnowledgePoint.unit_id == exam.unit_id)
    )
    kps = list(kp_result.scalars().all())
    scoring.update_mastery_from_round(kps, questions, details)
    passed = scoring.check_pass(ratio, kps, questions, details)

    attempt.score_correct = correct
    attempt.score_total = total
    attempt.score_ratio = ratio
    attempt.passed = passed

    kp_map = {kp.kp_id: kp for kp in kps}
    q_out = []
    for d in details:
        q = next(x for x in questions if x.question_id == d["question_id"])
        kp_info = [{"kp_id": kid, "name": kp_map[kid].name} for kid in q.kp_ids if kid in kp_map]
        item = {
            "question_id": q.question_id,
            "stem": q.stem,
            "type": q.type.value,
            "user_answer": d["user_answer"],
            "is_correct": d["is_correct"],
            "correct_answer": q.correct_answer,
            "knowledge_points": kp_info,
            "explanation": q.explanation,
            "error_analysis": None,
        }
        if not d["is_correct"]:
            item["error_analysis"] = await llm.chat_text(
                "用中文写≤200字错因分析，辅导性质。",
                f"题干: {q.stem}\n用户答案: {d['user_answer']}\n正确答案: {q.correct_answer}",
            )
        q_out.append(item)

    from app.models.entities import LearningUnit

    unit = await db.get(LearningUnit, exam.unit_id)
    if unit:
        if passed and all(
            kp.mastery_status == MasteryStatus.mastered for kp in kps if kp.is_core
        ):
            unit.status = UnitStatus.completed
        elif attempt.submitted_at:
            unit.status = UnitStatus.in_progress

    summary = {
        "unit_id": exam.unit_id,
        "exam_round": exam.exam_round,
        "exam_mode": exam.exam_mode.value,
        "score": {
            "correct": correct,
            "total": total,
            "ratio": round(ratio, 4),
            "passed": passed,
        },
        "duration_sec": attempt.duration_sec or 0,
        "dimension_stats": scoring.dimension_stats(questions, details),
        "knowledge_point_mastery": [
            {
                "kp_id": kp.kp_id,
                "name": kp.name,
                "status": kp.mastery_status.value,
                "is_core": kp.is_core,
            }
            for kp in kps
        ],
        "questions": q_out,
    }

    report = Report(
        report_id=new_id("rpt"),
        attempt_id=attempt.attempt_id,
        summary_json=summary,
    )
    db.add(report)
    return report
