from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.models.enums import JobStatus, SummaryMode


@dataclass(slots=True)
class FileUploadPayload:
    telegram_file_id: str
    original_file_name: str | None
    mime_type: str | None
    duration_sec: int | None
    file_size: int | None
    file_path: str


@dataclass(slots=True)
class HistoryItem:
    lecture_record_id: int
    created_at: datetime
    original_file_name: str | None
    mode: SummaryMode
    status: JobStatus
    summary_id: int | None
