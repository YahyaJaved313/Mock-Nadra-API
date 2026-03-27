"""Application settings loaded from .env file."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    DATABASE_URL: str

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # JWT
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_EXPIRY_MINUTES: int = 30
    JWT_REFRESH_EXPIRY_DAYS: int = 30

    # Rate limits
    RATE_LIMIT_BASIC: str = "10/minute"
    RATE_LIMIT_PARTNER: str = "60/minute"
    RATE_LIMIT_ADMIN: str = "200/minute"

    # App
    APP_NAME: str = "Mock NADRA API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False


settings = Settings()
