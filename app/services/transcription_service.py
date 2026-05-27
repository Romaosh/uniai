from __future__ import annotations

from app.clients.openai_transcriptions import OpenAITranscriptionClient
from app.config.settings import get_settings
from app.schemas.transcription import TranscriptionResult
from app.services.audio_utils import get_audio_duration_sec


class EmptyTranscriptionError(ValueError):
    pass


class TranscriptionService:
    def __init__(self, client: OpenAITranscriptionClient | None = None) -> None:
        self.settings = get_settings()
        self.client = client or OpenAITranscriptionClient()

    def transcribe(self, file_path: str) -> TranscriptionResult:
        response = self.client.create_transcription(file_path)
        text = (response.get("text") or "").strip()
        if not text:
            raise EmptyTranscriptionError("Транскрипт пустой или слишком низкого качества.")

        return TranscriptionResult(
            text=text,
            language=response.get("language") or (None if self.settings.openai_stt_auto_detect else self.settings.openai_stt_language),
            duration_sec=get_audio_duration_sec(file_path),
            raw_response=response,
        )
