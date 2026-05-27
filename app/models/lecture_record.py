from __future__ import annotations

from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.mixins import TimestampMixin


class LectureRecord(TimestampMixin, Base):
    __tablename__ = "lecture_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    telegram_file_id: Mapped[str] = mapped_column(String(512), nullable=False)
    original_file_name: Mapped[str | None] = mapped_column(String(512))
    mime_type: Mapped[str | None] = mapped_column(String(255))
    duration_sec: Mapped[int | None] = mapped_column(Integer)
    file_size: Mapped[int | None] = mapped_column(BigInteger)
    file_path: Mapped[str] = mapped_column(Text, nullable=False)

    user = relationship("User", back_populates="lecture_records")
    jobs = relationship("ProcessingJob", back_populates="lecture_record", cascade="all, delete-orphan")
    transcript = relationship("Transcript", back_populates="lecture_record", uselist=False, cascade="all, delete-orphan")
    summaries = relationship("Summary", back_populates="lecture_record", cascade="all, delete-orphan")
