from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db

settings = get_settings()


async def get_current_user_id(
    x_user_id: str | None = Header(default=None),
) -> str:
    if settings.single_user_mode:
        return settings.default_user_id
    return x_user_id or settings.default_user_id


CurrentUserId = Annotated[str, Depends(get_current_user_id)]
DbSession = Annotated[AsyncSession, Depends(get_db)]
