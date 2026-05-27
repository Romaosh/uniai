from __future__ import annotations

from enum import StrEnum


class SummaryMode(StrEnum):
    SHORT = "short"
    DETAILED = "detailed"
    TERMS = "terms"
    QUIZ = "quiz"


class JobStatus(StrEnum):
    UPLOADED = "uploaded"
    QUEUED = "queued"
    PROCESSING_TRANSCRIPTION = "processing_transcription"
    PROCESSING_SUMMARY = "processing_summary"
    DONE = "done"
    FAILED = "failed"
