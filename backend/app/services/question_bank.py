"""Question bank pull and write-back per FR-6."""

from __future__ import annotations

import random
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.entities import Dimension, ExamMode, QuestionBankItem, QuestionType
from app.utils.ids import new_id

settings = get_settings()


async def pull_questions(
    db: AsyncSession,
    topic_slug: str,
    kp_ids: list[str],
    dimensions_needed: dict[str, int],
    count: int,
    exam_mode: ExamMode,
    exclude_ids: set[str] | None = None,
) -> list[QuestionBankItem]:
    exclude_ids = exclude_ids or set()
    result = await db.execute(
        select(QuestionBankItem).where(QuestionBankItem.topic_slug == topic_slug)
    )
    pool = [q for q in result.scalars().all() if q.bank_question_id not in exclude_ids]

    selected: list[QuestionBankItem] = []
    covered_kps: set[str] = set()

    def score_item(item: QuestionBankItem) -> int:
        overlap = len(set(item.kp_ids) & set(kp_ids))
        dim_bonus = 1 if item.dimension.value in dimensions_needed else 0
        return overlap * 2 + dim_bonus

    pool_sorted = sorted(pool, key=score_item, reverse=True)
    if settings.randomize_questions:
        random.shuffle(pool_sorted)
    else:
        pool_sorted = sorted(pool_sorted, key=lambda x: x.bank_question_id)

    for item in pool_sorted:
        if len(selected) >= count:
            break
        if not any(k in kp_ids for k in item.kp_ids):
            continue
        selected.append(item)
        covered_kps.update(item.kp_ids)
        for k in item.kp_ids:
            if k in dimensions_needed and dimensions_needed[k] > 0:
                pass

    return selected


async def write_to_bank(
    db: AsyncSession,
    topic_slug: str,
    exam_mode: ExamMode,
    source_unit_id: str,
    questions_data: list[dict[str, Any]],
) -> list[QuestionBankItem]:
    items: list[QuestionBankItem] = []
    for q in questions_data:
        item = QuestionBankItem(
            bank_question_id=new_id("bq"),
            topic_slug=topic_slug,
            kp_ids=q["kp_ids"],
            dimension=Dimension(q["dimension"]),
            type=QuestionType(q["type"]),
            exam_mode=exam_mode,
            stem=q["stem"],
            options=q["options"],
            correct_answer=q["correct_answer"],
            explanation=q.get("explanation"),
            source_unit_id=source_unit_id,
            usage_count=0,
        )
        db.add(item)
        items.append(item)
    return items


def validate_question(q: dict[str, Any]) -> bool:
    opts = q.get("options", [])
    if len(opts) < 4:
        return False
    if q["type"] == "multiple_choice":
        ans = q.get("correct_answer", [])
        if not isinstance(ans, list) or len(ans) < 2:
            return False
    return bool(q.get("stem")) and bool(q.get("kp_ids"))
