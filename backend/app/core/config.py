"""Application settings loaded from environment variables / backend/.env."""

from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration. Credentials must come from .env / environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "st.GigHouse API"
    app_env: str = "development"
    debug: bool = True

    # MySQL 8.x (InnoDB, utf8mb4) connection URL via PyMySQL.
    # Must be overridden in backend/.env for real local runs.
    database_url: str = (
        "mysql+pymysql://YOUR_MYSQL_USER:YOUR_MYSQL_PASSWORD@127.0.0.1:3306/stgighouse"
        "?charset=utf8mb4"
    )

    # Explicit allowed CORS origins (comma-separated).
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174"
    frontend_url: str = "http://localhost:5173"

    # Authentication / JWT Settings (override JWT_SECRET_KEY in backend/.env!)
    jwt_secret_key: str = "dev-only-change-me-in-env-stgighouse-secret-key-2026"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 120
    reset_token_expire_minutes: int = 30

    # Gmail / SMTP Email Settings (store credentials in backend/.env ONLY — never commit!)
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_use_tls: bool = True

    @property
    def smtp_configured(self) -> bool:
        return bool(self.smtp_host and self.smtp_user.strip() and self.smtp_password.strip())

    # AI Matching Engine — Sentence Transformers primary semantic model + configurable weights.
    # Set ENABLE_MINILM=false on low-RAM cloud hosts (e.g. Render Free 512MB) to avoid OOM.
    enable_minilm: bool = True
    match_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    match_weight_skill: float = 0.40
    match_weight_semantic: float = 0.30
    match_weight_availability: float = 0.15
    match_weight_experience: float = 0.15
    hf_hub_offline: int = 0

    @field_validator(
        "match_weight_skill",
        "match_weight_semantic",
        "match_weight_availability",
        "match_weight_experience",
    )
    @classmethod
    def validate_weight_bounds(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError("Match weights must be between 0.0 and 1.0.")
        return v

    @model_validator(mode="after")
    def validate_weights_sum(self) -> "Settings":
        total = (
            self.match_weight_skill
            + self.match_weight_semantic
            + self.match_weight_availability
            + self.match_weight_experience
        )
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"Match weights must sum to 1.0 (got {total:.4f}).")
        if (
            self.app_env.strip().lower() == "production"
            and self.jwt_secret_key.startswith("dev-only-")
        ):
            raise ValueError(
                "JWT_SECRET_KEY must be overridden with a strong random secret in production."
            )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def match_weights(self) -> dict[str, float]:
        return {
            "skill_coverage": self.match_weight_skill,
            "semantic_relevance": self.match_weight_semantic,
            "availability_compatibility": self.match_weight_availability,
            "experience_compatibility": self.match_weight_experience,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()
