from __future__ import annotations

from pathlib import Path
from typing import Any

from openai import APITimeoutError, BadRequestError, OpenAI, RateLimitError

from app.config.settings import get_settings
from app.clients.openai_common import validate_openai_api_key

MAX_OPENAI_AUDIO_BYTES = 25 * 1024 * 1024


class OpenAITranscriptionError(RuntimeError):
    pass


class OpenAITranscriptionTimeoutError(OpenAITranscriptionError):
    pass


class OpenAITranscriptionRateLimitError(OpenAITranscriptionError):
    pass


class OpenAITranscriptionFormatError(OpenAITranscriptionError):
    pass


class OpenAITranscriptionSizeError(OpenAITranscriptionError):
    pass


class OpenAITranscriptionClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.settings = settings
        self.client = OpenAI(
            api_key=validate_openai_api_key(settings.openai_api_key),
            timeout=settings.openai_timeout_sec,
        )

    def create_transcription(self, file_path: str) -> dict[str, Any]:
        path = Path(file_path)
        language = None if self.settings.openai_stt_auto_detect else self.settings.openai_stt_language
        if path.stat().st_size > MAX_OPENAI_AUDIO_BYTES:
            raise OpenAITranscriptionSizeError("Нормализованный аудиофайл слишком большой для OpenAI Audio API.")

        try:
            with path.open("rb") as audio_file:
                response = self.client.audio.transcriptions.create(
                    model=self.settings.openai_stt_model,
                    file=audio_file,
                    language=language,
                    prompt=self.settings.openai_stt_prompt,
                    response_format="json",
                )
        except APITimeoutError as error:
            raise OpenAITranscriptionTimeoutError("Таймаут запроса к OpenAI Audio API.") from error
        except RateLimitError as error:
            raise OpenAITranscriptionRateLimitError("Превышен лимит OpenAI Audio API.") from error
        except BadRequestError as error:
            raise OpenAITranscriptionFormatError("OpenAI Audio API не принял аудиофайл.") from error
        except Exception as error:
            raise OpenAITranscriptionError("Ошибка запроса к OpenAI Audio API.") from error

        if hasattr(response, "model_dump"):
            return response.model_dump()
        if isinstance(response, dict):
            return response
        return {"text": getattr(response, "text", ""), "language": getattr(response, "language", None)}
