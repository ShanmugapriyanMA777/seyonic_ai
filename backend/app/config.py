"""Application configuration with configurable confidence weights and safety defaults."""

from functools import lru_cache
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Seyonic AI"
    app_env: str = "development"
    log_level: str = "INFO"

    database_url: str = Field(default="sqlite:///./seyonic_local.db")

    jwt_secret_key: str = Field(default="seyonic-local-dev-signing-key-change-in-prod")
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    model_mode: str = "deterministic"
    openai_api_key: str = ""
    gemini_api_key: str = ""

    # Configurable confidence weights
    confidence_weight_coverage: float = 0.35
    confidence_weight_diversity: float = 0.25
    confidence_weight_timeline: float = 0.25
    confidence_weight_completeness: float = 0.15
    confidence_contradiction_penalty: float = 0.20
    confidence_threshold: float = 0.70

    synthetic_demo_mode: bool = True
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Hard non-negotiable invariant
    execution_permitted: bool = False
    approval_disclaimer: str = (
        "Approval records an engineering decision only. Seyonic AI does not execute remediation."
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def database_backend_label(self) -> str:
        url = self.database_url.lower()
        if url.startswith("postgresql"):
            return "PostgreSQL"
        if url.startswith("sqlite"):
            return "SQLite (Local Fallback)"
        return "Custom SQLAlchemy Backend"


@lru_cache
def get_settings() -> Settings:
    return Settings()
