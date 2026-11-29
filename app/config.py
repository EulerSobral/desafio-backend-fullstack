"""Application settings loaded from environment variables."""

import os

from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)


class Settings(BaseSettings):
    """Typed application settings (read from the environment and `.env`)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Prioritize `.env` file edits over stale Docker container env_file vars."""
        return (
            init_settings,
            dotenv_settings,
            env_settings,
            file_secret_settings,
        )

    APP_NAME: str = "desafio-backend-python-ai"
    APP_ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://app:app@db:5432/desafio"

    # JWT
    JWT_SECRET_KEY: str = "dev-secret-key-not-for-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 60

    # CORS (comma-separated list of allowed frontend origins)
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # AI Agent
    # Any model string supported by PydanticAI, e.g.:
    #   "test"                    -> fake model, no API key needed (great for dev/tests)
    #   "ollama:llama3.2"         -> local Ollama (requires OLLAMA_BASE_URL)
    #   "google:gemini-3.8-flash" -> Gemini (requires GOOGLE_API_KEY, has a free tier)
    #   "openai:<model-name>"     -> OpenAI (requires OPENAI_API_KEY)
    # Provider API keys are read directly from the environment by PydanticAI.
    LLM_MODEL: str = "test"
    OLLAMA_BASE_URL: str | None = None
    GOOGLE_API_KEY: str | None = None
    OPENAI_API_KEY: str | None = None

    def model_post_init(self, __context: object) -> None:
        """Propagate provider settings from `.env` into `os.environ` for PydanticAI."""
        for key in ("OLLAMA_BASE_URL", "GOOGLE_API_KEY", "OPENAI_API_KEY"):
            val = getattr(self, key, None)
            if val:
                os.environ[key] = val

    @property
    def cors_origins_list(self) -> list[str]:
        """Return CORS_ORIGINS as a list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin]


settings = Settings()
