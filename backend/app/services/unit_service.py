"""Learning unit lifecycle: manual, KP extraction, jobs."""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.entities import (
    Dimension,
    InputScenario,
    Job,
    JobStatus,
    KnowledgePoint,
    LearningUnit,
    MasteryStatus,
    StudyManual,
    UnitStatus,
)
from app.services import exam_service, llm
from app.utils.ids import new_id

logger = logging.getLogger(__name__)
settings = get_settings()


async def ensure_default_user(db: AsyncSession, user_id: str) -> None:
    from app.models.entities import User

    result = await db.execute(select(User).where(User.user_id == user_id))
    if not result.scalar_one_or_none():
        db.add(User(user_id=user_id, display_name="默认用户"))
        await db.commit()


async def run_manual_generation(_db: AsyncSession, unit_id: str, job_id: str) -> None:
    from app.database import async_session

    async with async_session() as db:
        await _run_manual_generation(db, unit_id, job_id)


async def _run_manual_generation(db: AsyncSession, unit_id: str, job_id: str) -> None:
    job = await db.get(Job, job_id)
    unit = await db.get(LearningUnit, unit_id)
    if not job or not unit:
        return

    try:
        job.status = JobStatus.running
        job.progress_message = "正在生成自学手册…"
        await db.commit()

        scene2 = unit.input_scenario == InputScenario.scene2
        content = llm.build_manual_markdown(
            unit.topic,
            unit.difficulty,
            unit.exam_points,
            unit.reference_materials,
            scene2,
        )

        for attempt in range(settings.llm_max_retries):
            try:
                if settings.llm_provider != "mock" and settings.llm_api_key:
                    enhanced = await llm.chat_text(
                        "你是技术教材作者，用中文 Markdown 输出三章结构手册。",
                        f"主题: {unit.topic}\n描述: {unit.description or ''}\n"
                        f"考点: {unit.exam_points or []}\n资料: {(unit.reference_materials or '')[:1500]}",
                    )
                    if len(enhanced) > 500:
                        content = enhanced
                break
            except Exception as e:
                logger.warning("LLM manual attempt %s failed: %s", attempt + 1, e)
                if attempt == settings.llm_max_retries - 1:
                    raise

        manual = StudyManual(
            manual_id=new_id("manual"),
            unit_id=unit.unit_id,
            content_md=content,
            char_count=len(content),
            estimated_minutes=max(10, len(content) // 400),
        )
        db.add(manual)

        job.progress_message = "正在抽取知识点…"
        await db.commit()

        kp_data = await llm.chat_json(
            "抽取 8-30 个可考察知识点，JSON 含 knowledge_points 数组。",
            f"主题: {unit.topic}\n手册摘要:\n{content[:3000]}\n"
            f"用户考点: {unit.exam_points or []}",
            schema_hint="knowledge_points",
        )
        kps_raw = kp_data.get("knowledge_points", [])
        if len(kps_raw) < 8:
            kps_raw = (await llm.chat_json("", "", schema_hint="knowledge_points")).get(
                "knowledge_points", []
            )

        await db.execute(
            KnowledgePoint.__table__.delete().where(KnowledgePoint.unit_id == unit.unit_id)
        )
        for i, kp in enumerate(kps_raw[:30]):
            base_kid = kp.get("kp_id") or f"kp_{i+1:03d}"
            kid = f"{unit.unit_id}_{base_kid}"
            is_core = kp.get("is_core", True)
            if scene2 and unit.exam_points:
                is_core = i < len(unit.exam_points) or is_core
            db.add(
                KnowledgePoint(
                    kp_id=kid,
                    unit_id=unit.unit_id,
                    name=kp["name"],
                    dimension=Dimension(kp["dimension"]),
                    summary=kp.get("summary", "")[:200],
                    is_core=is_core,
                    mastery_status=MasteryStatus.unknown,
                )
            )

        unit.status = UnitStatus.manual_ready
        job.status = JobStatus.completed
        job.progress_message = "手册与知识点已就绪"
        job.result_ref = manual.manual_id
        await db.commit()
    except Exception as e:
        logger.exception("Manual generation failed")
        await db.rollback()
        job = await db.get(Job, job_id)
        if job:
            job.status = JobStatus.failed
            job.error_message = str(e)[:500]
            job.retry_count += 1
            await db.commit()


async def run_exam_generation(_db: AsyncSession, unit_id: str, job_id: str, remedial: bool) -> None:
    from app.database import async_session

    async with async_session() as db:
        await _run_exam_generation(db, unit_id, job_id, remedial)


async def _run_exam_generation(db: AsyncSession, unit_id: str, job_id: str, remedial: bool) -> None:
    job = await db.get(Job, job_id)
    unit = await db.get(LearningUnit, unit_id)
    if not job or not unit:
        return

    try:
        job.status = JobStatus.running
        job.progress_message = "正在组卷（题库优先）…"
        await db.commit()

        result = await db.execute(
            select(KnowledgePoint).where(KnowledgePoint.unit_id == unit_id)
        )
        kps = list(result.scalars().all())
        exam_round = unit.current_exam_round + 1 if not remedial else unit.current_exam_round
        if remedial:
            unit.remedial_rounds_used += 1
            exam_round = unit.current_exam_round
        else:
            unit.current_exam_round = exam_round

        exam = await exam_service.generate_exam(db, unit, kps, exam_round, remedial)
        unit.status = UnitStatus.exam_ready
        job.status = JobStatus.completed
        job.progress_message = "试卷已生成"
        job.result_ref = exam.exam_id
        await db.commit()
    except Exception as e:
        logger.exception("Exam generation failed")
        await db.rollback()
        job = await db.get(Job, job_id)
        if job:
            job.status = JobStatus.failed
            job.error_message = str(e)[:500]
            await db.commit()
