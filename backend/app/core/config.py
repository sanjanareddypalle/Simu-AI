"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime configuration for SimuVerse AI."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "SimuVerse AI"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database
    database_url: str = "sqlite:///./simuverse.db"

    # Security / JWT
    jwt_secret_key: str = Field(
        default="simuverse-dev-only-change-in-production-secret-key-2026!",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    bcrypt_rounds: int = 12

    # Rate Limiting
    rate_limit_requests_per_minute: int = 120
    auth_rate_limit_per_minute: int = 20

    # Google Gemini API
    gemini_api_key: str = ""
    gemini_model: str = ""
    llm_temperature: float = 0.4
    llm_max_output_tokens: int = 4096
    llm_timeout_seconds: int = 60

    # Agentic AI & Simulation Controls
    max_agent_retries: int = 3
    max_simulation_turns: int = 20
    difficulty_min_observations: int = 2
    difficulty_cooldown_turns: int = 2
    enable_mcp_readonly_tools: bool = False

    # Seed Accounts (non-production only)
    seed_admin_email: str = "admin@simuverse.ai"
    seed_trainer_email: str = "trainer@simuverse.ai"
    seed_learner_email: str = "learner@simuverse.ai"
    seed_default_password: str = "SimuVerse@2026!"

    # Optional Redis
    redis_url: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_live_gemini_configured(self) -> bool:
        return bool(self.gemini_api_key.strip() and self.gemini_model.strip())

    @property
    def llm_mode(self) -> Literal["live", "demo"]:
        return "live" if self.is_live_gemini_configured else "demo"

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
