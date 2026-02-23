from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    DATABASE_URL: str = "sqlite:///data/legal_intake.db"

    # Anthropic API (optional — app works without it using keyword fallback)
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-haiku-4-5-20251001"

    # API server
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # CORS — explicit origins only, no wildcard in production
    CORS_ORIGINS: list[str] = [
        "http://localhost:8501",
        "http://127.0.0.1:8501",
    ]

    # Streamlit frontend URL (for startup scripts)
    FRONTEND_PORT: int = 8501

    # Input validation limits
    MAX_TITLE_LENGTH: int = 200
    MAX_DESCRIPTION_LENGTH: int = 5000

    # Auto-seed sample data on startup (disable in tests)
    SEED_ON_STARTUP: bool = True

    @property
    def ai_enabled(self) -> bool:
        return bool(self.ANTHROPIC_API_KEY)

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
