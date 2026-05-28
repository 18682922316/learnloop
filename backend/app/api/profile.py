from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api.deps import CurrentUserId, DbSession
from app.models.entities import LearningUnit
from app.schemas.units import ProfileTopicResponse, ProfileUserResponse
from app.services import profile_service

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.get("/user", response_model=ProfileUserResponse)
async def get_user_profile(
    db: DbSession,
    user_id: CurrentUserId,
    period: str = Query("all", pattern="^(7d|30d|all)$"),
):
    aggregates = await profile_service.user_profile(db, user_id, period)
    return ProfileUserResponse(user_id=user_id, period=period, aggregates=aggregates)


@router.get("/topic/{topic_slug}", response_model=ProfileTopicResponse)
async def get_topic_profile(
    topic_slug: str,
    db: DbSession,
    period: str = Query("all", pattern="^(7d|30d|all)$"),
):
    aggregates = await profile_service.topic_profile(db, topic_slug, period)
    topic_name = await db.scalar(
        select(LearningUnit.topic)
        .where(LearningUnit.topic_slug == topic_slug)
        .limit(1)
    )
    return ProfileTopicResponse(
        topic_slug=topic_slug,
        topic=topic_name,
        period=period,
        aggregates=aggregates,
    )

