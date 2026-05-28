import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import attempts, profile, question_bank, units
from app.config import get_settings
from app.database import init_db
from app.services.unit_service import ensure_default_user
from app.database import async_session

logging.basicConfig(level=logging.INFO, format="%(message)s")
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    async with async_session() as db:
        await ensure_default_user(db, settings.default_user_id)
    yield


app = FastAPI(title=settings.app_name, version=settings.version, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(units.router)
app.include_router(attempts.router)
app.include_router(profile.router)
app.include_router(question_bank.router)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.version,
    }
