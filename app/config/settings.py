from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.services.prompts.transcription_prompts import DEFAULT_LECTURE_TRANSCRIPTION_PROMPT


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "LectoreNoteBot"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    bot_token: str = Field(alias="BOT_TOKEN")
    openai_api_key: str = Field(alias="OPENAI_API_KEY")
    database_url: str = Field(alias="DATABASE_URL")
    redis_url: str = Field(alias="REDIS_URL")
    storage_dir: Path = Field(default=Path("./storage"), alias="STORAGE_DIR")

    max_file_size_mb: int = Field(default=100, alias="MAX_FILE_SIZE_MB")
    max_audio_duration_min: int = Field(default=90, alias="MAX_AUDIO_DURATION_MIN")
    max_active_jobs_per_user: int = Field(default=3, alias="MAX_ACTIVE_JOBS_PER_USER")

    openai_model: str = Field(default="gpt-5-mini", alias="OPENAI_MODEL")
    openai_stt_model: str = Field(default="gpt-4o-mini-transcribe", alias="OPENAI_STT_MODEL")
    openai_stt_language: str = Field(default="ru", alias="OPENAI_STT_LANGUAGE")
    openai_stt_prompt: str = Field(default=DEFAULT_LECTURE_TRANSCRIPTION_PROMPT, alias="OPENAI_STT_PROMPT")
    openai_stt_auto_detect: bool = Field(default=False, alias="OPENAI_STT_AUTO_DETECT")
    openai_timeout_sec: int = Field(default=180, alias="OPENAI_TIMEOUT_SEC")
    summary_chunk_chars: int = Field(default=12000, alias="SUMMARY_CHUNK_CHARS")

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def max_audio_duration_sec(self) -> int:
        return self.max_audio_duration_min * 60

    @property
    def files_dir(self) -> Path:
        return self.storage_dir / "files"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    settings.files_dir.mkdir(parents=True, exist_ok=True)
    return settings
