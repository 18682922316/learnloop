import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, HTTPException
from slugify import slugify
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUserId, DbSession
from app.config import get_settings
from app.models.entities import (
    Exam,
    ExamMode,
    InputScenario,
    Job,
    JobStatus,
    Job as JobModel,
    LearningUnit,
    UnitStatus,
)
from app.schemas.units import (
    CreateUnitRequest,
    JobStatusResponse,
    LearningUnitListItem,
    LearningUnitResponse,
    StudyManualOut,
    KnowledgePointOut,
)
from app.services import unit_service
from app.utils.ids import new_id

router = APIRouter(prefix="/api/units", tags=["units"])
settings = get_settings()


@router.post("", response_model=LearningUnitResponse)
async def create_unit(
    body: CreateUnitRequest,
    background_tasks: BackgroundTasks,
    db: DbSession,
    user_id: CurrentUserId,
):
    await unit_service.ensure_default_user(db, user_id)
    scene2 = bool(body.exam_points or body.reference_materials)
    unit = LearningUnit(
        unit_id=new_id("unit"),
        user_id=user_id,
        topic=body.topic,
        topic_slug=slugify(body.topic, max_length=200) or "topic",
        description=body.description,
        input_scenario=InputScenario.scene2 if scene2 else InputScenario.scene1,
        exam_mode=ExamMode(body.exam_mode),
        difficulty=body.difficulty,
        prerequisites=body.prerequisites,
        expected_minutes=body.expected_minutes,
        exam_points=body.exam_points,
        reference_materials=body.reference_materials,
        status=UnitStatus.draft,
    )
    db.add(unit)
    job = JobModel(
        job_id=new_id("job"),
        unit_id=unit.unit_id,
        job_type="generate_manual",
        status=JobStatus.queued,
        progress_message="排队中",
    )
    db.add(job)
    await db.commit()
    background_tasks.add_task(unit_service.run_manual_generation, db, unit.unit_id, job.job_id)

    return _unit_response(unit, active_job_id=job.job_id, eager=False)


@router.get("", response_model=list[LearningUnitListItem])
async def list_units(db: DbSession, user_id: CurrentUserId):
    result = await db.execute(
        select(LearningUnit)
        .where(LearningUnit.user_id == user_id)
        .order_by(LearningUnit.created_at.desc())
    )
    items = []
    for u in result.scalars().all():
        from app.models.entities import KnowledgePoint

        kp_res = await db.execute(
            select(KnowledgePoint).where(KnowledgePoint.unit_id == u.unit_id)
        )
        kps = kp_res.scalars().all()
        summary = {"mastered": 0, "weak": 0, "unknown": 0}
        for kp in kps:
            summary[kp.mastery_status.value] = summary.get(kp.mastery_status.value, 0) + 1
        items.append(
            LearningUnitListItem(
                unit_id=u.unit_id,
                topic=u.topic,
                status=u.status.value,
                current_exam_round=u.current_exam_round,
                exam_mode=u.exam_mode.value,
                created_at=u.created_at,
                mastery_summary=summary,
            )
        )
    return items


@router.get("/{unit_id}", response_model=LearningUnitResponse)
async def get_unit(unit_id: str, db: DbSession, user_id: CurrentUserId):
    unit = await _get_unit(db, unit_id, user_id)
    job_res = await db.execute(
        select(Job)
        .where(Job.unit_id == unit_id, Job.status.in_([JobStatus.queued, JobStatus.running]))
        .order_by(Job.created_at.desc())
        .limit(1)
    )
    active = job_res.scalar_one_or_none()
    return await _unit_response_loaded(db, unit, active.job_id if active else None)


@router.post("/{unit_id}/abandon")
async def abandon_unit(unit_id: str, db: DbSession, user_id: CurrentUserId):
    unit = await _get_unit(db, unit_id, user_id)
    unit.status = UnitStatus.abandoned
    await db.commit()
    return {"status": "abandoned"}


@router.get("/{unit_id}/manual")
async def get_manual(unit_id: str, db: DbSession, user_id: CurrentUserId):
    unit = await _get_unit(db, unit_id, user_id)
    if not unit.manual:
        raise HTTPException(404, "手册尚未生成")
    from app.utils.markdown_safe import render_markdown_safe

    return {
        "manual": StudyManualOut.model_validate(unit.manual).model_dump(),
        "html": render_markdown_safe(unit.manual.content_md),
        "disclaimer": "内容由 AI 生成，仅供参考，请结合权威资料核对。",
    }


@router.post("/{unit_id}/exams")
async def create_exam(
    unit_id: str,
    background_tasks: BackgroundTasks,
    db: DbSession,
    user_id: CurrentUserId,
    remedial: bool = False,
):
    unit = await _get_unit(db, unit_id, user_id)
    if unit.status not in (UnitStatus.manual_ready, UnitStatus.exam_ready, UnitStatus.in_progress):
        raise HTTPException(400, f"当前状态 {unit.status.value} 无法组卷")
    if remedial and unit.remedial_rounds_used >= settings.max_remedial_rounds:
        raise HTTPException(400, "已达最大补考轮次")

    job = JobModel(
        job_id=new_id("job"),
        unit_id=unit.unit_id,
        job_type="generate_exam_remedial" if remedial else "generate_exam",
        status=JobStatus.queued,
    )
    db.add(job)
    await db.commit()
    background_tasks.add_task(
        unit_service.run_exam_generation, db, unit.unit_id, job.job_id, remedial
    )
    return {"job_id": job.job_id}


@router.get("/{unit_id}/exams/latest")
async def get_latest_exam(unit_id: str, db: DbSession, user_id: CurrentUserId):
    await _get_unit(db, unit_id, user_id)
    result = await db.execute(
        select(Exam).where(Exam.unit_id == unit_id).order_by(Exam.created_at.desc()).limit(1)
    )
    exam = result.scalar_one_or_none()
    if not exam:
        raise HTTPException(404, "尚无试卷")
    from app.schemas.units import ExamPublic, QuestionPublic
    from app.models.entities import Question

    q_res = await db.execute(
        select(Question).where(Question.exam_id == exam.exam_id).order_by(Question.display_order)
    )
    questions = q_res.scalars().all()
    return ExamPublic(
        exam_id=exam.exam_id,
        unit_id=exam.unit_id,
        exam_round=exam.exam_round,
        is_remedial=exam.is_remedial,
        exam_mode=exam.exam_mode.value,
        time_limit_sec=exam.time_limit_sec,
        question_count=exam.question_count,
        questions=[
            QuestionPublic(
                question_id=q.question_id,
                type=q.type.value,
                stem=q.stem,
                options=q.options,
                kp_ids=q.kp_ids,
                dimension=q.dimension.value,
                display_order=q.display_order,
            )
            for q in questions
        ],
    )


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job(job_id: str, db: DbSession):
    job = await db.get(Job, job_id)
    if not job:
        raise HTTPException(404, "任务不存在")
    return JobStatusResponse(
        job_id=job.job_id,
        status=job.status.value,
        progress_message=job.progress_message,
        error_message=job.error_message,
        result_ref=job.result_ref,
    )


@router.post("/{unit_id}/regenerate-manual")
async def regenerate_manual(
    unit_id: str,
    background_tasks: BackgroundTasks,
    db: DbSession,
    user_id: CurrentUserId,
    confirm: bool = False,
):
    if not confirm:
        raise HTTPException(400, "需要 confirm=true")
    unit = await _get_unit(db, unit_id, user_id)
    unit.status = UnitStatus.draft
    unit.current_exam_round = 0
    unit.remedial_rounds_used = 0
    job = JobModel(
        job_id=new_id("job"),
        unit_id=unit.unit_id,
        job_type="generate_manual",
        status=JobStatus.queued,
    )
    db.add(job)
    await db.commit()
    background_tasks.add_task(unit_service.run_manual_generation, db, unit.unit_id, job.job_id)
    return {"job_id": job.job_id}


async def _get_unit(db, unit_id: str, user_id: str) -> LearningUnit:
    result = await db.execute(
        select(LearningUnit)
        .where(LearningUnit.unit_id == unit_id, LearningUnit.user_id == user_id)
        .options(
            selectinload(LearningUnit.manual),
            selectinload(LearningUnit.knowledge_points),
        )
    )
    unit = result.scalar_one_or_none()
    if not unit:
        raise HTTPException(404, "学习单元不存在")
    return unit


async def _unit_response_loaded(
    db: DbSession, unit: LearningUnit, active_job_id: str | None
) -> LearningUnitResponse:
    result = await db.execute(
        select(LearningUnit)
        .where(LearningUnit.unit_id == unit.unit_id)
        .options(
            selectinload(LearningUnit.manual),
            selectinload(LearningUnit.knowledge_points),
        )
    )
    loaded = result.scalar_one()
    return _unit_response(loaded, active_job_id=active_job_id, eager=True)


def _unit_response(
    unit: LearningUnit, active_job_id: str | None, eager: bool = True
) -> LearningUnitResponse:
    manual_out = None
    kps_out: list[KnowledgePointOut] = []
    if eager:
        manual_out = (
            StudyManualOut.model_validate(unit.manual, from_attributes=True)
            if unit.manual
            else None
        )
        kps_out = [
            KnowledgePointOut.model_validate(kp, from_attributes=True)
            for kp in (unit.knowledge_points or [])
        ]
    return LearningUnitResponse(
        unit_id=unit.unit_id,
        topic=unit.topic,
        topic_slug=unit.topic_slug,
        input_scenario=unit.input_scenario.value,
        exam_mode=unit.exam_mode.value,
        status=unit.status.value,
        current_exam_round=unit.current_exam_round,
        remedial_rounds_used=unit.remedial_rounds_used,
        difficulty=unit.difficulty,
        description=unit.description,
        created_at=unit.created_at,
        manual=manual_out,
        knowledge_points=kps_out,
        active_job_id=active_job_id,
    )
