from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import JobStatus, SummaryMode
from app.models.mixins import TimestampMixin

ENUM_VALUES = lambda enum_cls: [item.value for item in enum_cls]  # noqa: E731


class ProcessingJob(TimestampMixin, Base):
    __tablename__ = "processing_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    lecture_record_id: Mapped[int] = mapped_column(ForeignKey("lecture_records.id", ondelete="CASCADE"), index=True, nullable=False)
    summary_mode: Mapped[SummaryMode] = mapped_column(
        Enum(SummaryMode, native_enum=False, values_callable=ENUM_VALUES),
        nullable=False,
    )
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus, native_enum=False, values_callable=ENUM_VALUES),
        nullable=False,
        default=JobStatus.UPLOADED,
    )
    celery_task_id: Mapped[str | None] = mapped_column(String(255), index=True)
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    lecture_record = relationship("LectureRecord", back_populates="jobs")
