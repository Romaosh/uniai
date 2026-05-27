from __future__ import annotations

import mimetypes
from pathlib import Path
from uuid import uuid4

from app.config.settings import get_settings

SUPPORTED_EXTENSIONS = {".ogg", ".opus", ".mp3", ".m4a", ".wav"}
SUPPORTED_MIME_PREFIXES = ("audio/", "application/ogg")


class FileValidationError(ValueError):
    pass


class FileService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def validate(self, file_name: str | None, mime_type: str | None, file_size: int | None, duration_sec: int | None) -> None:
        extension = Path(file_name or "").suffix.lower()
        if extension and extension not in SUPPORTED_EXTENSIONS:
            raise FileValidationError("Поддерживаются только ogg, opus, mp3, m4a и wav.")

        if not extension and mime_type and not mime_type.startswith(SUPPORTED_MIME_PREFIXES):
            raise FileValidationError("Документ не распознан как аудиофайл поддерживаемого формата.")

        if file_size and file_size > self.settings.max_file_size_bytes:
            raise FileValidationError(f"Файл превышает лимит {self.settings.max_file_size_mb} MB.")

        if duration_sec and duration_sec > self.settings.max_audio_duration_sec:
            raise FileValidationError(f"Длительность превышает лимит {self.settings.max_audio_duration_min} минут.")

    def build_storage_path(self, source_name: str | None) -> Path:
        suffix = Path(source_name or "").suffix.lower()
        if not suffix:
            suffix = mimetypes.guess_extension(source_name or "") or ".bin"
        return self.settings.files_dir / f"{uuid4().hex}{suffix}"
