import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def _bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


class Settings:
    POSTGRES_HOST: str = os.getenv("POSTGRES_HOST", "postgres")
    POSTGRES_PORT: int = int(os.getenv("POSTGRES_PORT", "5432"))
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "tms")
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "tms_user")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "password")

    RABBITMQ_HOST: str = os.getenv("RABBITMQ_HOST", "rabbitmq")
    RABBITMQ_PORT: int = int(os.getenv("RABBITMQ_PORT", "5672"))
    RABBITMQ_USER: str = os.getenv("RABBITMQ_USER", "guest")
    RABBITMQ_PASSWORD: str = os.getenv("RABBITMQ_PASSWORD", "guest")
    RABBITMQ_QUEUE: str = os.getenv("RABBITMQ_QUEUE", "sensor_readings")

    SERVICE_ENV: str = os.getenv("SERVICE_ENV", "local")
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))

    PRODUCER_INTERVAL: int = int(os.getenv("PRODUCER_INTERVAL", "5"))
    CONSUMER_BATCH_SIZE: int = int(os.getenv("CONSUMER_BATCH_SIZE", "100"))
    CONSUMER_BATCH_TIMEOUT: int = int(os.getenv("CONSUMER_BATCH_TIMEOUT", "5"))
    SIMULATE_SENSORS: bool = _bool(os.getenv("SIMULATE_SENSORS"), True)

    DISABLE_BUILTIN_SIMULATOR: bool = _bool(os.getenv("DISABLE_BUILTIN_SIMULATOR"), False)

    @property
    def database_url(self) -> str:
        raw = os.getenv("DATABASE_URL")
        if raw:
            # If an async driver scheme was provided (e.g. postgresql+asyncpg://),
            # strip the driver suffix so psycopg2 can consume the DSN.
            return raw.replace("+asyncpg", "")
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    @property
    def rabbitmq_url(self) -> str:
        return f"amqp://{self.RABBITMQ_USER}:{self.RABBITMQ_PASSWORD}@{self.RABBITMQ_HOST}:{self.RABBITMQ_PORT}/"


settings = Settings()
