from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        env_prefix="TRILNTEL_",
    )

    app_name: str = "TrilNtel AI"
    app_version: str = "1.0.0"
    api_v1_prefix: str = "/api/v1"
    debug: bool = False

    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/trilntel_ai"
    sqlalchemy_echo: bool = False

    groq_api_key: str | None = None
    groq_model: str = "llama-3.1-8b-instant"
    groq_base_url: str = "https://api.groq.com/openai/v1/chat/completions"

    opencage_api_key: str | None = None
    opencage_base_url: str = "https://api.opencagedata.com/geocode/v1/json"

    cors_origins: List[str] = Field(default_factory=lambda: ["*"])
    chat_history_window: int = 5
    auto_bootstrap_models: bool = True

    static_dir: Path = BASE_DIR / "app" / "static"
    upload_dir: Path = static_dir / "uploads"
    model_dir: Path = BASE_DIR / "app" / "models" / "ml_models"
    branding_logo_path: Path = static_dir / "trilntel-logo.svg"

    house_model_path: Path = model_dir / "house_price_model.pt"
    health_model_path: Path = model_dir / "health_model.pt"
    finance_model_path: Path = model_dir / "finance_model.pt"

    def ensure_runtime_directories(self) -> None:
        for path in (self.static_dir, self.upload_dir, self.model_dir):
            path.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
