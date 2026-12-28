from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    public_base_url: str = "http://localhost:8000"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    youtube_api_key: str = ""
    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    youtube_refresh_token: str = ""
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    daily_upload_limit: int = 1
    default_video_privacy: str = "private"
    allow_public_upload: bool = False
    tz: str = "Asia/Karachi"


@lru_cache
def get_settings() -> Settings:
    return Settings()
