from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "LearnLoop"
    version: str = "1.1.0"
    database_url: str = "sqlite+aiosqlite:///./data/learnloop.db"
    data_dir: Path = Path("./data")

    # Auth
    single_user_mode: bool = True
    default_user_id: str = "user_default"
    secret_key: str = "change-me-in-production"

    # Exam defaults (§5.3)
    pass_score_ratio: float = 0.90
    max_remedial_rounds: int = 3
    exam_mode_1_min: int = 20
    exam_mode_1_max: int = 30
    exam_mode_2_min: int = 30
    exam_mode_2_max: int = 50
    exam_remedial_min: int = 10
    exam_remedial_max: int = 15
    remedial_mix_mastered_ratio: float = 0.0
    randomize_questions: bool = True
    submit_on_timeout: str = "auto"  # auto | manual

    # LLM
    llm_provider: str = "mock"  # mock | openai
    llm_api_base: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_api_key: str = ""
    llm_timeout_sec: int = 120
    llm_max_retries: int = 3

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
