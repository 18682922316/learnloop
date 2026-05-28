from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api.deps import DbSession
from app.models.entities import QuestionBankItem

router = APIRouter(prefix="/api/question-bank", tags=["question-bank"])


@router.get("")
async def list_question_bank(
    db: DbSession,
    topic_slug: str | None = None,
    limit: int = Query(50, le=200),
):
    q = select(QuestionBankItem).limit(limit)
    if topic_slug:
        q = q.where(QuestionBankItem.topic_slug == topic_slug)
    result = await db.execute(q)
    items = result.scalars().all()
    return [
        {
            "bank_question_id": i.bank_question_id,
            "topic_slug": i.topic_slug,
            "kp_ids": i.kp_ids,
            "dimension": i.dimension.value,
            "type": i.type.value,
            "stem": i.stem[:200],
            "usage_count": i.usage_count,
        }
        for i in items
    ]
