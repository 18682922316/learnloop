"""Exam assembly: bank-first, LLM fallback, randomization."""

from __future__ import annotations

import random
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.entities import (
    Dimension,
    Exam,
    ExamMode,
    KnowledgePoint,
    LearningUnit,
    MasteryStatus,
    Question,
    QuestionType,
)
from app.services import llm, question_bank
from app.utils.ids import new_id

settings = get_settings()


def time_limit_for_mode(mode: ExamMode) -> int:
    return 3600 if mode == ExamMode.mode_1 else 7200


def question_count_for_exam(unit: LearningUnit, remedial: bool) -> int:
    if remedial:
        return random.randint(settings.exam_remedial_min, settings.exam_remedial_max)
    if unit.exam_mode == ExamMode.mode_1:
        return random.randint(settings.exam_mode_1_min, settings.exam_mode_1_max)
    return random.randint(settings.exam_mode_2_min, settings.exam_mode_2_max)


def target_kps(
    kps: list[KnowledgePoint],
    remedial: bool,
) -> list[KnowledgePoint]:
    if remedial:
        return [kp for kp in kps if kp.mastery_status in (MasteryStatus.weak, MasteryStatus.unknown)]
    return kps


async def generate_exam(
    db: AsyncSession,
    unit: LearningUnit,
    kps: list[KnowledgePoint],
    exam_round: int,
    remedial: bool,
) -> Exam:
    count = question_count_for_exam(unit, remedial)
    target = target_kps(kps, remedial)
    kp_ids = [kp.kp_id for kp in target] or [kp.kp_id for kp in kps]

    dim_targets = {
        Dimension.concept.value: max(1, int(count * 0.30)),
        Dimension.principle.value: max(1, int(count * 0.35)),
        Dimension.application.value: max(1, int(count * 0.35)),
    }

    bank_items = await question_bank.pull_questions(
        db,
        unit.topic_slug,
        kp_ids,
        dim_targets,
        count,
        unit.exam_mode,
    )

    needed = count - len(bank_items)
    generated: list[dict[str, Any]] = []
    if needed > 0:
        prompt = (
            f"为主题「{unit.topic}」生成 {needed} 道客观题 JSON，"
            f"覆盖知识点: {kp_ids[:15]}，维度含 concept/principle/application。"
        )
        data = await llm.chat_json(
            "你是出题专家，输出 questions 数组，符合 LearnLoop schema。",
            prompt,
            schema_hint="questions",
        )
        raw_qs = data.get("questions", [])
        for q in raw_qs:
            if not any(k in kp_ids for k in q.get("kp_ids", [])):
                q["kp_ids"] = [kp_ids[len(generated) % len(kp_ids)]]
            if question_bank.validate_question(q):
                generated.append(q)
        if generated:
            await question_bank.write_to_bank(
                db, unit.topic_slug, unit.exam_mode, unit.unit_id, generated
            )

    exam = Exam(
        exam_id=new_id("exam"),
        unit_id=unit.unit_id,
        exam_round=exam_round,
        is_remedial=remedial,
        exam_mode=unit.exam_mode,
        question_count=count,
        time_limit_sec=time_limit_for_mode(unit.exam_mode),
    )
    db.add(exam)
    await db.flush()

    all_q_data: list[tuple[Any, str | None]] = []
    for bi in bank_items:
        bi.usage_count += 1
        all_q_data.append(
            (
                {
                    "type": bi.type.value,
                    "stem": bi.stem,
                    "options": _shuffle_options(bi.options),
                    "correct_answer": bi.correct_answer,
                    "explanation": bi.explanation,
                    "kp_ids": bi.kp_ids,
                    "dimension": bi.dimension.value,
                },
                bi.bank_question_id,
            )
        )
    for g in generated[:needed]:
        all_q_data.append((g, None))

    if settings.randomize_questions:
        random.shuffle(all_q_data)

    for idx, (qd, bank_id) in enumerate(all_q_data[:count]):
        q = Question(
            question_id=new_id("q"),
            exam_id=exam.exam_id,
            bank_question_id=bank_id,
            type=QuestionType(qd["type"]),
            stem=qd["stem"],
            options=qd["options"],
            correct_answer=qd["correct_answer"],
            explanation=qd.get("explanation"),
            kp_ids=qd["kp_ids"],
            dimension=Dimension(qd["dimension"]),
            display_order=idx,
        )
        db.add(q)

    exam.question_count = min(len(all_q_data), count)
    return exam


def _shuffle_options(options: list[dict]) -> list[dict]:
    opts = list(options)
    random.shuffle(opts)
    return opts
