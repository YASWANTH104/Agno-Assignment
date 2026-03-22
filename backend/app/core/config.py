from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Apex Month-End Close Platform"
    api_prefix: str = "/api"
    database_url: str = "sqlite:///./apex_close.db"
    redis_url: str = "redis://redis:6379/0"
    celery_broker_url: str = "redis://redis:6379/1"
    celery_result_backend: str = "redis://redis:6379/2"
    environment: str = "development"
    dataset_dir: str = "./generated_data"
    schedule_interval_seconds: int = 180
    close_hour_utc: int = 9
    email_sender: str = "noreply@apexcapital.local"
    email_test_recipient: str = "finance-team@apexcapital.local"
    anthropic_api_key: str = ""
    llm_model: str = "claude-3-5-sonnet-latest"
    enable_celery: bool = False
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
