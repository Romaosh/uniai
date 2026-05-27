from __future__ import annotations

from sqlalchemy import Enum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import SummaryMode
from app.models.mixins import TimestampMixin

ENUM_VALUES = lambda enum_cls: [item.value for item in enum_cls]  # noqa: E731


class Summary(TimestampMixin, Base):
    __tablename__ = "summaries"

    id: Mapped[int] = mapped_column(primary_key=True)
    lecture_record_id: Mapped[int] = mapped_column(ForeignKey("lecture_records.id", ondelete="CASCADE"), index=True, nullable=False)
    mode: Mapped[SummaryMode] = mapped_column(
        Enum(SummaryMode, native_enum=False, values_callable=ENUM_VALUES),
        nullable=False,
    )
    title: Mapped[str | None] = mapped_column(Text)
    summary_text: Mapped[str] = mapped_column(Text, nullable=False)

    lecture_record = relationship("LectureRecord", back_populates="summaries")
