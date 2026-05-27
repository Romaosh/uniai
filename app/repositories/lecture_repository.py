from __future__ import annotations

from dataclasses import asdict

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.enums import JobStatus, SummaryMode
from app.models.lecture_record import LectureRecord
from app.models.processing_job import ProcessingJob
from app.models.summary import Summary
from app.schemas.domain import FileUploadPayload, HistoryItem


class LectureRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_record(self, user_id: int, payload: FileUploadPayload) -> LectureRecord:
        record = LectureRecord(user_id=user_id, **asdict(payload))
        self.session.add(record)
        self.session.flush()
        return record

    def create_job(self, lecture_record_id: int, mode: SummaryMode, status: JobStatus) -> ProcessingJob:
        job = ProcessingJob(lecture_record_id=lecture_record_id, summary_mode=mode, status=status)
        self.session.add(job)
        self.session.flush()
        return job

    def get_record(self, lecture_record_id: int) -> LectureRecord | None:
        stmt = (
            select(LectureRecord)
            .options(joinedload(LectureRecord.transcript), joinedload(LectureRecord.summaries), joinedload(LectureRecord.jobs))
            .where(LectureRecord.id == lecture_record_id)
        )
        return self.session.scalar(stmt)

    def get_job(self, job_id: int) -> ProcessingJob | None:
        return self.session.get(ProcessingJob, job_id)

    def get_summary(self, summary_id: int) -> Summary | None:
        return self.session.get(Summary, summary_id)

    def count_active_jobs_for_user(self, user_id: int) -> int:
        stmt = (
            select(func.count(ProcessingJob.id))
            .join(ProcessingJob.lecture_record)
            .where(
                LectureRecord.user_id == user_id,
                ProcessingJob.status.in_(
                    [JobStatus.UPLOADED, JobStatus.QUEUED, JobStatus.PROCESSING_TRANSCRIPTION, JobStatus.PROCESSING_SUMMARY]
                ),
            )
        )
        return int(self.session.scalar(stmt) or 0)

    def get_latest_job_for_record(self, lecture_record_id: int) -> ProcessingJob | None:
        stmt = (
            select(ProcessingJob)
            .where(ProcessingJob.lecture_record_id == lecture_record_id)
            .order_by(desc(ProcessingJob.created_at))
            .limit(1)
        )
        return self.session.scalar(stmt)

    def get_history(self, user_id: int, limit: int = 10) -> list[HistoryItem]:
        stmt = (
            select(LectureRecord, ProcessingJob, Summary)
            .join(ProcessingJob, ProcessingJob.lecture_record_id == LectureRecord.id)
            .outerjoin(Summary, (Summary.lecture_record_id == LectureRecord.id) & (Summary.mode == ProcessingJob.summary_mode))
            .where(LectureRecord.user_id == user_id)
            .order_by(desc(ProcessingJob.created_at))
            .limit(limit)
        )
        rows = self.session.execute(stmt).all()
        return [
            HistoryItem(
                lecture_record_id=record.id,
                created_at=job.created_at,
                original_file_name=record.original_file_name,
                mode=job.summary_mode,
                status=job.status,
                summary_id=summary.id if summary else None,
            )
            for record, job, summary in rows
        ]
