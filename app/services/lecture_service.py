from __future__ import annotations

import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.enums import JobStatus, SummaryMode
from app.models.summary import Summary
from app.models.transcript import Transcript
from app.repositories.lecture_repository import LectureRepository
from app.repositories.user_repository import UserRepository
from app.schemas.domain import FileUploadPayload
from app.schemas.summary import SummaryResult
from app.schemas.transcription import TranscriptionResult


class LectureService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.lectures = LectureRepository(session)

    def ensure_user(self, telegram_user_id: int, username: str | None, first_name: str | None) -> int:
        user = self.users.get_or_create(telegram_user_id=telegram_user_id, username=username, first_name=first_name)
        self.session.commit()
        return user.id

    def create_record(self, user_id: int, payload: FileUploadPayload):
        record = self.lectures.create_record(user_id=user_id, payload=payload)
        self.session.commit()
        return record

    def create_job(self, lecture_record_id: int, mode: SummaryMode):
        job = self.lectures.create_job(lecture_record_id=lecture_record_id, mode=mode, status=JobStatus.QUEUED)
        self.session.commit()
        return job

    def count_active_jobs(self, user_id: int) -> int:
        return self.lectures.count_active_jobs_for_user(user_id)

    def update_job_status(self, job_id: int, status: JobStatus, error_message: str | None = None) -> None:
        job = self.lectures.get_job(job_id)
        if job is None:
            return
        job.status = status
        job.error_message = error_message
        now = datetime.now(timezone.utc)
        if status in {JobStatus.PROCESSING_TRANSCRIPTION, JobStatus.PROCESSING_SUMMARY} and job.started_at is None:
            job.started_at = now
        if status in {JobStatus.DONE, JobStatus.FAILED}:
            job.finished_at = now
        self.session.commit()

    def set_job_task_id(self, job_id: int, task_id: str) -> None:
        job = self.lectures.get_job(job_id)
        if job is None:
            return
        job.celery_task_id = task_id
        self.session.commit()

    def save_transcript(self, lecture_record_id: int, result: TranscriptionResult, chunk_count: int) -> None:
        record = self.lectures.get_record(lecture_record_id)
        if record is None:
            return
        transcript = record.transcript
        if transcript is None:
            transcript = Transcript(
                lecture_record_id=lecture_record_id,
                language=result.language,
                text=result.text,
                raw_response=json.dumps(result.raw_response, ensure_ascii=False),
                chunk_count=chunk_count,
            )
            self.session.add(transcript)
        else:
            transcript.language = result.language
            transcript.text = result.text
            transcript.raw_response = json.dumps(result.raw_response, ensure_ascii=False)
            transcript.chunk_count = chunk_count
        if result.duration_sec:
            record.duration_sec = int(result.duration_sec)
        self.session.commit()

    def save_summary(self, lecture_record_id: int, mode: SummaryMode, result: SummaryResult) -> Summary:
        summary = Summary(
            lecture_record_id=lecture_record_id,
            mode=mode,
            title=result.title,
            summary_text=result.summary_text,
        )
        self.session.add(summary)
        self.session.commit()
        self.session.refresh(summary)
        return summary
