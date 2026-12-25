from sqlalchemy import ForeignKey, JSON, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from backend.models import Base
from datetime import datetime


class Run(Base):
    __tablename__ = "analysis_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    tender_id: Mapped[int] = mapped_column(ForeignKey("tenders.id"))
    snapshot: Mapped[dict] = mapped_column(JSON)
    report: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(default="queued")
    attempts: Mapped[int] = mapped_column(default=0)
    decision: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    checkpoint: Mapped[dict | None] = mapped_column(JSON)

    @property
    def stage(self):
        return (
            (self.checkpoint or {}).get("next", "extract")
            if self.status in ("queued", "failed")
            else self.status
        )


class NoticeSource(Base):
    __tablename__ = "notice_sources"
    tender_id: Mapped[int] = mapped_column(
        ForeignKey("tenders.id", ondelete="CASCADE"), primary_key=True
    )
    metadata_json: Mapped[dict] = mapped_column(JSON)
