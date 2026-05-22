from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Load environment from `.env` in the current working directory by default.
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "TransformerIQ API"
    debug: bool = True
    disable_builtin_simulator: bool = False

    # Prefer Postgres settings as the canonical single-database configuration.
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "tms"
    POSTGRES_USER: str = "tms_user"
    POSTGRES_PASSWORD: str = "password"
    # Optional explicit full database URL. If set, this takes precedence.
    DATABASE_URL: str | None = None

    jwt_secret: str = "dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    cors_origins: str = "http://localhost:5174,http://127.0.0.1:5174"

    @property
    def database_url(self) -> str:
        """Return the async DB URL to use with SQLAlchemy.

        Priority:
        1. `DATABASE_URL` if explicitly set
        2. Built Postgres URL from `POSTGRES_*` values
        """
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
